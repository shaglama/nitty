// By Sol (OpenAI), task by Muse Wonder (Meta).
#include "host.h"

#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/keysym.h>
#include <cairo-xlib.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <locale.h>
#include <pango/pangocairo.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { CELL_W = 12, CELL_H = 22, TEXT_CAP = 4096, CLIP_CAP = 65536 };

struct window {
    Display *dpy;
    Window id;
    XIM im;
    XIC ic;
    Atom wm_protocols, wm_delete, clipboard, utf8, property, incr, net_name;
    Atom targets, timestamp, manager, save_targets, save_property;
    Time clipboard_time;
    struct copy_mode copy;
    struct clipboard copied;
    bool refuse_copy, discard_paste;
    cairo_surface_t *surface;
    PangoFontDescription *font;
    unsigned color[258];
    unsigned char input[CLIP_CAP], text[TEXT_CAP];
    size_t selection_size;
    size_t size, at;
    bool paste, started, selecting, incremental, failed, mapped;
    int64_t paste_deadline, blink_due;
    int width, height, chrome;
};

static void size_hints(struct window *w) {
    XSizeHints hints = {
        .flags = PMinSize | PMaxSize | PResizeInc | PBaseSize,
        .min_width = CELL_W, .min_height = CELL_H + w->chrome,
        .max_width = MAX_COLS * CELL_W, .max_height = MAX_ROWS * CELL_H + w->chrome,
        .width_inc = CELL_W, .height_inc = CELL_H, .base_height = w->chrome,
    };
    XSetWMNormalHints(w->dpy, w->id, &hints);
}

struct window *window_open(int cols, int rows, bool headless) {
    struct window *w = calloc(1, sizeof(*w));
    if (!w) return NULL;
    w->width = cols * CELL_W;
    w->height = rows * CELL_H + w->chrome;
    w->font = pango_font_description_from_string("Monospace 11");
    w->color[256] = 0xe5e5e5;
    if (headless) {
        w->surface = cairo_image_surface_create(CAIRO_FORMAT_RGB24, w->width, w->height);
        return w;
    }
    setlocale(LC_CTYPE, "");
    XSetLocaleModifiers("");
    w->dpy = XOpenDisplay(NULL);
    if (!w->dpy) { window_close(w); return NULL; }
    if (fcntl(window_fd(w), F_SETFD, FD_CLOEXEC) < 0) {
        window_close(w);
        return NULL;
    }
    int screen = DefaultScreen(w->dpy);
    w->id = XCreateSimpleWindow(w->dpy, RootWindow(w->dpy, screen), 0, 0,
                                w->width, w->height, 0, 0, 0);
    w->wm_protocols = XInternAtom(w->dpy, "WM_PROTOCOLS", False);
    w->wm_delete = XInternAtom(w->dpy, "WM_DELETE_WINDOW", False);
    w->clipboard = XInternAtom(w->dpy, "CLIPBOARD", False);
    w->utf8 = XInternAtom(w->dpy, "UTF8_STRING", False);
    w->property = XInternAtom(w->dpy, "NITTY_CLIPBOARD", False);
    w->incr = XInternAtom(w->dpy, "INCR", False);
    w->targets = XInternAtom(w->dpy, "TARGETS", False);
    w->timestamp = XInternAtom(w->dpy, "TIMESTAMP", False);
    w->manager = XInternAtom(w->dpy, "CLIPBOARD_MANAGER", False);
    w->save_targets = XInternAtom(w->dpy, "SAVE_TARGETS", False);
    w->save_property = XInternAtom(w->dpy, "NITTY_SAVE_TARGETS", False);
    w->net_name = XInternAtom(w->dpy, "_NET_WM_NAME", False);
    XSetWMProtocols(w->dpy, w->id, &w->wm_delete, 1);
    size_hints(w);
    w->im = XOpenIM(w->dpy, NULL, NULL, NULL);
    if (!w->im) {
        XSetLocaleModifiers("@im=none");
        w->im = XOpenIM(w->dpy, NULL, NULL, NULL);
    }
    long mask = ExposureMask | StructureNotifyMask | KeyPressMask | FocusChangeMask |
                PropertyChangeMask | ButtonPressMask;
    if (w->im) {
        w->ic = XCreateIC(w->im, XNInputStyle, XIMPreeditNothing | XIMStatusNothing,
                          XNClientWindow, w->id, XNFocusWindow, w->id, NULL);
        unsigned long filter = 0;
        if (w->ic && !XGetICValues(w->ic, XNFilterEvents, &filter, NULL)) mask |= (long)filter;
    }
    XSelectInput(w->dpy, w->id, mask);
    w->surface = cairo_xlib_surface_create(w->dpy, w->id, DefaultVisual(w->dpy, screen),
                                           w->width, w->height);
    window_title(w, "Nitty", 5);
    XMapWindow(w->dpy, w->id);
    XFlush(w->dpy);
    return w;
}

