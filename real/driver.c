// By Sol (OpenAI), task by Muse Wonder (Meta).
#define _GNU_SOURCE
#include "host.h"
#include "../fake/config.h"
#include "npkdrv.h"

#include <glib.h>
#include <inttypes.h>
#include <poll.h>
#include <signal.h>
#include <sys/ioctl.h>
#include <linux/close_range.h>
#include <sys/syscall.h>
#include <time.h>

_Static_assert(sizeof(struct event) == 96, "session event layout");
_Static_assert(sizeof(struct batch) == 776, "session batch layout");

int64_t monotonic_ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) exit(2);
    return ts.tv_sec * INT64_C(1000000000) + ts.tv_nsec;
}

void delay_ns(int64_t ns) {
    struct timespec remaining = {ns / 1000000000, ns % 1000000000};
    while (nanosleep(&remaining, &remaining) < 0 && errno == EINTR) {}
}

void record_bytes(FILE *trace, const unsigned char *bytes, size_t count) {
    for (size_t i = 0; i < count; ++i) fprintf(trace, "%02x", bytes[i]);
}

static uint64_t checksum(const int64_t *frame, size_t words) {
    const unsigned char *bytes = (const unsigned char *)frame;
    uint64_t hash = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < words * sizeof(*frame); ++i)
        hash = (hash ^ bytes[i]) * UINT64_C(1099511628211);
    return hash;
}

static void route(struct host *h, const char *op, int64_t handle) {
    if (h->trace) fprintf(h->trace, "route %s %" PRId64 "\n", op, handle);
}

void record_event(FILE *trace, const struct event *ev) {
    if (!trace) return;
    static const char *const names[] = {
        "idle", "key", "text", "paste", "output", "writable", "exit", "end",
        "resize", "redraw", "accepted", "dropped", "close", "pause", "resume", "spawn", "activate", "split",
        "window-focus"
    };
    static const char *const endings[] = {"invalid", "normal", "errored", "cancelled"};
    fprintf(trace, "event %s", ev->kind == REQUEST_ACTIVATE && ev->a ? "focus" : names[ev->kind]);
    switch (ev->kind) {
    case SIZED: case KEY: fprintf(trace, " %" PRId64 " %" PRId64, ev->a, ev->b); break;
    case EXITED: case WINDOW_FOCUS: fprintf(trace, " %" PRId64, ev->a); break;
    case END: fprintf(trace, " %s", endings[ev->a]); break;
    case TEXT: case PASTE: case OUTPUT:
        fputc(' ', trace);
        record_bytes(trace, ev->bytes, (size_t)ev->a);
        break;
    }
    fputc('\n', trace);
}

void record_frame(struct host *h, const int64_t *frame, size_t words, bool drop) {
    if (!h->trace) return;
    route(h, "frame", h->active);
    fprintf(h->trace, "frame %s %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %016" PRIx64,
            drop ? "dropped" : "accepted", frame[0], frame[1], frame[2], frame[3],
            checksum(frame, words));
    size_t spots = frame[0] * frame[1] < 3 ? (size_t)(frame[0] * frame[1]) : 3;
    for (size_t i = 0; i < spots * CELL_WORDS; ++i)
        fprintf(h->trace, " %" PRIu64, (uint64_t)frame[FRAME_HEADER+i]);
    fputs("\nframe_bytes ", h->trace);
    record_bytes(h->trace, (const unsigned char *)frame, words * sizeof(*frame));
    fprintf(h->trace, "\ntime frame %" PRId64 "\n", monotonic_ns());
}

void record_retained(struct host *h) {
    if (!h->trace) return;
    if (h->frame_words) fprintf(h->trace, "retained %016" PRIx64 "\n", checksum(h->frame, h->frame_words));
    else fputs("retained none\n", h->trace);
}

