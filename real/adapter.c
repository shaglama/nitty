// By Sol (OpenAI), task by Muse Wonder (Meta).
#define _GNU_SOURCE
#include "host.h"

#include <X11/keysym.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct adapter_pane {
    int peer, control;
    bool resize_error;
    size_t limit, pending_count;
    struct event pending[PENDING];
};

struct adapter {
    FILE *script, *trace;
    struct adapter_pane panes[SESSION_CAP];
    bool refuse, drop_frame, die_close, targeted;
    size_t group;
    int64_t delay_left, target;
};

static struct adapter_pane *peer_of(struct host *h, struct pane *p) {
    return &h->test->panes[p - h->panes];
}

static void close_peer(struct adapter_pane *peer) {
    if (peer->peer >= 0) close(peer->peer);
    if (peer->control >= 0) close(peer->control);
    *peer = (struct adapter_pane){.peer = -1, .control = -1, .limit = PAYLOAD};
}

bool adapter_open(struct host *h) {
    struct adapter *a = calloc(1, sizeof(*a));
    if (!a) return false;
    h->test = a;
    for (size_t i = 0; i < SESSION_CAP; ++i)
        a->panes[i] = (struct adapter_pane){.peer = -1, .control = -1, .limit = PAYLOAD};
    a->target = PTY;
    a->trace = h->trace;
    a->script = fopen("scenario", "re");
    if (!a->script) return false;
    char line[32];
    if (fgets(line, sizeof(line), a->script)) {
        a->refuse = !strcmp(line, "refuse\n");
        h->layouts = !strcmp(line, "layout\n");
    }
    if (!a->refuse && !h->layouts) rewind(a->script);
    return true;
}

void adapter_close(struct adapter *a) {
    if (!a) return;
    for (size_t i = 0; i < SESSION_CAP; ++i) close_peer(&a->panes[i]);
    if (a->script) fclose(a->script);
    free(a);
}

bool adapter_refuses(struct adapter *a) { return a && a->refuse; }

bool adapter_take_drop(struct adapter *a) {
    if (!a || !a->drop_frame) return false;
    a->drop_frame = false;
    return true;
}

bool adapter_take_resize_error(struct host *h, struct pane *p) {
    if (!h->test) return false;
    struct adapter_pane *peer = peer_of(h, p);
    bool failure = peer->resize_error;
    peer->resize_error = false;
    return failure;
}

void adapter_before_close(struct host *h, struct pane *p) {
    if (!h->test) return;
    if (h->test->die_close) {
        fputs("op close pty interrupted\n", h->trace);
        _Exit(42);
    }
    close_peer(peer_of(h, p));
}

int adapter_spawn(struct host *h, struct pane *p) {
    struct adapter_pane *peer = peer_of(h, p);
    int channel[2];
    if (pipe2(channel, O_CLOEXEC) < 0) return errno;
    char source[64];
    snprintf(source, sizeof(source), "/proc/self/fd/%d", channel[0]);
    char *argv[] = {
        "/bin/sh", "-c", "exec 0<&- 1>&- 2>&-; IFS= read -r code < \"$1\"; exit \"${code:-0}\"",
        "nitty-test-peer", source, NULL
    };
    int err = fcntl(channel[0], F_SETFD, 0) < 0 ? errno :
        terminal_spawn(&p->pty, argv, NULL, NULL, (int)p->cols, (int)p->rows, &peer->peer);
    close(channel[0]);
    if (err) close(channel[1]);
    else peer->control = channel[1];
    return err;
}

static bool ready(int fd, short events) {
    struct pollfd p = {.fd = fd, .events = events};
    return poll(&p, 1, 20) > 0;
}

bool adapter_write(struct host *h, struct pane *p, const void *data, size_t length, struct event *out) {
    struct adapter_pane *a = peer_of(h, p);
    size_t offer = length < a->limit ? length : a->limit;
    if (p->pty.exited) { out->b = 1; return true; }
    if (offer) terminal_write(&p->pty, data, offer, out);
    // Verify the reported prefix on the actual slave, independent of the offer.
    unsigned char readback[PAYLOAD];
    for (size_t received = 0; received < (size_t)out->a;) {
        if (!ready(a->peer, POLLIN)) return false;
        ssize_t got = read(a->peer, readback + received, (size_t)out->a - received);
        if (got <= 0) return false;
        received += (size_t)got;
    }
    if (memcmp(data, readback, (size_t)out->a)) return false;
    a->limit = PAYLOAD;
    p->pty.writable = (size_t)out->a < length;
    return true;
}

static int parse_hex(const char *text, unsigned char *out) {
    size_t count = strlen(text);
    if (!count || count % 2 || count / 2 > PAYLOAD ||
        strspn(text, "0123456789abcdef") != count) return -1;
    for (size_t i = 0; i < count; i += 2) {
        char pair[] = {text[i], text[i+1], 0};
        out[i/2] = (unsigned char)strtoul(pair, NULL, 16);
    }
    return (int)(count / 2);
}