void window_close(struct window *w) {
    if (!w) return;
    pango_font_description_free(w->font);
    if (w->surface) cairo_surface_destroy(w->surface);
    if (w->ic) XDestroyIC(w->ic);
    if (w->im) XCloseIM(w->im);
    if (w->dpy) XCloseDisplay(w->dpy);
    free(w);
}

int window_fd(struct window *w) { return ConnectionNumber(w->dpy); }

void window_title(struct window *w, const char *utf8, size_t length) {
    if (!w->dpy) return;
    XChangeProperty(w->dpy, w->id, w->net_name, w->utf8, 8, PropModeReplace,
                    (const unsigned char *)utf8, (int)length);
    XStoreName(w->dpy, w->id, utf8);
    XFlush(w->dpy);
}

void window_palette(struct window *w, const int64_t *colors) {
    for (size_t i = 0; i < 258; ++i) w->color[i] = (unsigned)colors[i];
}

static unsigned rgb(struct window *w, uint64_t field, int fallback) {
    if (field & 0x1000000) return field & 0xffffff;
    return w->color[field && field <= 256 ? field - 1 : (uint64_t)fallback];
}

static void source(cairo_t *cr, unsigned rgb) {
    cairo_set_source_rgb(cr, ((rgb >> 16) & 255) / 255.0, ((rgb >> 8) & 255) / 255.0,
                         (rgb & 255) / 255.0);
}

static void box(cairo_t *cr, int x, int y, int width, int height) {
    cairo_rectangle(cr, x, y, width, height);
    cairo_fill(cr);
}

static void glyph(struct window *w, cairo_t *cr, PangoLayout *layout,
                  const int64_t *cell, unsigned fg, int x, int y) {
    int span = cell[1] >> 8, count = cell[1] & 255;
    unsigned flags = cell[0] & 255;
    if (!span || (flags & 64)) return;
    cairo_save(cr);
    cairo_rectangle(cr, x, y, span * CELL_W, CELL_H);
    cairo_clip(cr);
    source(cr, fg);
    if (count) {
        char utf8[16];
        int used = 0;
        for (int i = 0; i < count; ++i) used += g_unichar_to_utf8((gunichar)cell[2+i], utf8 + used);
        pango_font_description_set_weight(w->font, flags & 1 ? PANGO_WEIGHT_BOLD : PANGO_WEIGHT_NORMAL);
        pango_font_description_set_style(w->font, flags & 4 ? PANGO_STYLE_ITALIC : PANGO_STYLE_NORMAL);
        pango_layout_set_font_description(layout, w->font);
        pango_layout_set_text(layout, utf8, used);
        int baseline = pango_layout_get_baseline(layout) / PANGO_SCALE;
        cairo_move_to(cr, x, y + 16 - baseline);
        pango_cairo_show_layout(cr, layout);
    }
    if (flags & 8) box(cr, x, y + 18, span * CELL_W, 1);
    if (flags & 128) box(cr, x, y + 10, span * CELL_W, 1);
    cairo_restore(cr);
}