static bool valid_frame(struct pane *p, const int64_t *frame, size_t bytes) {
    if (!p || bytes < FRAME_HEADER * sizeof(*frame) ||
        bytes != (FRAME_HEADER + CELL_WORDS * (size_t)(p->cols * p->rows)) * sizeof(*frame) ||
        !frame_header(frame, p->cols, p->rows)) return false;
    for (size_t i = FRAME_HEADER; i < bytes / sizeof(*frame); i += CELL_WORDS) {
        int64_t count = frame[i+1] & 255, span = frame[i+1] >> 8;
        if (count > 4 || span < 0 || span > 2 || (!span && count)) return false;
        for (int64_t j = 0; j < count; ++j) {
            int64_t cp = frame[i+2+j];
            if (cp < 0 || cp > 0x10ffff || !g_unichar_validate((gunichar)cp)) return false;
        }
    }
    return true;
}

static bool valid_layout(struct host *h, const int64_t *body, size_t bytes, struct layout_view *view) {
    if (!h->layouts || bytes % sizeof(*body) || !layout_view(body, bytes / sizeof(*body), view) ||
        view->cols != h->cols || view->rows != h->rows || view->active != h->active) return false;
    for (unsigned i = 0; i < SESSION_CAP; ++i) {
        if (view->tabs[i] && !find_pane(h, view->tabs[i][0])) return false;
        if (!view->frames[i]) continue;
        size_t words = FRAME_HEADER + CELL_WORDS * (size_t)(view->frames[i][0] * view->frames[i][1]);
        if (!valid_frame(find_pane(h, view->owners[i]), view->frames[i], words * sizeof(*body))) return false;
    }
    return true;
}

static bool submit(struct host *h, uint32_t op, const int64_t *args, size_t payload) {
    if (h->outcome.kind) return false;
    if (args[0] != DISPLAY || !h->window) {
        h->outcome = event(DROPPED, args[0], op, 1);
        return true;
    }
    const int64_t *body = args + 3;
    bool drop = false;
    if (op == PRESENT || op == PRESENT_LAYOUT) {
        unsigned wraps = 0;
        if (h->copy_enabled) {
            if (args[1] < 0 || args[1] >= (1 << MAX_ROWS)) return false;
            wraps = (unsigned)args[1];
        }
        struct layout_view view;
        bool composite = op == PRESENT_LAYOUT;
        if (composite ? !valid_layout(h, body, payload, &view) :
                        !valid_frame(find_pane(h, h->active), body, payload)) {
            h->outcome = event(DROPPED, DISPLAY, op, 2);
            return true;
        }
        drop = adapter_take_drop(h->test) ||
               !window_draw(h->window, composite ? NULL : body, composite ? &view : NULL, true);
        if (!drop) {
            memcpy(h->frame, body, payload);
            h->frame_words = payload / sizeof(*body);
            h->composite = composite;
            h->frame_wraps = wraps;
        }
        if (h->trace && composite) {
            fprintf(h->trace, "layout_bytes %s ", drop ? "dropped" : "accepted");
            record_bytes(h->trace, (const unsigned char *)body, payload);
            fprintf(h->trace, "\ntime frame %" PRId64 "\n", monotonic_ns());
        } else if (!composite) {
            record_frame(h, body, payload / sizeof(*body), drop);
        }
    } else if (op == PALETTE) {
        if (args[1] != 258 || payload != 258 * sizeof(*body)) return false;
        for (size_t i = 0; i < 258; ++i)
            if (body[i] < 0 || body[i] > 0xffffff) return false;
        window_palette(h->window, body);
        drop = !window_redraw(h);
        if (h->trace) fputs("op palette\n", h->trace);
    } else {
        if (args[1] < 0 || args[1] > 1000 || payload != (size_t)args[1] * sizeof(uint32_t))
            return false;
        char title[4001];
        size_t used = 0;
        if (h->trace) fputs("title", h->trace);
        for (int64_t i = 0; i < args[1]; ++i) {
            uint32_t cp;
            memcpy(&cp, (const unsigned char *)body + i * sizeof(cp), sizeof(cp));
            if (!g_unichar_validate(cp)) return false;
            used += (size_t)g_unichar_to_utf8(cp ? cp : 0xfffd, title + used);
            if (h->trace) fprintf(h->trace, " %" PRIu32, cp);
        }
        title[used] = '\0';
        window_title(h->window, title, used);
        if (h->trace) fputc('\n', h->trace);
    }
    h->outcome = event(drop ? DROPPED : ACCEPTED, DISPLAY, op, drop ? 2 : 0);
    return true;
}

