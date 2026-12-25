// By Sol (OpenAI), task by Muse Wonder (Meta).
#ifndef NITTY_COPY_H
#define NITTY_COPY_H

#include "layout.h"
#include <stdio.h>

enum { COPY_SCALARS = 4, COPY_CAP = MAX_COLS * MAX_ROWS * COPY_SCALARS * 4 + MAX_ROWS };
enum copy_selection { COPY_NONE, COPY_CHARACTERS, COPY_LINES, COPY_BLOCK };
enum copy_action { COPY_UNHANDLED, COPY_CONSUMED, COPY_REDRAW, COPY_CANCEL, COPY_COMMIT };
enum clipboard_outcome { CLIP_ACCEPTED, CLIP_UNSUPPORTED, CLIP_INVALID, CLIP_CAPACITY, CLIP_REFUSED };

struct copy_mode {
    int64_t frame[FRAME_WORDS];
    int cursor, anchor;
    unsigned wraps;
    enum copy_selection selection;
    bool active;
};

struct clipboard {
    unsigned char text[COPY_CAP];
    size_t length;
    bool owned;
};

static inline const int64_t *active_frame(const int64_t *data, size_t words, bool composite,
                                         int64_t owner) {
    if (!words || !owner) return NULL;
    if (!composite) return data;
    struct layout_view view;
    if (layout_view(data, words, &view) && view.active == owner) {
        for (unsigned i = 0; i < SESSION_CAP; ++i)
            if (view.owners[i] == owner) return view.frames[i];
    }
    return NULL;
}

static inline bool copy_shortcut(int64_t code, int64_t mods) {
    return mods == 3 && (code == 'x' || code == 'X');
}

static inline const int64_t *copy_cell(const struct copy_mode *mode, int position) {
    return mode->frame + FRAME_HEADER + CELL_WORDS * position;
}

static inline int copy_base(const struct copy_mode *mode, int position) {
    if (position % mode->frame[0] && !(copy_cell(mode, position)[1] >> 8)) return position - 1;
    return position;
}

static inline bool copy_space(const int64_t *cell) {
    int count = cell[1] & 255;
    return !count || (count == 1 && cell[2] == ' ');
}

static inline void copy_begin(struct copy_mode *mode, const int64_t *frame, unsigned wraps) {
    if (!frame) return;
    size_t words = FRAME_HEADER + CELL_WORDS * (size_t)(frame[0] * frame[1]);
    memcpy(mode->frame, frame, words * sizeof(*frame));
    mode->wraps = wraps;
    mode->cursor = copy_base(mode, (int)(frame[2] * frame[0] + frame[3]));
    mode->selection = COPY_NONE;
    mode->active = true;
}

static inline bool copy_word_cell(const struct copy_mode *mode, int position) {
    return !copy_space(copy_cell(mode, copy_base(mode, position)));
}

static inline bool copy_same_word(const struct copy_mode *mode, int left, int right) {
    int cols = (int)mode->frame[0];
    return copy_word_cell(mode, left) && copy_word_cell(mode, right) &&
           (left / cols == right / cols || (mode->wraps & (1u << (left / cols))));
}

static inline int copy_word_motion(const struct copy_mode *mode, int key) {
    int position = mode->cursor;
    int last = (int)(mode->frame[0] * mode->frame[1]) - 1;
    if (key == 'b') {
        if (position > 0) --position;
        while (position > 0 && !copy_word_cell(mode, position)) --position;
        while (position > 0 && copy_same_word(mode, position - 1, position)) --position;
    } else if (key == 'w') {
        while (position < last && copy_same_word(mode, position, position + 1)) ++position;
        if (position < last) ++position;
        while (position < last && !copy_word_cell(mode, position)) ++position;
    } else {
        int span = (int)(copy_cell(mode, position)[1] >> 8);
        if (position + span <= last) position += span;
        else return position;
        while (position < last && !copy_word_cell(mode, position)) ++position;
        while (position < last && copy_same_word(mode, position, position + 1)) ++position;
    }
    return copy_base(mode, position);
}

static inline enum copy_action copy_key(struct copy_mode *mode, int64_t code, int64_t mods) {
    if (!mode->active) return COPY_UNHANDLED;
    if (mods == 2 && (code == 'v' || code == 'V')) {
        if (!mode->selection) mode->anchor = mode->cursor;
        mode->selection = COPY_BLOCK;
        return COPY_REDRAW;
    }
    if (mods & ~1) return COPY_CONSUMED;
    int cols = (int)mode->frame[0], rows = (int)mode->frame[1];
    int row = mode->cursor / cols, col = mode->cursor % cols;
    switch (code) {
    case 'q': case 2: return COPY_CANCEL;
    case 'y': case 1: case 0x110021: return COPY_COMMIT;
    case 'v': case 'V':
        if (!mode->selection) mode->anchor = mode->cursor;
        mode->selection = code == 'v' ? COPY_CHARACTERS : COPY_LINES;
        return COPY_REDRAW;
    case 'o':
        if (mode->selection) {
            int old = mode->cursor;
            mode->cursor = mode->anchor;
            mode->anchor = old;
        }
        return COPY_REDRAW;
    case 'h': --col; break;
    case 'l': col += (int)(copy_cell(mode, mode->cursor)[1] >> 8); break;
    case 'j': ++row; break;
    case 'k': --row; break;
    case '0': col = 0; break;
    case '^':
        col = 0;
        while (col < cols - 1 && copy_space(copy_cell(mode, row * cols + col))) ++col;
        break;
    case '$': col = cols - 1; break;
    case 'g': row = 0; col = 0; break;
    case 'G': row = rows - 1; col = 0; break;
    case 0x110006: row = 0; break;         // Page Up within the visible snapshot.
    case 0x110007: row = rows - 1; break; // Page Down.
    case 'w': case 'b': case 'e':
        mode->cursor = copy_word_motion(mode, (int)code);
        return COPY_REDRAW;
    default: return COPY_CONSUMED;
    }
    row = row < 0 ? 0 : row >= rows ? rows - 1 : row;
    col = col < 0 ? 0 : col >= cols ? cols - 1 : col;
    mode->cursor = copy_base(mode, row * cols + col);
    return COPY_REDRAW;
}