static bool read_output(struct pane *p, struct adapter_pane *peer, const char *hex, struct event *ev) {
    unsigned char injected[PAYLOAD], scratch[PAYLOAD];
    int size = parse_hex(hex, injected);
    if (size < 0 || write(peer->peer, injected, (size_t)size) != size) return false;
    *ev = event(OUTPUT, p->handle, size, 0);
    for (int at = 0; at < size;) {
        if (!ready(p->pty.master, POLLIN)) return false;
        struct event part = terminal_read(&p->pty, scratch, (size_t)(size - at));
        if (part.kind != OUTPUT) return false;
        memcpy(ev->bytes + at, part.bytes, (size_t)part.a);
        at += (int)part.a;
    }
    return true;
}

static bool output_step(struct host *h, struct pane *p, const char *name, const char *value,
                        int64_t wait, struct event *ev) {
    struct adapter_pane *a = peer_of(h, p);
    struct terminal *t = &p->pty;
    if (t->ended || (a->pending_count && a->pending[a->pending_count-1].kind == END)) return false;
    if (!strcmp(name, "end")) {
        if (strcmp(value, "normal") || a->peer < 0) return false;
        close(a->peer);
        a->peer = -1;
        if (!ready(t->master, POLLIN)) return false;
        unsigned char scratch[PAYLOAD];
        *ev = terminal_read(t, scratch, sizeof(scratch));
        if (ev->kind != END || ev->a != END_NORMAL) return false;
        // A queued END becomes visible only after Resume returns it.
        t->ended = false;
    } else {
        if (!read_output(p, a, value, ev)) return false;
        if (!strcmp(name, "drop-output") || (t->paused && a->pending_count == PENDING - 1)) {
            fputs("op discard ", h->trace);
            record_bytes(h->trace, ev->bytes, (size_t)ev->a);
            fputc('\n', h->trace);
            *ev = event(END, p->handle, END_ERROR, 0);
        }
    }
    ev->handle = p->handle;
    if (!t->paused) {
        t->ended = ev->kind == END;
    } else {
        if (a->pending_count == PENDING) return false;
        a->pending[a->pending_count++] = *ev;
        *ev = (struct event){0};
        delay_ns(wait);
    }
    return true;
}

static bool take_pending(struct host *h, struct event *ev) {
    for (size_t i = 0; i < SESSION_CAP; ++i) {
        struct pane *p = &h->panes[i];
        struct adapter_pane *a = &h->test->panes[i];
        if (!p->handle || p->pty.paused || !a->pending_count) continue;
        *ev = a->pending[0];
        --a->pending_count;
        memmove(a->pending, a->pending + 1, a->pending_count * sizeof(*ev));
        if (ev->kind == END) p->pty.ended = true;
        return true;
    }
    return false;
}