static void collect_child(struct pane *p, struct batch *out) {
    struct terminal *t = &p->pty;
    struct event ev;
    if (terminal_exit(t, &ev, false)) {
        ev.handle = p->handle;
        out->events[out->count++] = ev;
    }
    if (!t->paused && !t->ended) {
        unsigned char scratch[PAYLOAD];
        ev = terminal_read(t, scratch, sizeof(scratch));
        if (ev.kind) {
            ev.handle = p->handle;
            out->events[out->count++] = ev;
        }
    }
    if (t->writable) {
        struct pollfd writer = {.fd = t->master, .events = POLLOUT};
        if (poll(&writer, 1, 0) > 0 && (writer.revents & (POLLOUT | POLLHUP | POLLERR))) {
            t->writable = false;
            out->events[out->count++] = event(WRITABLE, p->handle, 0, 0);
        }
    }
}

static bool production_poll(struct host *h, int64_t wait, struct batch *out) {
    _Static_assert(1 + 3 * SESSION_CAP <= BATCH, "one window and three events per pane");
    if (h->outcome.kind) {
        out->events[out->count++] = h->outcome;
        h->outcome.kind = IDLE;
        return true;
    }
    int64_t deadline = monotonic_ns() + wait;
    for (;;) {
        struct event ev;
        if (window_next(h, &ev)) {
            out->events[out->count++] = ev;
            // Close cancels outstanding output, without consuming a later end marker.
            if (ev.kind == REQUEST_CLOSE) return true;
        }
        struct pollfd fds[1 + 2 * SESSION_CAP] = {
            {.fd = window_fd(h->window), .events = POLLIN}
        };
        size_t nfds = 1;
        for (size_t i = 0; i < SESSION_CAP; ++i) {
            struct pane *p = &h->panes[i];
            if (!p->handle) continue;
            collect_child(p, out);
            struct terminal *t = &p->pty;
            short events = (!t->paused && !t->ended ? POLLIN : 0) | (t->writable ? POLLOUT : 0);
            if (events) fds[nfds++] = (struct pollfd){.fd = t->master, .events = events};
            if (!t->exited) fds[nfds++] = (struct pollfd){.fd = t->pidfd, .events = POLLIN};
        }
        if (out->count) return true;
        int64_t remaining = deadline - monotonic_ns();
        if (remaining <= 0) return true;
        struct timespec timeout = {.tv_nsec = remaining};
        int ready = ppoll(fds, nfds, &timeout, NULL);
        if (ready < 0 && errno != EINTR) return false;
        if (fds[0].revents & (POLLHUP | POLLERR | POLLNVAL)) return false;
    }
}

static bool poll_host(struct host *h, int64_t wait, struct batch *out) {
    if (wait < 0 || wait > MAX_WAIT_NS || !h->window) return false;
    int64_t began = monotonic_ns();
    bool ok = h->test ? adapter_poll(h, wait, out) == 0 : production_poll(h, wait, out);
    if (h->trace && ok) {
        if (!out->count) record_event(h->trace, &(struct event){0});
        for (int64_t i = 0; i < out->count; ++i) {
            record_event(h->trace, out->events + i);
            if (!h->test && out->events[i].kind == PASTE)
                fprintf(h->trace, "paste flags %" PRId64 "\n", out->events[i].b);
        }
        fprintf(h->trace, "time poll %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 "\n",
                began, monotonic_ns(), wait, out->count);
    }
    return ok;
}

static int spawn_error(int failure) {
    switch (failure) {
    case ENOENT: case ENOTDIR: return 1; // NotFound
    case EACCES: case ENOEXEC: return 2; // NotExecutable
    case ENOMEM: case EAGAIN: case EMFILE: case ENFILE: case ENOSPC: return 3;
    default: return 4;
    }
}

