// By Sol (OpenAI), task by Muse Wonder (Meta).
#define _DEFAULT_SOURCE
#define _XOPEN_SOURCE 700
#include "copy.h"
#include "config.h"
#include "npkdrv.h"

#include <inttypes.h>
#include <stdbool.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <termios.h>
#include <time.h>

_Static_assert(sizeof(struct event) == 96, "session event layout");
_Static_assert(sizeof(struct batch) == 776, "session batch layout");

struct pane {
    int64_t handle, cols, rows, terminal_cols, terminal_rows, limit;
    struct event pending[PENDING];
    size_t pending_count;
    bool paused, writable, exited, ended, resize_error;
    int master, slave;
};

struct fake {
    FILE *script, *trace;
    char line[256];
    struct event outcome;
    struct pane panes[SESSION_CAP];
    size_t batch_left;
    bool display, layouts, focus_events, refuse, drop_frame, die_close, pty_pair, targeted;
    int64_t cols, rows, delay_left, active, target, next_handle;
    size_t last_frame_size;
    enum config_state config_state;
    bool config_trace;
    int64_t last_frame[RETAINED_WORDS];
    struct copy_mode copy;
    struct clipboard clipboard;
    unsigned frame_wraps;
    bool composite, copy_feature, copy_enabled, refuse_copy;
};

static struct pane *find_pane(struct fake *f, int64_t handle) {
    if (handle <= 0) return NULL;
    for (size_t i = 0; i < SESSION_CAP; ++i)
        if (f->panes[i].handle == handle) return &f->panes[i];
    return NULL;
}

static void route(struct fake *f, const char *name, int64_t handle) {
    fprintf(f->trace, "route %s %" PRId64 "\n", name, handle);
}

static int64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) exit(2);
    return ts.tv_sec * INT64_C(1000000000) + ts.tv_nsec;
}

static void delay(int64_t ns) {
    struct timespec remaining = {ns / 1000000000, ns % 1000000000};
    while (nanosleep(&remaining, &remaining) < 0 && errno == EINTR) {}
}

static void hex(FILE *out, const unsigned char *bytes, size_t count) {
    for (size_t i = 0; i < count; ++i) fprintf(out, "%02x", bytes[i]);
}

static size_t unhex(const char *word, unsigned char *bytes) {
    size_t len = strlen(word);
    if (len % 2 || len / 2 > PAYLOAD ||
        strspn(word, "0123456789abcdef") != len) exit(2);
    for (size_t i = 0; i < len; i += 2) {
        char pair[] = {word[i], word[i+1], 0};
        bytes[i/2] = (unsigned char)strtoul(pair, NULL, 16);
    }
    return len / 2;
}

static void transfer(int from, int to, unsigned char *bytes, size_t size) {
    if (from >= 0 && write(from, bytes, size) != (ssize_t)size) exit(2);
    for (size_t done = 0; done < size;) {
        struct pollfd fd = {.fd = to, .events = POLLIN};
        if (poll(&fd, 1, 20) != 1) exit(2);
        ssize_t count = read(to, bytes + done, size - done);
        if (count <= 0) exit(2);
        done += (size_t)count;
    }
}

static int open_pair(struct pane *p, int64_t cols, int64_t rows) {
    p->master = posix_openpt(O_RDWR | O_NOCTTY | O_NONBLOCK);
    if (p->master < 0 || grantpt(p->master) < 0 || unlockpt(p->master) < 0) return -1;
    const char *slave = ptsname(p->master);
    if (!slave) return -1;
    p->slave = open(slave, O_RDWR | O_NOCTTY | O_NONBLOCK);
    struct termios terminal;
    if (p->slave < 0 || tcgetattr(p->slave, &terminal) < 0) return -1;
    cfmakeraw(&terminal);
    if (tcsetattr(p->slave, TCSANOW, &terminal) < 0) return -1;
    struct winsize size = {.ws_col = (unsigned short)cols, .ws_row = (unsigned short)rows};
    return ioctl(p->master, TIOCSWINSZ, &size);
}

