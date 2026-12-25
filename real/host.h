// By Sol (OpenAI), task by Muse Wonder (Meta).
#ifndef NITTY_REAL_HOST_H
#define NITTY_REAL_HOST_H

#include "../fake/copy.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <sys/types.h>

enum { END_NORMAL = 1, END_ERROR, END_CANCELLED };

struct terminal {
    int master, pidfd;
    pid_t child;
    bool paused, writable, ended, exited;
};

struct pane {
    struct terminal pty;
    int64_t handle, cols, rows;
};

struct window;
struct adapter;
struct host {
    struct window *window;
    struct pane panes[SESSION_CAP];
    int64_t active, next_handle;
    struct adapter *test;
    FILE *trace;
    bool headless, layouts, composite, focus_events, copy_feature, copy_enabled;
    unsigned frame_wraps;
    struct event outcome;
    int64_t cols, rows;
    int64_t frame[RETAINED_WORDS];
    size_t frame_words;
    char **program;
    const char *cwd;
    enum config_state config_state;
    char spawn_text[3][CONFIG_LINE_CAP + 1];
    char *spawn_argv[CONFIG_ARG_CAP + 2];
    const char *profile_cwd;
};

static inline struct event event(int64_t kind, int64_t handle, int64_t a, int64_t b) {
    return (struct event){.kind = kind, .handle = handle, .a = a, .b = b};
}

static inline bool geometry(int64_t cols, int64_t rows) {
    return cols > 0 && cols <= MAX_COLS && rows > 0 && rows <= MAX_ROWS;
}

static inline struct pane *find_pane(struct host *h, int64_t handle) {
    if (handle <= 0) return NULL;
    for (size_t i = 0; i < SESSION_CAP; ++i)
        if (h->panes[i].handle == handle) return &h->panes[i];
    return NULL;
}

int64_t monotonic_ns(void);
void delay_ns(int64_t ns);
void record_event(FILE *trace, const struct event *ev);
void record_frame(struct host *h, const int64_t *frame, size_t words, bool drop);
void record_retained(struct host *h);
void record_bytes(FILE *trace, const unsigned char *bytes, size_t count);

struct window *window_open(int cols, int rows, bool headless);
void window_close(struct window *w);
void window_clipboard_close(struct window *w, FILE *trace, int64_t wait);
bool window_copy_input(struct host *h, const struct event *ev, unsigned long time);
void window_copy_cancel(struct host *h);
void window_copy_refuse(struct window *w);
bool window_clipboard_matches(struct window *w, const unsigned char *text, size_t length);
int window_fd(struct window *w);
bool window_draw(struct window *w, const int64_t *frame, const struct layout_view *layout, bool ring);
bool window_redraw(struct host *h);
void window_palette(struct window *w, const int64_t *colors);
void window_title(struct window *w, const char *utf8, size_t length);
bool window_next(struct host *h, struct event *ev);
bool window_resize_for_test(struct window *w, int cols, int rows);
bool window_key(unsigned long symbol, unsigned modifiers, struct event *ev);

int terminal_spawn(struct terminal *t, char **argv, const char *cwd, const char *profile_cwd,
                   int cols, int rows, int *peer);
bool terminal_resize(struct terminal *t, int cols, int rows);
struct event terminal_read(struct terminal *t, unsigned char *scratch, size_t cap);
bool terminal_exit(struct terminal *t, struct event *ev, bool wait);
void terminal_write(struct terminal *t, const void *data, size_t length, struct event *response);
bool terminal_signal(struct terminal *t, int sig);
bool terminal_close(struct terminal *t);

bool adapter_open(struct host *h);
void adapter_close(struct adapter *test);
bool adapter_refuses(struct adapter *test);
int adapter_spawn(struct host *h, struct pane *p);
int adapter_poll(struct host *h, int64_t wait, struct batch *batch);
bool adapter_take_drop(struct adapter *test);
bool adapter_take_resize_error(struct host *h, struct pane *p);
bool adapter_write(struct host *h, struct pane *p, const void *data, size_t length, struct event *response);
void adapter_before_close(struct host *h, struct pane *p);

#endif