static bool next_step(struct host *h, int64_t wait, struct event *ev) {
    struct adapter *a = h->test;
    if (h->outcome.kind) {
        *ev = h->outcome;
        h->outcome.kind = IDLE;
        return true;
    }
    if (take_pending(h, ev)) return true;
    char line[256];
    for (;;) {
        if (a->delay_left) {
            int64_t slice = a->delay_left < wait ? a->delay_left : wait;
            delay_ns(slice);
            a->delay_left -= slice;
            wait -= slice;
            if (a->delay_left) return true;
        }
        if (!fgets(line, sizeof(line), a->script)) break;
        char name[32] = "", value[129] = "";
        long long second = 0;
        if (sscanf(line, "%31s %128s %lld", name, value, &second) < 1) continue;
        long long first = strtoll(value, NULL, 10);
        if (!strcmp(name, "batch")) {
            if (a->group || first < 1 || first > BATCH) return false;
            a->group = (size_t)first;
            continue;
        }
        if (!strcmp(name, "after")) {
            if (first < 0) return false;
            a->delay_left = first;
            fprintf(a->trace, "time ready %lld %lld\n", (long long)monotonic_ns(), first);
            continue;
        }
        if (!strcmp(name, "target")) {
            if (first < 1 || first > INT64_MAX - PTY) return false;
            a->targeted = true;
            a->target = PTY + first - 1;
            continue;
        }
        if (!strcmp(name, "window")) { a->targeted = false; continue; }
        struct pane *p = find_pane(h, a->target);
        struct adapter_pane *peer = p ? peer_of(h, p) : NULL;
        if (!strcmp(name, "pty-size")) {
            struct winsize size;
            if (!peer || ioctl(p->pty.master, TIOCGWINSZ, &size) < 0 ||
                size.ws_col != first || size.ws_row != second) return false;
            fprintf(a->trace, "op pty size %d %d\n", size.ws_col, size.ws_row);
            continue;
        }
        if (!strcmp(name, "limit")) {
            if (!peer || first < 0 || first > PAYLOAD) return false;
            peer->limit = (size_t)first;
            continue;
        }
        if (!strcmp(name, "refuse-copy")) { window_copy_refuse(h->window); continue; }
        if (!strcmp(name, "clipboard-is")) {
            unsigned char expected[PAYLOAD];
            int length = *value ? parse_hex(value, expected) : 0;
            if (length < 0 || !window_clipboard_matches(h->window, expected, (size_t)length)) return false;
            continue;
        }
        if (!strcmp(name, "drop-frame")) { a->drop_frame = true; continue; }
        if (!strcmp(name, "resize-error")) {
            if (!peer) return false;
            peer->resize_error = true;
            continue;
        }
        if (!strcmp(name, "die-close")) { a->die_close = true; continue; }
        if (!strcmp(name, "hold")) {
            fputs("op hold\n", a->trace);
            delay_ns(INT64_C(2000000000));
            return false;
        }
        if (!strcmp(name, "die")) { fputs("op die\n", a->trace); _Exit(42); }
        if (!strcmp(name, "idle")) break;
        if (!strcmp(name, "output") || !strcmp(name, "drop-output") || !strcmp(name, "end"))
            return p && output_step(h, p, name, value, wait, ev);
        if (!strcmp(name, "exit")) {
            if (!peer || first < 0 || first > 255 || dprintf(peer->control, "%lld\n", first) < 0 ||
                !ready(p->pty.pidfd, POLLIN) || !terminal_exit(&p->pty, ev, false)) return false;
            ev->handle = p->handle;
            return true;
        }
        if (!strcmp(name, "writable")) {
            if (!p || !p->pty.writable || !ready(p->pty.master, POLLOUT)) return false;
            p->pty.writable = false;
            *ev = event(WRITABLE, p->handle, 0, 0);
            return true;
        }
        if (!strcmp(name, "key")) {
            unsigned long symbol = (unsigned long)first;
            switch (first) {
            case 1: symbol = XK_Return; break;
            case 2: symbol = XK_Escape; break;
            case 0x110006: symbol = XK_Prior; break;
            case 0x110007: symbol = XK_Next; break;
            }
            if (!window_key(symbol, (unsigned)second, ev)) {
                if (first < 0x20 || first > 0x7e) return false;
                *ev = event(KEY, DISPLAY, first, second);
            }
            if (window_copy_input(h, ev, 0)) { *ev = (struct event){0}; continue; }
            return true;
        }
        if (!strcmp(name, "text") || !strcmp(name, "paste")) {
            *ev = event(!strcmp(name, "text") ? TEXT : PASTE, DISPLAY, 0, second);
            ev->a = parse_hex(value, ev->bytes);
            if (ev->a < 0) return false;
            if (window_copy_input(h, ev, 0)) { *ev = (struct event){0}; continue; }
            return true;
        }
        if (!strcmp(name, "resize")) {
            if (!geometry(first, second)) return false;
            if (a->targeted) {
                if (!p) return false;
                *ev = event(SIZED, p->handle, first, second);
                return true;
            }
            if (!window_resize_for_test(h->window, (int)first, (int)second)) return false;
            h->cols = first;
            h->rows = second;
            *ev = event(SIZED, DISPLAY, first, second);
            return true;
        }
        if (!strcmp(name, "redraw")) {
            record_retained(h);
            if (!window_redraw(h)) return false;
            *ev = event(REDRAW, DISPLAY, 0, 0);
            return true;
        }
        if (!strcmp(name, "window-focus")) {
            if (!h->focus_events || first < 0 || first > 1 || second != 0) return false;
            *ev = event(WINDOW_FOCUS, DISPLAY, first, 0);
            return true;
        }
        int kind = !strcmp(name, "close") ? REQUEST_CLOSE : !strcmp(name, "pause") ?
                   REQUEST_PAUSE : !strcmp(name, "resume") ? REQUEST_RESUME :
                   !strcmp(name, "spawn") ? REQUEST_SPAWN :
                   !strcmp(name, "activate") || !strcmp(name, "focus") ? REQUEST_ACTIVATE :
                   !strcmp(name, "split") ? REQUEST_SPLIT : IDLE;
        if (!kind) return false;
        *ev = event(kind, DISPLAY, !strcmp(name, "focus"), 0);
        return true;
    }
    delay_ns(wait);
    return true;
}

int adapter_poll(struct host *h, int64_t wait, struct batch *batch) {
    struct adapter *a = h->test;
    struct event ev = {0};
    if (!next_step(h, wait, &ev)) return -1;
    if (!ev.kind) return a->group ? -1 : 0;
    batch->events[batch->count++] = ev;
    size_t extra = a->group ? a->group - 1 : 0;
    a->group = 0;
    if (!extra && ev.kind != REQUEST_CLOSE) {
        while (batch->count < BATCH && take_pending(h, &ev))
            batch->events[batch->count++] = ev;
    }
    while (extra-- && batch->count < BATCH) {
        if (ev.kind == REQUEST_CLOSE) return -1;
        ev = (struct event){0};
        if (!next_step(h, 0, &ev) || !ev.kind) return -1;
        batch->events[batch->count++] = ev;
    }
    return 0;
}