static void draw_pane(struct window *w, cairo_t *cr, PangoLayout *layout, const int64_t *frame,
                      int left, int top, bool focused, bool ring) {
    const struct copy_mode *copy = focused && w->copy.active ? &w->copy : NULL;
    bool bell = frame[6] && ring;
    if (copy) {
        cairo_save(cr);
        cairo_rectangle(cr, left, top, frame[0] * CELL_W, frame[1] * CELL_H);
        cairo_clip(cr);
        frame = copy->frame;
    }
    const int64_t interval = 500000000;
    int64_t phase = monotonic_ns() / interval;
    for (int y = 0; y < frame[1]; ++y) {
        int selected = 0, stop = 0;
        if (copy) copy_range(copy, y, &selected, &stop);
        for (int x = 0; x < frame[0]; ++x) {
            const int64_t *cell = frame + FRAME_HEADER + CELL_WORDS * (y * frame[0] + x);
            bool reverse = cell[0] & 32;
            unsigned bg = rgb(w, ((uint64_t)cell[0] >> (reverse ? 8 : 33)) & 0x1ffffff,
                              reverse ? 256 : 257);
            source(cr, x >= selected && x < stop ? 0x285586 : bg);
            box(cr, left + x * CELL_W, top + y * CELL_H, CELL_W, CELL_H);
            // Cell backgrounds are covered first, then glyphs can span two cells.
        }
    }
    for (int y = 0; y < frame[1]; ++y) {
        int selected = 0, stop = 0;
        if (copy) copy_range(copy, y, &selected, &stop);
        for (int x = 0; x < frame[0]; ++x) {
            const int64_t *cell = frame + FRAME_HEADER + CELL_WORDS * (y * frame[0] + x);
            unsigned fg = rgb(w, ((uint64_t)cell[0] >> 8) & 0x1ffffff, 256);
            unsigned bg = rgb(w, ((uint64_t)cell[0] >> 33) & 0x1ffffff, 257);
            if (cell[0] & 32) { unsigned swap = fg; fg = bg; bg = swap; }
            if (cell[0] & 2) fg = (fg & 0xfefefe) / 2 + (bg & 0xfefefe) / 2;
            if ((cell[0] & 16) && !copy) {
                w->blink_due = (phase + 1) * interval;
                if (phase & 1) continue;
            }
            if (x >= selected && x < stop) fg = 0xffffff;
            glyph(w, cr, layout, cell, fg, left + x * CELL_W, top + y * CELL_H);
        }
    }
    if (copy) {
        int x = left + copy->cursor % frame[0] * CELL_W;
        int y = top + copy->cursor / frame[0] * CELL_H;
        source(cr, 0xffd25c);
        cairo_set_line_width(cr, 2);
        cairo_rectangle(cr, x + 1, y + 1, CELL_W - 2, CELL_H - 2);
        cairo_stroke(cr);
    } else if (focused && frame[4]) {
        cairo_set_source_rgba(cr, 0.8, 0.8, 0.8, 0.55);
        int x = left + frame[3] * CELL_W, y = top + frame[2] * CELL_H;
        if (frame[5] == 1) box(cr, x, y + CELL_H - 2, CELL_W, 2);
        else if (frame[5] == 2) box(cr, x, y, 2, CELL_H);
        else box(cr, x, y, CELL_W, CELL_H);
    }
    if (copy) cairo_restore(cr);
    if (bell && w->dpy) XBell(w->dpy, 0);
}

static void draw_tabs(struct window *w, cairo_t *cr, PangoLayout *layout, const struct layout_view *view) {
    pango_font_description_set_weight(w->font, PANGO_WEIGHT_NORMAL);
    pango_font_description_set_style(w->font, PANGO_STYLE_NORMAL);
    pango_layout_set_font_description(layout, w->font);
    pango_layout_set_ellipsize(layout, PANGO_ELLIPSIZE_END);
    int count = view->tabs[1] ? 2 : 1;
    for (int i = 0; i < count; ++i) {
        const int64_t *tab = view->tabs[i];
        bool active = tab[0] == view->active;
        int left = w->width * i / count, width = w->width * (i + 1) / count - left;
        source(cr, active ? 0x394655 : 0x242a32);
        box(cr, left, 0, width, CELL_H);
        if (width < 10) continue;
        char utf8[TAB_SCALARS * 4 + 3];
        int used = 0;
        for (size_t j = 0; j < (size_t)tab[1] && j < TAB_SCALARS; ++j) {
            uint32_t cp = tab_scalar(tab, j);
            used += g_unichar_to_utf8(cp ? cp : 0xfffd, utf8 + used);
        }
        if (tab[1] > TAB_SCALARS) used += g_unichar_to_utf8(0x2026, utf8 + used);
        if (used) pango_layout_set_text(layout, utf8, used);
        else pango_layout_set_text(layout, i ? "Shell 2" : "Shell 1", -1);
        pango_layout_set_width(layout, (width - 8) * PANGO_SCALE);
        source(cr, 0xe5e5e5);
        cairo_save(cr);
        cairo_rectangle(cr, left, 0, width, CELL_H);
        cairo_clip(cr);
        cairo_move_to(cr, left + 4, 16 - pango_layout_get_baseline(layout) / PANGO_SCALE);
        pango_cairo_show_layout(cr, layout);
        cairo_restore(cr);
    }
}