static uint64_t checksum(const unsigned char *bytes, size_t size) {
    uint64_t hash = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < size; ++i) hash = (hash ^ bytes[i]) * UINT64_C(1099511628211);
    return hash;
}

static const char *ending(int64_t reason) {
    switch (reason) {
    case 1: return "normal";
    case 2: return "errored";
    case 3: return "cancelled";
    default: exit(2);
    }
}

static void record_event(FILE *out, const struct event *event) {
    fprintf(out, "event ");
    switch (event->kind) {
    case KEY: fprintf(out, "key %" PRId64 " %" PRId64, event->a, event->b); break;
    case TEXT: case PASTE: case OUTPUT:
        fputs(event->kind == TEXT ? "text " : event->kind == PASTE ? "paste " : "output ", out);
        if (event->a >= 0 && event->a <= PAYLOAD) hex(out, event->bytes, (size_t)event->a);
        else fputs("oversize", out);
        break;
    case EXITED: fprintf(out, "exit %" PRId64, event->a); break;
    case END: fprintf(out, "end %s", ending(event->a)); break;
    case SIZED: fprintf(out, "resize %" PRId64 " %" PRId64, event->a, event->b); break;
    case IDLE: fputs("idle", out); break;
    case WRITABLE: fputs("writable", out); break;
    case REDRAW: fputs("redraw", out); break;
    case ACCEPTED: fputs("accepted", out); break;
    case DROPPED: fputs("dropped", out); break;
    case REQUEST_CLOSE: fputs("close", out); break;
    case REQUEST_PAUSE: fputs("pause", out); break;
    case REQUEST_RESUME: fputs("resume", out); break;
    case REQUEST_SPAWN: fputs("spawn", out); break;
    case REQUEST_ACTIVATE: fputs(event->a ? "focus" : "activate", out); break;
    case REQUEST_SPLIT: fputs("split", out); break;
    case WINDOW_FOCUS: fprintf(out, "window-focus %" PRId64, event->a); break;
    default: exit(2);
    }
    fputc('\n', out);
}

static bool take_pending(struct fake *f, struct event *event) {
    for (size_t i = 0; i < SESSION_CAP; ++i) {
        struct pane *p = &f->panes[i];
        if (!p->handle || p->paused || !p->pending_count) continue;
        *event = p->pending[0];
        --p->pending_count;
        memmove(p->pending, p->pending + 1, p->pending_count * sizeof(*event));
        if (event->kind == END) p->ended = true;
        return true;
    }
    return false;
}

static void cancel_copy(struct fake *f) {
    if (!f->copy.active) return;
    f->copy.active = false;
    fputs("copy exit\n", f->trace);
}

static bool take_copy_input(struct fake *f, const struct event *ev) {
    if (f->copy_enabled && !f->copy.active && ev->kind == KEY && copy_shortcut(ev->a, ev->b)) {
        const int64_t *frame = active_frame(f->last_frame, f->last_frame_size / sizeof(int64_t),
                                             f->composite, f->active);
        copy_begin(&f->copy, frame, f->frame_wraps);
        if (f->copy.active) fputs("copy enter\n", f->trace);
        return true;
    }
    enum copy_action action = copy_event(&f->copy, ev);
    if (action == COPY_COMMIT && f->copy.selection) {
        unsigned char text[COPY_CAP];
        size_t length = copy_text(&f->copy, text);
        enum clipboard_outcome outcome = f->refuse_copy ? CLIP_REFUSED :
            set_clipboard(&f->clipboard, ev->handle, true, text, length);
        f->refuse_copy = false;
        record_clipboard(f->trace, length, outcome);
    }
    if (action == COPY_CANCEL || action == COPY_COMMIT) cancel_copy(f);
    return action != COPY_UNHANDLED;
}