static bool apply_config(struct host *h, const int64_t *lengths, size_t payload) {
    if (h->config_state != CONFIG_READ || !config_spawn_wire(lengths, payload)) return false;
    const char *data = (const char *)(lengths + 3);
    for (size_t i = 0; i < 3; ++i) {
        if (lengths[i] < 0) continue;
        memcpy(h->spawn_text[i], data, (size_t)lengths[i]);
        h->spawn_text[i][lengths[i]] = 0;
        data += lengths[i];
    }
    if (lengths[1] >= 0) {
        size_t count = 1;
        char *arg = h->spawn_text[1];
        const char *end = arg + lengths[1];
        while (arg < end) {
            h->spawn_argv[count++] = arg;
            arg += strlen(arg) + 1;
        }
        h->spawn_argv[0] = h->program[0];
        h->spawn_argv[count] = NULL;
        h->program = h->spawn_argv;
    }
    if (lengths[0] >= 0) h->program[0] = h->spawn_text[0];
    if (lengths[2] >= 0) h->profile_cwd = h->spawn_text[2];
    h->config_state = CONFIG_APPLIED;
    return true;
}

static bool serve(struct host *h, uint32_t op, const int64_t *args, size_t payload,
                  struct event *out) {
    if (payload && op != WRITE && op != PRESENT && op != PALETTE && op != TITLE &&
        op != PRESENT_LAYOUT && op != APPLY_CONFIG) return false;
    switch (op) {
    case HELLO:
        out->a = args[0] == VERSION && !adapter_refuses(h->test) ? VERSION : 0;
        h->layouts = h->layouts && (args[1] & LAYOUT_V1);
        out->b = out->a && h->layouts ? LAYOUT_V1 : 0;
        h->focus_events = out->a && (args[1] & FOCUS_V1);
        if (h->focus_events) out->b |= FOCUS_V1;
        h->copy_feature = out->a && (args[1] & COPY_V1);
        if (h->copy_feature) out->b |= COPY_V1;
        if (out->a && h->config_state == CONFIG_PENDING) {
            if (!(args[1] & CONFIG_V1)) return false;
            out->b |= CONFIG_V1;
        }
        if (h->trace) fprintf(h->trace, "op version %s\n", out->a ? "accepted" : "refused");
        return true;
    case APPLY_CONFIG:
        return apply_config(h, args, payload);
    case OPEN:
        if (h->config_state != CONFIG_DISABLED && h->config_state != CONFIG_APPLIED) return false;
        if (h->window || !geometry(args[1], args[2])) return false;
        if (h->copy_feature && (args[0] < 0 || args[0] > 1)) return false;
        h->copy_enabled = h->copy_feature && args[0] == 0;
        h->window = window_open((int)args[1], (int)args[2], h->headless);
        if (!h->window) { out->a = 1; return true; } // NoDisplay
        h->cols = out->a = args[1];
        h->rows = out->b = args[2];
        out->handle = DISPLAY;
        if (h->trace) fprintf(h->trace, "op open %" PRId64 " %" PRId64 "\n", h->cols, h->rows);
        return true;
    case SPAWN:
        if (!h->window || !geometry(args[1], args[2])) return false;
        for (size_t i = 0; i < SESSION_CAP; ++i) {
            struct pane *p = &h->panes[i];
            if (p->handle) continue;
            if (h->next_handle == INT64_MAX) break;
            p->cols = args[1];
            p->rows = args[2];
            int failure = h->test ? adapter_spawn(h, p) :
                terminal_spawn(&p->pty, h->program, h->cwd, h->profile_cwd,
                               (int)p->cols, (int)p->rows, NULL);
            if (failure) { out->a = spawn_error(failure); return true; }
            out->handle = p->handle = h->next_handle++;
            if (!h->active) h->active = p->handle;
            route(h, "spawn", p->handle);
            if (h->trace) fprintf(h->trace, "op spawn %" PRId64 " %" PRId64 "\n", p->cols, p->rows);
            return true;
        }
        out->a = 3;
        return true;
    case SELECT_PTY:
        if (args[0] != DISPLAY || !h->window || !find_pane(h, args[1])) return false;
        if (h->active != args[1]) window_copy_cancel(h);
        h->active = args[1];
        route(h, "select", h->active);
        if (h->layouts) return true;
        h->frame_words = 0;
        return window_redraw(h);
    case CLOSE_DISPLAY:
        if (args[0] == DISPLAY && h->window) {
            if (h->copy_enabled && args[1] > 0)
                window_clipboard_close(h->window, h->trace, args[1]);
            window_close(h->window);
            h->window = NULL;
            h->outcome.kind = IDLE;
            h->frame_words = 0;
            if (h->trace) fputs("op close display\n", h->trace);
        }
        return true;
    case PRESENT: case PRESENT_LAYOUT: case PALETTE: case TITLE:
        return submit(h, op, args, payload);
    }
    struct pane *p = find_pane(h, args[0]);
    if (!p) {
        if (args[0] < PTY || args[0] >= h->next_handle) return false;
        if (op == WRITE) { out->b = 1; return true; }
        if (op == SIGNAL) { out->a = 1; return true; }
        return op == CLOSE_PTY || op == RESIZE || op == PAUSE || op == RESUME;
    }
    struct terminal *t = &p->pty;
    switch (op) {
    case WRITE: {
        if ((int64_t)payload != args[1] || payload > PAYLOAD) return false;
        if (h->test) {
            if (!adapter_write(h, p, args + 3, payload, out)) return false;
        } else {
            // A reaped status must still be emitted in POLL, even after a write races exit.
            struct pollfd ready = {.fd = t->pidfd, .events = POLLIN};
            if (t->pidfd >= 0 && poll(&ready, 1, 0) > 0) out->b = 1;
            else terminal_write(t, args + 3, payload, out);
        }
        if (h->trace) {
            route(h, "write", p->handle);
            fputs("write ", h->trace);
            record_bytes(h->trace, (const unsigned char *)(args + 3), payload);
            fprintf(h->trace, " %" PRId64 "\n", out->a);
        }
        return true;
    }
    case RESIZE: {
        if (!geometry(args[1], args[2])) return false;
        p->cols = args[1];
        p->rows = args[2];
        out->a = adapter_take_resize_error(h, p) ||
                 !terminal_resize(t, (int)p->cols, (int)p->rows);
        route(h, "resize", p->handle);
        if (h->trace) {
            fprintf(h->trace, "op resize %" PRId64 " %" PRId64, args[1], args[2]);
            if (!out->a) fputs(" applied\n", h->trace);
            else {
                struct winsize size = {0};
                ioctl(t->master, TIOCGWINSZ, &size);
                fprintf(h->trace, " previous %u %u\n", size.ws_col, size.ws_row);
            }
        }
        return true;
    }
    case PAUSE: case RESUME:
        t->paused = op == PAUSE;
        if (h->trace) fprintf(h->trace, "op %s\n", t->paused ? "pause" : "resume");
        return true;
    case CLOSE_PTY: {
        if (t->child <= 0) return true;
        adapter_before_close(h, p);
        bool ended = t->ended;
        if (!terminal_close(t)) { out->b = 1; return false; }
        route(h, "close", p->handle);
        if (h->trace) fputs("op close pty\n", h->trace);
        if (!ended) {
            *out = event(END, p->handle, END_CANCELLED, 0);
            record_event(h->trace, out);
            if (h->trace) fprintf(h->trace, "time close %" PRId64 "\n", monotonic_ns());
        }
        if (h->active == p->handle) {
            window_copy_cancel(h);
            h->active = 0;
        }
        p->handle = 0;
        return true;
    }
    case SIGNAL: {
        int sig = args[1] == 1 ? SIGHUP : args[1] == 2 ? SIGINT : args[1] == 3 ? SIGTERM : 0;
        out->a = !sig || !terminal_signal(t, sig);
        return true;
    }
    default: return false;
    }
}