static void chrome_size(struct window *w, int chrome) {
    if (chrome == w->chrome) return;
    w->height = MAX(CELL_H, w->height - w->chrome) + chrome;
    w->chrome = chrome;
    if (w->dpy) {
        size_hints(w);
        XResizeWindow(w->dpy, w->id, w->width, w->height);
        cairo_xlib_surface_set_size(w->surface, w->width, w->height);
    } else {
        cairo_surface_destroy(w->surface);
        w->surface = cairo_image_surface_create(CAIRO_FORMAT_RGB24, w->width, w->height);
    }
}

bool window_draw(struct window *w, const int64_t *frame, const struct layout_view *view, bool ring) {
    chrome_size(w, view && view->mode == TABS ? CELL_H : 0);
    cairo_t *cr = cairo_create(w->surface);
    PangoLayout *layout = pango_cairo_create_layout(cr);
    pango_layout_set_single_paragraph_mode(layout, TRUE);
    cairo_push_group(cr);
    source(cr, w->color[257]);
    cairo_paint(cr);
    w->blink_due = 0;
    if (frame) draw_pane(w, cr, layout, frame, 0, 0, true, ring);
    if (view) {
        draw_pane(w, cr, layout, view->frames[0], 0, w->chrome,
                  view->active == view->owners[0], ring);
        if (view->mode == SPLIT) {
            int left = (view->cols - view->frames[1][0]) * CELL_W;
            draw_pane(w, cr, layout, view->frames[1], left, 0,
                      view->active == view->owners[1], ring);
            source(cr, 0x586575);
            box(cr, view->cols * CELL_W / 2 - 1, 0, 2, w->height);
        } else {
            draw_tabs(w, cr, layout, view);
        }
    }
    cairo_pop_group_to_source(cr);
    cairo_paint(cr);
    bool ok = cairo_status(cr) == CAIRO_STATUS_SUCCESS;
    g_object_unref(layout);
    cairo_destroy(cr);
    cairo_surface_flush(w->surface);
    if (w->dpy) XFlush(w->dpy);
    return ok;
}

bool window_redraw(struct host *h) {
    if (!h->frame_words) return window_draw(h->window, NULL, NULL, false);
    if (!h->composite) return window_draw(h->window, h->frame, NULL, false);
    struct layout_view view;
    return layout_view(h->frame, h->frame_words, &view) &&
           window_draw(h->window, NULL, &view, false);
}

bool window_resize_for_test(struct window *w, int cols, int rows) {
    if (!w->dpy) {
        w->width = cols * CELL_W;
        w->height = rows * CELL_H + w->chrome;
        cairo_surface_destroy(w->surface);
        w->surface = cairo_image_surface_create(CAIRO_FORMAT_RGB24, w->width, w->height);
        return cairo_surface_status(w->surface) == CAIRO_STATUS_SUCCESS;
    }
    int height = rows * CELL_H + w->chrome;
    XResizeWindow(w->dpy, w->id, cols * CELL_W, height);
    XWindowAttributes attrs;
    if (!XGetWindowAttributes(w->dpy, w->id, &attrs) ||
        attrs.width != cols * CELL_W || attrs.height != height) return false;
    w->width = attrs.width;
    w->height = attrs.height;
    cairo_xlib_surface_set_size(w->surface, w->width, w->height);
    // The adapter supplies Resize and Redraw in the fixture's order.
    while (XPending(w->dpy)) {
        XEvent ignored;
        XNextEvent(w->dpy, &ignored);
    }
    return true;
}