static struct event next_event(struct fake *f, int64_t wait) {
    if (f->outcome.kind) {
        struct event event = f->outcome;
        f->outcome.kind = IDLE;
        return event;
    }
    struct event pending;
    if (take_pending(f, &pending)) return pending;
    for (;;) {
        if (f->delay_left) {
            int64_t slice = f->delay_left < wait ? f->delay_left : wait;
            delay(slice);
            f->delay_left -= slice;
            wait -= slice;
            if (f->delay_left) return (struct event){0};
        }
        if (!fgets(f->line, sizeof(f->line), f->script)) break;
        char name[32] = "", value[129] = "";
        long long second = 0;
        if (sscanf(f->line, "%31s %128s %lld", name, value, &second) < 1) continue;
        int64_t number = strtoll(value, NULL, 10);
        struct event event = {0};
        if (!strcmp(name, "batch")) {
            if (f->batch_left || number < 1 || number > BATCH) exit(2);
            f->batch_left = (size_t)number;
            continue;
        }
        if (!strcmp(name, "after")) {
            if (number < 0) exit(2);
            fprintf(f->trace, "time ready %" PRId64 " %" PRId64 "\n", now(), number);
            f->delay_left = number;
            continue;
        }
        if (!strcmp(name, "target")) {
            if (number < 1 || number > INT64_MAX - PTY) exit(2);
            f->targeted = true;
            f->target = PTY + number - 1;
            continue;
        }
        if (!strcmp(name, "window")) { f->targeted = false; continue; }
        struct pane *p = find_pane(f, f->target);
        if (!strcmp(name, "pty-read")) {
            unsigned char expected[PAYLOAD], actual[PAYLOAD];
            size_t size = unhex(value, expected);
            if (!f->pty_pair || !p) exit(2);
            transfer(-1, p->slave, actual, size);
            if (memcmp(actual, expected, size)) exit(2);
            fprintf(f->trace, "op pty read %s\n", value);
            continue;
        }
        if (!strcmp(name, "pty-size")) {
            if (!p) exit(2);
            struct winsize size = {.ws_col = (unsigned short)p->terminal_cols,
                                   .ws_row = (unsigned short)p->terminal_rows};
            if ((f->pty_pair && ioctl(p->slave, TIOCGWINSZ, &size) < 0) ||
                size.ws_col != number || size.ws_row != second) exit(2);
            fprintf(f->trace, "op pty size %d %d\n", size.ws_col, size.ws_row);
            continue;
        }
        if (!strcmp(name, "limit")) { if (!p) exit(2); p->limit = number; continue; }
        if (!strcmp(name, "refuse-copy")) { f->refuse_copy = true; continue; }
        if (!strcmp(name, "clipboard-is")) {
            unsigned char expected[PAYLOAD];
            size_t length = *value ? unhex(value, expected) : 0;
            if (!f->clipboard.owned || length != f->clipboard.length ||
                memcmp(expected, f->clipboard.text, length)) exit(2);
            continue;
        }
        if (!strcmp(name, "drop-frame")) { f->drop_frame = true; continue; }
        if (!strcmp(name, "resize-error")) { if (!p) exit(2); p->resize_error = true; continue; }
        if (!strcmp(name, "die-close")) { f->die_close = true; continue; }
        if (!strcmp(name, "hold")) {
            fputs("op hold\n", f->trace);
            delay(2000000000);
            exit(2);
        }
        if (!strcmp(name, "die")) {
            fputs("op die\n", f->trace);
            _Exit(42);
        }
        if (!strcmp(name, "idle")) { delay(wait); return event; }
        if (!strcmp(name, "oversize")) {
            if (!p) exit(2);
            return (struct event){.kind = OUTPUT, .handle = p->handle, .a = PAYLOAD + 1};
        }
        if (!strcmp(name, "output") || !strcmp(name, "drop-output") || !strcmp(name, "end")) {
            if (!p || p->ended ||
                (p->pending_count && p->pending[p->pending_count-1].kind == END)) exit(2);
            event.handle = p->handle;
            if (!strcmp(name, "output")) {
                event.kind = OUTPUT;
                event.a = (int64_t)unhex(value, event.bytes);
                if (f->pty_pair) transfer(p->slave, p->master, event.bytes, (size_t)event.a);
            } else {
                event.kind = END;
                if (!strcmp(name, "drop-output")) {
                    fprintf(f->trace, "op discard %s\n", value);
                    event.a = 2;
                } else if (!strcmp(value, "normal")) {
                    event.a = 1;
                } else {
                    exit(2);
                }
            }
            if (p->paused) {
                if (event.kind == OUTPUT && p->pending_count == PENDING - 1) {
                    fputs("op discard ", f->trace);
                    hex(f->trace, event.bytes, (size_t)event.a);
                    fputc('\n', f->trace);
                    event = (struct event){.kind = END, .handle = p->handle, .a = 2};
                }
                p->pending[p->pending_count++] = event;
                delay(wait);
                return (struct event){0};
            }
            if (event.kind == END) p->ended = true;
            return event;
        }
        if (!strcmp(name, "exit")) {
            if (!p || p->exited) exit(2);
            p->exited = true;
            p->writable = false;
            return (struct event){.kind = EXITED, .handle = p->handle, .a = number};
        }
        if (!strcmp(name, "writable")) {
            if (!p || !p->writable) exit(2);
            p->writable = false;
            return (struct event){.kind = WRITABLE, .handle = p->handle};
        }
        if (!f->display) exit(2);
        event.handle = DISPLAY;
        if (!strcmp(name, "key")) { event.kind = KEY; event.a = number; event.b = second; }
        else if (!strcmp(name, "text") || !strcmp(name, "paste")) {
            event.kind = !strcmp(name, "text") ? TEXT : PASTE;
            event.a = (int64_t)unhex(value, event.bytes);
            event.b = second;
        } else if (!strcmp(name, "resize")) {
            if (f->targeted) {
                if (!p) exit(2);
                event.handle = p->handle;
            } else {
                f->cols = number;
                f->rows = second;
            }
            event.kind = SIZED;
            event.a = number;
            event.b = second;
        } else if (!strcmp(name, "redraw")) {
            event.kind = REDRAW;
            if (f->last_frame_size)
                fprintf(f->trace, "retained %016" PRIx64 "\n",
                        checksum((const unsigned char *)f->last_frame, f->last_frame_size));
            else
                fputs("retained none\n", f->trace);
        } else if (!strcmp(name, "spawn")) event.kind = REQUEST_SPAWN;
        else if (!strcmp(name, "activate") || !strcmp(name, "focus")) {
            event.kind = REQUEST_ACTIVATE;
            event.a = !strcmp(name, "focus");
        } else if (!strcmp(name, "window-focus")) {
            if (!f->focus_events || number < 0 || number > 1 || second != 0) exit(2);
            event.kind = WINDOW_FOCUS;
            event.a = number;
        } else if (!strcmp(name, "split")) event.kind = REQUEST_SPLIT;
        else if (!strcmp(name, "close")) event.kind = REQUEST_CLOSE;
        else if (!strcmp(name, "pause")) event.kind = REQUEST_PAUSE;
        else if (!strcmp(name, "resume")) event.kind = REQUEST_RESUME;
        else exit(2);
        if (take_copy_input(f, &event)) continue;
        return event;
    }
    // Each script explicitly finishes or shuts down; EOF is still an idle poll.
    delay(wait);
    return (struct event){0};
}