int main(int argc, char **argv) {
    bool headless = argc == 2 && !strcmp(argv[1], "--headless-contract");
    bool testing = headless || (argc == 2 && !strcmp(argv[1], "--contract"));
    bool tracing = testing || (argc > 1 && !strcmp(argv[1], "--trace"));
    int first = !testing && tracing ? 2 : 1;
    char *default_shell[] = {"/bin/sh", "-i", NULL};
    struct host host = {
        .next_handle = PTY,
        .headless = headless,
        .layouts = !testing && (!tracing || !getenv("NITTY_TEST_V1")),
        .program = argc > first ? argv + first : default_shell,
        .cwd = getenv("NITTY_SHELL_CWD"),
        .config_state = config_at_launch(),
    };
    // Open only on explicit test or trace launch. Production input may contain secrets.
    if (tracing) {
        host.trace = fopen("driver.trace", "wx");
        if (!host.trace || setvbuf(host.trace, NULL, _IOLBF, 0) != 0) return 2;
    }
    if (testing && !adapter_open(&host)) return 2;

    const char *const methods[] = {"nitty_contract_v1=int32()", NULL};
    npkdrv sdk = {0};
    int status = 2;
    if (npkdrv_init(&sdk, npkdrv_iface_hash(methods)) != 0) goto done;
    // The SDK keeps the received memfd mapped and open. Neither it nor
    // the Bridge socket, trace, or scenario may survive the shell's exec.
    if (syscall(SYS_close_range, 3u, ~0u, CLOSE_RANGE_CLOEXEC) < 0) goto done;
    npkdrv_desc desc;
    int result;
    bool negotiated = false;
    while ((result = npkdrv_next(&sdk, &desc)) > 0) {
        if (desc.arg_off != sdk.bulk_offset || desc.arg_off > sdk.shm_size ||
            desc.arg_len < 24 || desc.arg_len > sdk.shm_size - desc.arg_off ||
            desc.resp_off != ((desc.arg_off + desc.arg_len + 7) & ~UINT64_C(7)) ||
            desc.resp_off > sdk.shm_size || sizeof(struct batch) > sdk.shm_size - desc.resp_off)
            goto done;
        const int64_t *args = (const int64_t *)(sdk.shm + desc.arg_off);
        unsigned char *output = sdk.shm + desc.resp_off;
        bool ok;
        if (desc.kernel_id == GET_CONFIG) {
            ok = negotiated && host.config_state == CONFIG_PENDING &&
                 desc.arg_len == CONFIG_GET_SIZE && sizeof(struct config_input) <= sdk.shm_size - desc.resp_off;
            if (ok) {
                struct config_input *input = (struct config_input *)output;
                config_read(input);
                if (input->status == CONFIG_OK) host.config_state = CONFIG_READ;
            }
        } else if (desc.kernel_id == POLL) {
            struct batch response = {0};
            ok = negotiated && desc.arg_len == 24 && poll_host(&host, args[0], &response);
            memcpy(output, &response, sizeof(response));
        } else {
            struct event response = {0};
            ok = (negotiated || desc.kernel_id == HELLO) &&
                 serve(&host, desc.kernel_id, args, desc.arg_len - 24, &response);
            if (desc.kernel_id == HELLO) negotiated = response.a == VERSION;
            memcpy(output, &response, sizeof(response));
        }
        if (!ok) { fprintf(stderr, "Invalid Nitty request or stimulus, op=%u\n", desc.kernel_id); goto done; }
        if (npkdrv_complete(desc.seq, 0) != 0) goto done;
    }
    status = result < 0 ? 2 : 0;
done:
    adapter_close(host.test);
    for (size_t i = 0; i < SESSION_CAP; ++i)
        if (!terminal_close(&host.panes[i].pty)) status = 2;
    window_close(host.window);
    if (host.trace) fclose(host.trace);
    return status;
}