bool window_key(unsigned long symbol, unsigned modifiers, struct event *ev) {
    // The order is the v1 wire layout, independent of X11 keycodes.
    static const KeySym names[] = {
        XK_Left, XK_Right, XK_Up, XK_Down, XK_Home, XK_End, XK_Prior, XK_Next,
        XK_Insert, XK_Delete, XK_F1, XK_F2, XK_F3, XK_F4, XK_F5, XK_F6,
        XK_F7, XK_F8, XK_F9, XK_F10, XK_F11, XK_F12, XK_ISO_Left_Tab,
        XK_KP_Left, XK_KP_Right, XK_KP_Up, XK_KP_Down, XK_KP_Home, XK_KP_End,
        XK_KP_Prior, XK_KP_Next, XK_KP_Insert, XK_KP_Delete, XK_KP_Begin,
        XK_KP_Enter, XK_KP_Tab, XK_KP_Space, XK_KP_Multiply, XK_KP_Add,
        XK_KP_Separator, XK_KP_Subtract, XK_KP_Decimal, XK_KP_Divide, XK_KP_Equal,
    };
    int64_t code = 0;
    switch (symbol) {
    case XK_Return: code = 1; break;
    case XK_Escape: code = 2; break;
    case XK_Tab: code = 3; break;
    case XK_BackSpace: code = 4; break;
    default:
        for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); ++i)
            if (symbol == names[i]) { code = 0x110000 + (int64_t)i; break; }
        if (!code && (modifiers & 14)) {
            if (symbol >= XK_A && symbol <= XK_Z) symbol += XK_a - XK_A;
            if (symbol >= 0x20 && symbol <= 0xff) code = (int64_t)symbol;
            if ((symbol & 0xff000000) == 0x01000000) code = symbol & 0xffffff;
        }
    }
    if (!code) return false;
    *ev = event(KEY, DISPLAY, code, modifiers);
    return true;
}

static void request_paste(struct window *w, Atom selection, Time time) {
    if (w->paste || w->selecting || w->size) return;
    w->selecting = true;
    w->selection_size = 0;
    w->discard_paste = false;
    w->paste_deadline = monotonic_ns() + INT64_C(2000000000);
    XConvertSelection(w->dpy, selection, w->utf8, w->property, w->id, time);
    XFlush(w->dpy);
}

static bool take_input(struct window *w, struct event *ev) {
    if (!w->size && !w->paste) return false;
    const unsigned char *bytes = w->paste ? w->input : w->text;
    size_t remaining = w->size - w->at;
    size_t count = remaining < PAYLOAD ? remaining : PAYLOAD;
    if (!w->paste && count < remaining) {
        // Committed Text records each carry complete UTF-8 scalars.
        while (count && (bytes[w->at + count] & 0xc0) == 0x80) --count;
    }
    int flags = 0;
    if (w->paste && (w->started || count < remaining)) {
        if (!w->started) flags = 1;
        else flags = count == remaining ? 2 : 4;
    }
    *ev = event(w->paste ? PASTE : TEXT, DISPLAY, (int64_t)count, flags);
    memcpy(ev->bytes, bytes + w->at, count);
    w->at += count;
    w->started = w->paste;
    if (w->at == w->size) {
        w->at = w->size = 0;
        w->paste = w->started = false;
    }
    return true;
}

static void read_paste(struct window *w) {
    Atom type;
    int format;
    unsigned long count, after;
    unsigned char *data = NULL;
    if (XGetWindowProperty(w->dpy, w->id, w->property, 0, CLIP_CAP / 4, False,
                           AnyPropertyType, &type, &format, &count, &after, &data) != Success) {
        w->failed = true;
    } else if (type == w->incr && !w->incremental && format == 32 && count == 1) {
        w->incremental = true;
        if (*(const unsigned long *)data > sizeof(w->input)) w->failed = true;
    } else if (type == w->utf8 && format == 8 && !after &&
               count <= sizeof(w->input) - w->selection_size) {
        if (count) memcpy(w->input + w->selection_size, data, count);
        w->selection_size += count;
        if (!w->incremental || !count) {
            w->selecting = w->incremental = false;
            if (!w->discard_paste) {
                w->paste = true;
                w->size = w->selection_size;
            }
        }
    } else {
        w->failed = true;
    }
    XDeleteProperty(w->dpy, w->id, w->property);
    if (data) XFree(data);
    XFlush(w->dpy);
}

static bool session_shortcut(KeySym symbol, unsigned modifiers, bool layouts, struct event *ev) {
    if (modifiers != 3) return false;
    if (symbol == XK_T || symbol == XK_t) {
        *ev = event(REQUEST_SPAWN, DISPLAY, 0, 0);
        return true;
    }
    if (layouts && (symbol == XK_S || symbol == XK_s)) {
        *ev = event(REQUEST_SPLIT, DISPLAY, 0, 0);
        return true;
    }
    if (layouts && (symbol == XK_F || symbol == XK_f)) {
        *ev = event(REQUEST_ACTIVATE, DISPLAY, 1, 0);
        return true;
    }
    if (symbol == XK_Tab || symbol == XK_ISO_Left_Tab) {
        *ev = event(REQUEST_ACTIVATE, DISPLAY, 0, 0);
        return true;
    }
    return false;
}