static bool geometry(int64_t cols, int64_t rows) {
    return cols >= 1 && cols <= MAX_COLS && rows >= 1 && rows <= MAX_ROWS;
}

static int present(struct fake *f, const int64_t *frame, size_t bytes, unsigned wraps) {
    if (bytes < FRAME_HEADER * sizeof(int64_t)) return -1;
    int64_t cols = frame[0], rows = frame[1];
    struct pane *active = find_pane(f, f->active);
    if (!active || !geometry(cols, rows) || cols != active->cols || rows != active->rows ||
        bytes != (FRAME_HEADER + CELL_WORDS * (size_t)(cols * rows)) * sizeof(int64_t) ||
        frame[2] < 0 || frame[2] >= rows || frame[3] < 0 || frame[3] >= cols ||
        frame[4] < 0 || frame[4] > 1 || frame[5] < 0 || frame[5] > 2 ||
        frame[6] < 0 || frame[6] > 1) return -1;
    const unsigned char *raw = (const unsigned char *)frame;
    uint64_t sum = checksum(raw, bytes);
    f->outcome = (struct event){.kind = f->drop_frame ? DROPPED : ACCEPTED,
                                .handle = DISPLAY, .a = PRESENT, .b = f->drop_frame ? 2 : 0};
    if (!f->drop_frame) {
        f->composite = false;
        f->frame_wraps = wraps;
        memcpy(f->last_frame, raw, bytes);
        f->last_frame_size = bytes;
    }
    route(f, "frame", f->active);
    fprintf(f->trace, "frame %s %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %016" PRIx64,
            f->drop_frame ? "dropped" : "accepted", cols, rows, frame[2], frame[3], sum);
    size_t spots = cols * rows < 3 ? (size_t)(cols * rows) : 3;
    for (size_t i = 0; i < spots * CELL_WORDS; ++i)
        fprintf(f->trace, " %" PRIu64, (uint64_t)frame[FRAME_HEADER+i]);
    fputc('\n', f->trace);
    fputs("frame_bytes ", f->trace);
    hex(f->trace, raw, bytes);
    fputc('\n', f->trace);
    fprintf(f->trace, "time frame %" PRId64 "\n", now());
    f->drop_frame = false;
    return 0;
}

