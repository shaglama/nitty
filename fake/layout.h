// By Sol (OpenAI), task by Muse Wonder (Meta).
#ifndef NITTY_LAYOUT_H
#define NITTY_LAYOUT_H

#include "wire.h"

#include <stdbool.h>
#include <stddef.h>
#include <string.h>

enum { LAYOUT_V1 = 1, TABS = 1, SPLIT = 2, LAYOUT_HEADER = 4, TAB_SCALARS = 24,
       TAB_WORDS = 2 + TAB_SCALARS / 2,
       FRAME_WORDS = FRAME_HEADER + CELL_WORDS * MAX_COLS * MAX_ROWS,
       RETAINED_WORDS = FRAME_WORDS + LAYOUT_HEADER + SESSION_CAP * TAB_WORDS + 1 };

struct layout_view {
    int64_t mode, cols, rows, active;
    const int64_t *tabs[SESSION_CAP];
    const int64_t *frames[SESSION_CAP];
    int64_t owners[SESSION_CAP];
};

static inline bool unicode_scalar(uint32_t cp) {
    return cp <= 0x10ffff && (cp < 0xd800 || cp > 0xdfff);
}

static inline uint32_t tab_scalar(const int64_t *tab, size_t at) {
    uint32_t scalar;
    memcpy(&scalar, (const unsigned char *)(tab + 2) + at * sizeof(scalar), sizeof(scalar));
    return scalar;
}

static inline bool frame_header(const int64_t *frame, int64_t cols, int64_t rows) {
    return frame[0] == cols && frame[1] == rows &&
           frame[2] >= 0 && frame[2] < rows && frame[3] >= 0 && frame[3] < cols &&
           frame[4] >= 0 && frame[4] <= 1 && frame[5] >= 0 && frame[5] <= 2 &&
           frame[6] >= 0 && frame[6] <= 1;
}

static inline bool layout_view(const int64_t *data, size_t words, struct layout_view *view) {
    if (words < LAYOUT_HEADER || words > RETAINED_WORDS) return false;
    *view = (struct layout_view){.mode = data[0], .cols = data[1], .rows = data[2], .active = data[3]};
    if (view->cols < 1 || view->cols > MAX_COLS || view->rows < 1 || view->rows > MAX_ROWS ||
        view->active < PTY) return false;
    size_t at = LAYOUT_HEADER;
    unsigned count = 1;
    int64_t pane_cols = view->cols;
    if (view->mode == TABS) {
        if (words < at + SESSION_CAP * TAB_WORDS) return false;
        bool active_tab = false;
        for (unsigned i = 0; i < SESSION_CAP; ++i, at += TAB_WORDS) {
            const int64_t *tab = data + at;
            if (i && !tab[0] && !tab[1]) continue;
            if (tab[0] < PTY || (i && tab[0] == view->tabs[0][0]) ||
                tab[1] < 0 || tab[1] > 1000) return false;
            for (size_t j = 0; j < (size_t)tab[1] && j < TAB_SCALARS; ++j)
                if (!unicode_scalar(tab_scalar(tab, j))) return false;
            active_tab |= tab[0] == view->active;
            view->tabs[i] = tab;
        }
        if (!active_tab) return false;
    } else if (view->mode == SPLIT && view->cols >= 3) {
        count = SESSION_CAP;
        pane_cols = (view->cols - 1) / 2;
    } else {
        return false;
    }

    size_t frame_words = FRAME_HEADER + CELL_WORDS * (size_t)(pane_cols * view->rows);
    if (words != at + count * (1 + frame_words)) return false;
    bool active_frame = false;
    for (unsigned i = 0; i < count; ++i, at += 1 + frame_words) {
        int64_t owner = data[at];
        const int64_t *frame = data + at + 1;
        if (owner < PTY || (i && owner == view->owners[0]) ||
            !frame_header(frame, pane_cols, view->rows)) return false;
        view->owners[i] = owner;
        view->frames[i] = frame;
        active_frame |= owner == view->active;
    }
    return active_frame;
}

#endif