static enum clipboard_outcome window_set_clipboard(struct host *h, int64_t handle,
                                                   const unsigned char *text, size_t length, Time time) {
    struct window *w = h->window;
    if (!h->copy_enabled) return CLIP_UNSUPPORTED;
    if (!w || handle != DISPLAY) return CLIP_INVALID;
    if (length > COPY_CAP) return CLIP_CAPACITY;
    if (w->refuse_copy) {
        w->refuse_copy = false;
        return CLIP_REFUSED;
    }
    if (w->dpy) {
        // A stale key timestamp cannot replace a more recent value.
        if (time && w->copied.owned && (int32_t)(time - w->clipboard_time) < 0)
            return CLIP_REFUSED;
        XSetSelectionOwner(w->dpy, w->clipboard, w->id, time);
        if (XGetSelectionOwner(w->dpy, w->clipboard) != w->id) return CLIP_REFUSED;
        w->clipboard_time = time;
    }
    return set_clipboard(&w->copied, handle, true, text, length);
}

void window_copy_refuse(struct window *w) { w->refuse_copy = true; }

bool window_clipboard_matches(struct window *w, const unsigned char *text, size_t length) {
    return w->copied.owned && w->copied.length == length && !memcmp(w->copied.text, text, length);
}

void window_copy_cancel(struct host *h) {
    if (!h->window->copy.active) return;
    h->window->copy.active = false;
    if (h->trace) fputs("copy exit\n", h->trace);
    window_redraw(h);
}

bool window_copy_input(struct host *h, const struct event *ev, unsigned long time) {
    struct window *w = h->window;
    if (h->copy_enabled && !w->copy.active && ev->kind == KEY && copy_shortcut(ev->a, ev->b)) {
        const int64_t *frame = active_frame(h->frame, h->frame_words, h->composite, h->active);
        copy_begin(&w->copy, frame, h->frame_wraps);
        if (w->copy.active) {
            w->discard_paste = w->selecting;
            if (h->trace) fputs("copy enter\n", h->trace);
            window_redraw(h);
        }
        return true;
    }
    enum copy_action action = copy_event(&w->copy, ev);
    if (action == COPY_COMMIT && w->copy.selection) {
        unsigned char text[COPY_CAP];
        size_t length = copy_text(&w->copy, text);
        record_clipboard(h->trace, length, window_set_clipboard(h, ev->handle, text, length, time));
    }
    if (action == COPY_CANCEL || action == COPY_COMMIT) window_copy_cancel(h);
    if (action == COPY_REDRAW) window_redraw(h);
    return action != COPY_UNHANDLED;
}

static int ignore_selection_error(Display *display, XErrorEvent *error) {
    (void)display;
    (void)error;
    // Another client can destroy its request window at any point in a conversion.
    return 0;
}

static bool clipboard_target(struct window *w, Window requestor, Atom target, Atom property) {
    if (property == None) return false;
    if (target == w->utf8) {
        XChangeProperty(w->dpy, requestor, property, w->utf8, 8, PropModeReplace,
                        w->copied.text, (int)w->copied.length);
    } else if (target == w->targets) {
        const Atom values[] = {w->utf8, w->targets, w->timestamp, w->save_targets};
        XChangeProperty(w->dpy, requestor, property, XA_ATOM, 32, PropModeReplace,
                        (const unsigned char *)values, sizeof(values) / sizeof(*values));
    } else if (target == w->timestamp) {
        XChangeProperty(w->dpy, requestor, property, XA_INTEGER, 32, PropModeReplace,
                        (const unsigned char *)&w->clipboard_time, 1);
    } else if (target == w->save_targets) {
        XChangeProperty(w->dpy, requestor, property, XA_ATOM, 32, PropModeReplace, NULL, 0);
    } else {
        return false;
    }
    return true;
}

static void serve_clipboard(struct window *w, const XSelectionRequestEvent *request) {
    if (request->selection != w->clipboard) return;
    Atom target = request->target;
    Atom property = request->property == None ? target : request->property;
    XEvent reply = {.xselection = {
        .type = SelectionNotify, .display = w->dpy, .requestor = request->requestor,
        .selection = request->selection, .target = target, .time = request->time,
        .property = None,
    }};
    XSync(w->dpy, False);
    XErrorHandler previous = XSetErrorHandler(ignore_selection_error);
    if (w->copied.owned &&
        (!request->time || !w->clipboard_time || (int32_t)(request->time - w->clipboard_time) >= 0) &&
        clipboard_target(w, request->requestor, target, property)) reply.xselection.property = property;
    XSendEvent(w->dpy, request->requestor, False, 0, &reply);
    XSync(w->dpy, False);
    XSetErrorHandler(previous);
}