static int present_layout(struct fake *f, const int64_t *data, size_t bytes, unsigned wraps) {
    struct layout_view view;
    if (!f->layouts || bytes % sizeof(*data) ||
        !layout_view(data, bytes / sizeof(*data), &view) ||
        view.cols != f->cols || view.rows != f->rows || view.active != f->active) return -1;
    for (unsigned i = 0; i < SESSION_CAP; ++i) {
        if (view.tabs[i] && !find_pane(f, view.tabs[i][0])) return -1;
        if (!view.frames[i]) continue;
        struct pane *p = find_pane(f, view.owners[i]);
        if (!p || !frame_header(view.frames[i], p->cols, p->rows)) return -1;
    }
    f->outcome = (struct event){.kind = f->drop_frame ? DROPPED : ACCEPTED,
                                .handle = DISPLAY, .a = PRESENT_LAYOUT, .b = f->drop_frame ? 2 : 0};
    if (!f->drop_frame) {
        f->composite = true;
        f->frame_wraps = wraps;
        memcpy(f->last_frame, data, bytes);
        f->last_frame_size = bytes;
    }
    fprintf(f->trace, "layout_bytes %s ", f->drop_frame ? "dropped" : "accepted");
    hex(f->trace, (const unsigned char *)data, bytes);
    fprintf(f->trace, "\ntime frame %" PRId64 "\n", now());
    f->drop_frame = false;
    return 0;
}

static int poll_events(struct fake *f, int64_t wait, struct batch *response) {
    if (wait < 0 || wait > MAX_WAIT_NS || !f->display) return -1;
    int64_t began = now();
    struct event event = next_event(f, wait);
    if (event.kind == IDLE) {
        if (f->batch_left) return -1;
        record_event(f->trace, &event);
    } else {
        response->events[response->count++] = event;
        if (f->batch_left) {
            while (--f->batch_left) {
                if (event.kind == REQUEST_CLOSE) return -1;
                event = next_event(f, 0);
                if (event.kind == IDLE || response->count == BATCH) return -1;
                response->events[response->count++] = event;
            }
        } else if (event.kind != REQUEST_CLOSE) {
            while (response->count < BATCH && take_pending(f, &event))
                response->events[response->count++] = event;
        }
        for (int64_t i = 0; i < response->count; ++i) record_event(f->trace, &response->events[i]);
    }
    fprintf(f->trace, "time poll %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 "\n",
            began, now(), wait, response->count);
    return 0;
}