static inline enum copy_action copy_event(struct copy_mode *mode, const struct event *ev) {
    if (!mode->active) return COPY_UNHANDLED;
    if (ev->kind == KEY) return copy_key(mode, ev->a, ev->b);
    if (ev->kind == TEXT)
        return ev->a == 1 ? copy_key(mode, ev->bytes[0], 0) : COPY_CONSUMED;
    if (ev->kind == PASTE) return COPY_CONSUMED;
    return COPY_UNHANDLED;
}

static inline void copy_range(const struct copy_mode *mode, int row, int *first, int *stop) {
    int cols = (int)mode->frame[0];
    int low = mode->cursor < mode->anchor ? mode->cursor : mode->anchor;
    int high = mode->cursor > mode->anchor ? mode->cursor : mode->anchor;
    *first = *stop = 0;
    if (!mode->selection || row < low / cols || row > high / cols) return;
    *stop = cols;
    if (mode->selection == COPY_CHARACTERS) {
        if (row == low / cols) *first = low % cols;
        if (row == high / cols) *stop = high % cols + 1;
    } else if (mode->selection == COPY_BLOCK) {
        int a = low % cols, b = high % cols;
        *first = a < b ? a : b;
        *stop = (a > b ? a : b) + 1;
    }
    *first = copy_base(mode, row * cols + *first) % cols;
    if (*stop < cols && !(copy_cell(mode, row * cols + *stop)[1] >> 8)) ++*stop;
}

static inline size_t copy_utf8(uint32_t cp, unsigned char *out) {
    if (cp < 0x80) { out[0] = (unsigned char)cp; return 1; }
    size_t bytes = cp < 0x800 ? 2 : cp < 0x10000 ? 3 : 4;
    for (size_t i = bytes - 1; i > 0; --i, cp >>= 6)
        out[i] = (unsigned char)(0x80 | (cp & 63));
    static const unsigned char prefixes[] = {0xc0, 0xe0, 0xf0};
    out[0] = (unsigned char)(prefixes[bytes - 2] | cp);
    return bytes;
}

static inline size_t copy_text(const struct copy_mode *mode, unsigned char out[COPY_CAP]) {
    int cols = (int)mode->frame[0];
    int last = (mode->cursor > mode->anchor ? mode->cursor : mode->anchor) / cols;
    size_t length = 0;
    for (int row = 0; row <= last; ++row) {
        int first, stop;
        copy_range(mode, row, &first, &stop);
        if (first == stop) continue;
        bool wraps = mode->wraps & (1u << row);
        if (!wraps) {
            while (stop > first) {
                int tail = copy_base(mode, row * cols + stop - 1);
                if (!copy_space(copy_cell(mode, tail))) break;
                stop = tail % cols;
            }
        }
        for (int col = first; col < stop; ++col) {
            const int64_t *cell = copy_cell(mode, row * cols + col);
            if (!(cell[1] >> 8)) continue;
            int count = cell[1] & 255;
            if (!count) out[length++] = ' ';
            for (int i = 0; i < count && i < COPY_SCALARS; ++i) {
                uint32_t cp = (uint32_t)cell[2+i];
                length += copy_utf8(unicode_scalar(cp) ? cp : 0xfffd, out + length);
            }
        }
        if ((!wraps && row < last) || (row == last && mode->selection == COPY_LINES))
            out[length++] = '\n';
    }
    return length;
}

static inline enum clipboard_outcome set_clipboard(struct clipboard *clipboard, int64_t handle,
                                                  bool supported, const unsigned char *text,
                                                  size_t length) {
    if (!supported) return CLIP_UNSUPPORTED;
    if (!clipboard || handle != DISPLAY) return CLIP_INVALID;
    if (length > COPY_CAP) return CLIP_CAPACITY;
    memcpy(clipboard->text, text, length);
    clipboard->length = length;
    clipboard->owned = true;
    return CLIP_ACCEPTED;
}

static inline void record_clipboard(FILE *trace, size_t length, enum clipboard_outcome outcome) {
    if (!trace) return;
    static const char *const names[] = {"accepted", "dropped unsupported", "dropped handle",
                                       "dropped capacity", "dropped host"};
    fprintf(trace, "clipboard CLIPBOARD %zu %s\n", length, names[outcome]);
}

#endif