static void clipboard_lost(struct window *w, const XSelectionClearEvent *clear, FILE *trace) {
    if (clear->selection != w->clipboard || !w->copied.owned ||
        XGetSelectionOwner(w->dpy, w->clipboard) == w->id) return;
    if (trace) fprintf(trace, "clipboard CLIPBOARD %zu lost\n", w->copied.length);
    w->copied.owned = false;
    w->copied.length = 0;
}

static Bool handoff_event(Display *dpy, XEvent *ev, XPointer opaque) {
    struct window *w = (struct window *)opaque;
    (void)dpy;
    return (ev->type == SelectionRequest && ev->xselectionrequest.owner == w->id) ||
           (ev->type == SelectionClear && ev->xselectionclear.window == w->id) ||
           (ev->type == SelectionNotify && ev->xselection.requestor == w->id &&
            ev->xselection.selection == w->manager && ev->xselection.target == w->save_targets);
}

void window_clipboard_close(struct window *w, FILE *trace, int64_t wait) {
    if (!w->dpy || !w->copied.owned || XGetSelectionOwner(w->dpy, w->clipboard) != w->id) return;
    size_t length = w->copied.length;
    const char *outcome = "close no manager";
    if (XGetSelectionOwner(w->dpy, w->manager) != None) {
        int64_t deadline = monotonic_ns() + MIN(wait, INT64_C(250000000));
        outcome = "close handoff timed out";
        XChangeProperty(w->dpy, w->id, w->save_property, XA_ATOM, 32, PropModeReplace,
                        (const unsigned char *)&w->utf8, 1);
        XConvertSelection(w->dpy, w->manager, w->save_targets, w->save_property, w->id, CurrentTime);
        XFlush(w->dpy);
        for (int64_t left; (left = deadline - monotonic_ns()) > 0;) {
            XEvent ev;
            if (XCheckIfEvent(w->dpy, &ev, handoff_event, (XPointer)w)) {
                if (ev.type == SelectionRequest) serve_clipboard(w, &ev.xselectionrequest);
                else if (ev.type == SelectionClear) clipboard_lost(w, &ev.xselectionclear, trace);
                else {
                    outcome = ev.xselection.property == w->save_property ? "close handed off" :
                                                                          "close handoff refused";
                    break;
                }
            } else {
                struct pollfd fd = {.fd = window_fd(w), .events = POLLIN};
                int result = poll(&fd, 1, (int)((left + 999999) / 1000000));
                if ((result < 0 && errno != EINTR) || fd.revents & (POLLHUP | POLLERR | POLLNVAL)) break;
            }
        }
    }
    if (trace) fprintf(trace, "clipboard CLIPBOARD %zu %s\n", length, outcome);
}

static bool key_press(struct host *h, XKeyEvent *key, struct event *ev) {
    struct window *w = h->window;
    unsigned mods = (key->state & ShiftMask ? 1 : 0) | (key->state & ControlMask ? 2 : 0) |
                    (key->state & Mod1Mask ? 4 : 0) | (key->state & Mod4Mask ? 8 : 0);
    KeySym symbol = NoSymbol;
    Status status = XLookupBoth;
    int length;
    if (w->ic) {
        length = Xutf8LookupString(w->ic, key, (char *)w->text, sizeof(w->text), &symbol, &status);
        if (status == XBufferOverflow) { w->failed = true; return false; }
    } else {
        char latin[PAYLOAD];
        int count = XLookupString(key, latin, sizeof(latin), &symbol, NULL);
        length = 0;
        for (int i = 0; i < count; ++i)
            length += g_unichar_to_utf8((unsigned char)latin[i], (char *)w->text + length);
    }
    if (session_shortcut(symbol, mods, h->layouts, ev)) {
        if (!w->copy.active || ev->kind == REQUEST_ACTIVATE) return true;
        return false;
    }
    if (w->copy.active || (h->copy_enabled && copy_shortcut(symbol, mods))) {
        struct event input;
        if (window_key(symbol, mods, &input) || (symbol >= 0x20 && symbol <= 0x7e)) {
            if (symbol >= 0x20 && symbol <= 0x7e) input = event(KEY, DISPLAY, symbol, mods);
            window_copy_input(h, &input, key->time);
        }
        return false;
    }
    if ((mods == 3 && (symbol == XK_V || symbol == XK_v)) ||
        (mods == 1 && symbol == XK_Insert)) {
        request_paste(w, w->clipboard, key->time);
        return false;
    }
    // The PC keypad's numeric layer supplies committed digits and decimal.
    bool numeric_decimal = symbol == XK_KP_Decimal && length > 0 && mods == 0;
    if (status != XLookupChars && !numeric_decimal && window_key(symbol, mods, ev)) return true;
    if (length > 0 && (status == XLookupChars || status == XLookupBoth)) {
        w->size = (size_t)length;
        return take_input(w, ev);
    }
    return false;
}