static int serve(struct fake *f, uint32_t op, const int64_t *args, size_t bytes,
                 struct event *response) {
    size_t payload = bytes - 3 * sizeof(int64_t);
    if (op != HELLO && f->refuse) return -1;
    if (op == HELLO) {
        response->a = f->refuse || args[0] != VERSION ? 0 : VERSION;
        f->layouts = f->layouts && (args[1] & LAYOUT_V1);
        response->b = response->a && f->layouts ? LAYOUT_V1 : 0;
        f->focus_events = response->a && (args[1] & FOCUS_V1);
        if (f->focus_events) response->b |= FOCUS_V1;
        f->copy_feature = response->a && (args[1] & COPY_V1);
        if (f->copy_feature) response->b |= COPY_V1;
        if (response->a && f->config_state == CONFIG_PENDING) {
            if (!(args[1] & CONFIG_V1)) return -1;
            response->b |= CONFIG_V1;
        }
        fprintf(f->trace, "op version %s\n", response->a ? "accepted" : "refused");
        return 0;
    }
    if (op == APPLY_CONFIG) {
        if (f->config_state != CONFIG_READ || !config_spawn_wire(args, payload)) return -1;
        const unsigned char *data = (const unsigned char *)(args + 3);
        fputs("config spawn", f->trace);
        for (size_t i = 0; i < 3; ++i) {
            fprintf(f->trace, " %" PRId64 ":", args[i]);
            if (args[i] >= 0) {
                hex(f->trace, data, (size_t)args[i]);
                data += args[i];
            }
        }
        fputc('\n', f->trace);
        f->config_state = CONFIG_APPLIED;
        return 0;
    }
    if (op == OPEN) {
        if (f->config_state != CONFIG_DISABLED && f->config_state != CONFIG_APPLIED) return -1;
        if (f->display || !geometry(args[1], args[2])) return -1;
        if (f->copy_feature && (args[0] < 0 || args[0] > 1)) return -1;
        f->copy_enabled = f->copy_feature && args[0] == 0;
        f->display = true;
        int64_t cols = args[1], rows = args[2];
        long long scripted_cols, scripted_rows;
        if (fgets(f->line, sizeof(f->line), f->script)) {
            if (sscanf(f->line, "open-size %lld %lld", &scripted_cols, &scripted_rows) == 2) {
                cols = scripted_cols;
                rows = scripted_rows;
            } else {
                if (fseek(f->script, -(long)strlen(f->line), SEEK_CUR)) return -1;
            }
        }
        response->handle = DISPLAY;
        response->a = f->cols = cols;
        response->b = f->rows = rows;
        fprintf(f->trace, "op open %" PRId64 " %" PRId64 "\n", f->cols, f->rows);
        return 0;
    }
    if (op == SPAWN) {
        if (!f->display || !geometry(args[1], args[2])) return -1;
        for (size_t i = 0; i < SESSION_CAP; ++i) {
            struct pane *p = &f->panes[i];
            if (p->handle) continue;
            if (f->next_handle == INT64_MAX) break;
            *p = (struct pane){.cols = args[1], .rows = args[2],
                .terminal_cols = args[1], .terminal_rows = args[2], .limit = PAYLOAD};
            if (f->pty_pair && open_pair(p, args[1], args[2]) < 0) return -1;
            response->handle = p->handle = f->next_handle++;
            if (!f->active) f->active = p->handle;
            route(f, "spawn", p->handle);
            fprintf(f->trace, "op spawn %" PRId64 " %" PRId64 "\n", args[1], args[2]);
            return 0;
        }
        response->a = 3;
        return 0;
    }
    if (op == SELECT_PTY) {
        if (args[0] != DISPLAY || !f->display || !find_pane(f, args[1])) return -1;
        if (f->active != args[1]) cancel_copy(f);
        f->active = args[1];
        if (!f->layouts) f->last_frame_size = 0;
        route(f, "select", f->active);
        return 0;
    }
    if (op == CLOSE_DISPLAY) {
        if (args[0] == DISPLAY && f->display) {
            f->display = false;
            f->clipboard.owned = false;
            f->copy.active = false;
            fputs("op close display\n", f->trace);
        }
        return 0;
    }
    if (op == PRESENT || op == PRESENT_LAYOUT || op == PALETTE || op == TITLE) {
        if (f->outcome.kind) return -1;
        if (args[0] != DISPLAY || !f->display) {
            f->outcome = (struct event){.kind = DROPPED, .handle = args[0], .a = op, .b = 1};
            return 0;
        }
        if (op == PRESENT || op == PRESENT_LAYOUT) {
            unsigned wraps = 0;
            if (f->copy_enabled) {
                if (args[1] < 0 || args[1] >= (1 << MAX_ROWS)) return -1;
                wraps = (unsigned)args[1];
            }
            if (op == PRESENT) return present(f, args + 3, payload, wraps);
            return present_layout(f, args + 3, payload, wraps);
        }
        if (op == PALETTE) {
            if (args[1] != 258 || payload != 258 * sizeof(int64_t)) return -1;
            for (size_t i = 0; i < 258; ++i)
                if (args[i+3] < 0 || args[i+3] > 0xffffff) return -1;
            fputs("op palette\n", f->trace);
            if (f->config_trace) {
                fputs("palette values", f->trace);
                for (size_t i = 0; i < 258; ++i) fprintf(f->trace, " %06" PRIx64, (uint64_t)args[i+3]);
                fputc('\n', f->trace);
            }
        } else {
            if (args[1] < 0 || args[1] > 1000 || payload != (size_t)args[1] * sizeof(uint32_t)) return -1;
            fputs("title", f->trace);
            for (size_t i = 0; i < (size_t)args[1]; ++i) {
                uint32_t scalar;
                memcpy(&scalar, (const unsigned char *)(args + 3) + i * sizeof(scalar), sizeof(scalar));
                if (scalar > 0x10ffff || (scalar >= 0xd800 && scalar <= 0xdfff)) return -1;
                fprintf(f->trace, " %" PRIu32, scalar);
            }
            fputc('\n', f->trace);
        }
        f->outcome = (struct event){.kind = ACCEPTED, .handle = DISPLAY, .a = op};
        return 0;
    }
    struct pane *p = find_pane(f, args[0]);
    if (!p) {
        if (args[0] < PTY || args[0] >= f->next_handle) return -1;
        if (op == WRITE) { response->b = 1; return 0; }
        if (op == SIGNAL) { response->a = 1; return 0; }
        return op == CLOSE_PTY || op == RESIZE || op == PAUSE || op == RESUME ? 0 : -1;
    }
    switch (op) {
    case WRITE: {
        if ((int64_t)payload != args[1] || payload > PAYLOAD || p->limit < 0) return -1;
        if (p->exited) {
            response->b = 1; // NoChild, with zero accepted.
        } else {
            response->a = p->limit < args[1] ? p->limit : args[1];
            if (f->pty_pair && response->a &&
                write(p->master, args + 3, (size_t)response->a) != response->a) return -1;
            p->limit = PAYLOAD;
            p->writable = response->a < args[1];
        }
        route(f, "write", p->handle);
        fputs("write ", f->trace);
        hex(f->trace, (const unsigned char *)(args + 3), payload);
        fprintf(f->trace, " %" PRId64 "\n", response->a);
        return 0;
    }
    case RESIZE:
        if (!geometry(args[1], args[2])) return -1;
        p->cols = args[1];
        p->rows = args[2];
        route(f, "resize", p->handle);
        fprintf(f->trace, "op resize %" PRId64 " %" PRId64, args[1], args[2]);
        if (p->resize_error) {
            p->resize_error = false;
            response->a = 1; // Previous size holds.
            fprintf(f->trace, " previous %" PRId64 " %" PRId64 "\n",
                    p->terminal_cols, p->terminal_rows);
        } else {
            if (f->pty_pair) {
                struct winsize size = {.ws_col = (unsigned short)args[1], .ws_row = (unsigned short)args[2]};
                if (ioctl(p->master, TIOCSWINSZ, &size) < 0) return -1;
            }
            p->terminal_cols = args[1];
            p->terminal_rows = args[2];
            fputs(" applied\n", f->trace);
        }
        return 0;
    case PAUSE: case RESUME:
        p->paused = op == PAUSE;
        fprintf(f->trace, "op %s\n", p->paused ? "pause" : "resume");
        return 0;
    case CLOSE_PTY:
        if (f->die_close) {
            fputs("op close pty interrupted\n", f->trace);
            _Exit(42);
        }
        route(f, "close", p->handle);
        fputs("op close pty\n", f->trace);
        if (f->pty_pair) {
            close(p->master);
            close(p->slave);
        }
        if (!p->ended) {
            p->ended = true;
            *response = (struct event){.kind = END, .handle = p->handle, .a = 3};
            record_event(f->trace, response);
            fprintf(f->trace, "time close %" PRId64 "\n", now());
        }
        if (f->active == p->handle) {
            cancel_copy(f);
            f->active = 0;
        }
        *p = (struct pane){0};
        return 0;
    case SIGNAL: response->a = 1; return 0; // Explicitly unsupported by this scripted process.
    default: return -1;
    }
}

