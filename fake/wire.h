// By Sol (OpenAI), task by Muse Wonder (Meta).
#ifndef NITTY_FAKE_WIRE_H
#define NITTY_FAKE_WIRE_H

#include <stdint.h>

// The Nitty test seam. The SDK owns Bridge transport and startup.
enum operation { HELLO = 1, OPEN, SPAWN, POLL, WRITE, RESIZE, PRESENT,
                 PAUSE, RESUME, CLOSE_PTY, CLOSE_DISPLAY, PALETTE, TITLE, SIGNAL, SELECT_PTY, PRESENT_LAYOUT, GET_CONFIG, APPLY_CONFIG };
enum event_kind { IDLE, KEY, TEXT, PASTE, OUTPUT, WRITABLE, EXITED, END,
                  SIZED, REDRAW, ACCEPTED, DROPPED, REQUEST_CLOSE,
                  REQUEST_PAUSE, REQUEST_RESUME, REQUEST_SPAWN, REQUEST_ACTIVATE, REQUEST_SPLIT,
                  WINDOW_FOCUS };
enum { VERSION = 1, SESSION_CAP = 2, DISPLAY = 41, PTY = 73, PAYLOAD = 64, MAX_COLS = 16,
       MAX_ROWS = 8, PENDING = 8, BATCH = 8, FRAME_HEADER = 7, CELL_WORDS = 6,
       MAX_WAIT_NS = 25000000 };
enum { FOCUS_V1 = 4, COPY_V1 = 8 };

enum { CONFIG_FILE_CAP = 4096, CONFIG_NAME_CAP = 32, CONFIG_LINE_CAP = 255,
       CONFIG_ARG_CAP = 8, CONFIG_GET_SIZE = 800, CONFIG_V1 = 2 };
enum config_state { CONFIG_DISABLED, CONFIG_PENDING, CONFIG_READ, CONFIG_APPLIED };

struct event {
    int64_t kind, handle, a, b;
    unsigned char bytes[PAYLOAD];
};

struct batch {
    int64_t count;
    struct event events[BATCH];
};

#endif