bool window_next(struct host *h, struct event *ev) {
    struct window *w = h->window;
    if (w->blink_due && monotonic_ns() >= w->blink_due)
        window_redraw(h);
    if (take_input(w, ev)) return true;
    if (w->selecting && monotonic_ns() >= w->paste_deadline) w->failed = true;
    for (int i = 0; i < 32 && !w->failed && XPending(w->dpy); ++i) {
        XEvent xev;
        XNextEvent(w->dpy, &xev);
        if (XFilterEvent(&xev, None)) continue;
        switch (xev.type) {
        case KeyPress:
            if (key_press(h, &xev.xkey, ev)) return true;
            break;
        case ButtonPress:
            if (!w->copy.active && xev.xbutton.button == Button2) request_paste(w, XA_PRIMARY, xev.xbutton.time);
            break;
        case FocusIn: case FocusOut: {
            bool gained = xev.type == FocusIn;
            if (w->ic) {
                if (gained) XSetICFocus(w->ic);
                else XUnsetICFocus(w->ic);
            }
            if (h->focus_events && xev.xfocus.detail != NotifyInferior &&
                xev.xfocus.mode != NotifyGrab && xev.xfocus.mode != NotifyUngrab) {
                *ev = event(WINDOW_FOCUS, DISPLAY, gained, 0);
                return true;
            }
            break;
        }
        case MappingNotify: XRefreshKeyboardMapping(&xev.xmapping); break;
        case SelectionRequest: serve_clipboard(w, &xev.xselectionrequest); break;
        case SelectionClear: clipboard_lost(w, &xev.xselectionclear, h->trace); break;
        case SelectionNotify:
            if (!w->selecting || xev.xselection.target != w->utf8) break;
            if (xev.xselection.property == w->property) read_paste(w);
            else if (xev.xselection.property == None)
                w->selecting = false; // No owner or no UTF8_STRING target.
            if (take_input(w, ev)) return true;
            break;
        case PropertyNotify:
            if (w->incremental && xev.xproperty.atom == w->property &&
                xev.xproperty.state == PropertyNewValue) {
                read_paste(w);
                if (take_input(w, ev)) return true;
            }
            break;
        case MapNotify: w->mapped = true; break;
        case ConfigureNotify: {
            w->width = xev.xconfigure.width;
            w->height = xev.xconfigure.height;
            cairo_xlib_surface_set_size(w->surface, w->width, w->height);
            int cols = CLAMP(w->width / CELL_W, 1, MAX_COLS);
            int rows = CLAMP((w->height - w->chrome) / CELL_H, 1, MAX_ROWS);
            if (cols == h->cols && rows == h->rows) break;
            h->cols = cols;
            h->rows = rows;
            *ev = event(SIZED, DISPLAY, cols, rows);
            return true;
        }
        case Expose:
            if (w->mapped && !xev.xexpose.count) {
                window_redraw(h);
                *ev = event(REDRAW, DISPLAY, 0, 0);
                return true;
            }
            break;
        case ClientMessage:
            if (xev.xclient.message_type != w->wm_protocols || xev.xclient.format != 32 ||
                (Atom)xev.xclient.data.l[0] != w->wm_delete) break;
            *ev = event(REQUEST_CLOSE, DISPLAY, 0, 0);
            return true;
        }
    }
    if (w->failed) {
        fprintf(stderr, "Nitty window input exceeded its transfer bounds or failed\n");
        _Exit(2);
    }
    return false;
}