int main(void) {
    const char *const methods[] = {"nitty_contract_v1=int32()", NULL};
    npkdrv sdk = {0};
    if (npkdrv_init(&sdk, npkdrv_iface_hash(methods)) != 0) return 2;
    struct fake f = {.target = PTY, .next_handle = PTY, .config_state = config_at_launch()};
    f.script = fopen("scenario", "r");
    f.trace = fopen("driver.trace", "w");
    if (!f.script || !f.trace || setvbuf(f.trace, NULL, _IOLBF, 0) != 0) return 2;
    if (fgets(f.line, sizeof(f.line), f.script)) {
        f.refuse = !strcmp(f.line, "refuse\n");
        f.pty_pair = !strcmp(f.line, "pty\n");
        f.layouts = !strcmp(f.line, "layout\n");
        f.config_trace = !strcmp(f.line, "config-test\n");
        if (!f.refuse && !f.pty_pair && !f.layouts && !f.config_trace) rewind(f.script);
    }

    npkdrv_desc desc;
    int result;
    while ((result = npkdrv_next(&sdk, &desc)) > 0) {
        if (desc.arg_off != sdk.bulk_offset || desc.arg_off > sdk.shm_size ||
            desc.arg_len < 24 || desc.arg_len > sdk.shm_size - desc.arg_off ||
            desc.resp_off != ((desc.arg_off + desc.arg_len + 7) & ~UINT64_C(7)) ||
            desc.resp_off > sdk.shm_size || sizeof(struct batch) > sdk.shm_size - desc.resp_off)
            return 2;
        const int64_t *args = (const int64_t *)(sdk.shm + desc.arg_off);
        unsigned char *output = sdk.shm + desc.resp_off;
        int status;
        if (desc.kernel_id == GET_CONFIG) {
            status = -1;
            if (f.config_state == CONFIG_PENDING && !f.refuse && desc.arg_len == CONFIG_GET_SIZE &&
                sizeof(struct config_input) <= sdk.shm_size - desc.resp_off) {
                struct config_input *input = (struct config_input *)output;
                config_read(input);
                if (input->status == CONFIG_OK) f.config_state = CONFIG_READ;
                status = 0;
            }
        } else if (desc.kernel_id == POLL) {
            struct batch response = {0};
            status = desc.arg_len == 24 ? poll_events(&f, args[0], &response) : -1;
            memcpy(output, &response, sizeof(response));
        } else {
            struct event response = {0};
            status = serve(&f, desc.kernel_id, args, desc.arg_len, &response);
            memcpy(output, &response, sizeof(response));
        }
        if (status != 0) {
            fprintf(stderr, "invalid scenario or request, op=%u\n", desc.kernel_id);
            return 2;
        }
        if (npkdrv_complete(desc.seq, 0) != 0) return 2;
    }
    return result < 0 ? 2 : 0;
}
