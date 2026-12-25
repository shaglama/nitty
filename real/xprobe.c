// By Sol (OpenAI), task by Muse Wonder (Meta).
#define _POSIX_C_SOURCE 200809L
#include <X11/Xatom.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/XTest.h>
#include <X11/keysym.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

static void pause_briefly(void) {
    nanosleep(&(struct timespec){.tv_nsec = 10000000}, NULL);
}

static Window target(Display *dpy, const char *title) {
    Atom name = XInternAtom(dpy, "_NET_WM_NAME", False);
    Window root = DefaultRootWindow(dpy);
    for (int step = 0; step < 100; ++step) {
        Window tree_root, parent, *children = NULL;
        unsigned num = 0;
        if (!XQueryTree(dpy, root, &tree_root, &parent, &children, &num)) return None;
        Window result = None;
        for (unsigned i = 0; i < num && !result; ++i) {
            Atom type;
            int format;
            unsigned long count, after;
            unsigned char *bytes = NULL;
            XWindowAttributes attrs;
            if (XGetWindowProperty(dpy, children[i], name, 0, 64, False, AnyPropertyType,
                                   &type, &format, &count, &after, &bytes) == Success &&
                format == 8 && !after && count == strlen(title) && bytes &&
                !memcmp(title, bytes, count) && XGetWindowAttributes(dpy, children[i], &attrs) &&
                attrs.map_state == IsViewable) result = children[i];
            if (bytes) XFree(bytes);
        }
        if (children) XFree(children);
        if (result) return result;
        pause_briefly();
    }
    return None;
}

static bool key(Display *dpy, KeySym sym, bool down) {
    KeyCode code = XKeysymToKeycode(dpy, sym);
    return code && XTestFakeKeyEvent(dpy, code, down, CurrentTime);
}

static bool send_key(Display *dpy, Window id, KeySym sym, KeySym modifier, KeySym other) {
    XSetInputFocus(dpy, id, RevertToParent, CurrentTime);
    bool ok = (!modifier || key(dpy, modifier, true)) &&
              (!other || key(dpy, other, true)) &&
              key(dpy, sym, true) && key(dpy, sym, false) &&
              (!other || key(dpy, other, false)) &&
              (!modifier || key(dpy, modifier, false));
    XSync(dpy, False);
    return ok;
}

static bool paste(Display *dpy, Window id, const char *data) {
    Window owner = XCreateSimpleWindow(dpy, DefaultRootWindow(dpy), 0, 0, 1, 1, 0, 0, 0);
    Atom selection = XInternAtom(dpy, "CLIPBOARD", False);
    Atom utf8 = XInternAtom(dpy, "UTF8_STRING", False);
    XSetSelectionOwner(dpy, selection, owner, CurrentTime);
    XSync(dpy, False);
    if (!send_key(dpy, id, XK_Insert, XK_Shift_L, NoSymbol)) return false;
    for (int step = 0; step < 100; ++step) {
        XEvent ev;
        if (!XCheckTypedWindowEvent(dpy, owner, SelectionRequest, &ev)) { pause_briefly(); continue; }
        XSelectionRequestEvent req = ev.xselectionrequest;
        if (req.target != utf8 || req.property == None) return false;
        XChangeProperty(dpy, req.requestor, req.property, utf8, 8, PropModeReplace,
                        (const unsigned char *)data, (int)strlen(data));
        XEvent reply = {.xselection = {
            .type = SelectionNotify, .display = dpy, .requestor = req.requestor, .selection = selection,
            .target = req.target, .property = req.property, .time = req.time,
        }};
        XSendEvent(dpy, req.requestor, False, 0, &reply);
        XSync(dpy, False);
        return true;
    }
    return false;
}

static bool image_has_colors(Display *dpy, Window id) {
    XWindowAttributes attrs;
    if (!XGetWindowAttributes(dpy, id, &attrs)) return false;
    XImage *img = XGetImage(dpy, id, 0, 0, (unsigned)attrs.width, (unsigned)attrs.height, AllPlanes, ZPixmap);
    if (!img) return false;
    // The fixture paints 12x22 cell backgrounds, one indexed blue, one direct RGB.
    unsigned long indexed = XGetPixel(img, 1, 1);
    unsigned long direct = XGetPixel(img, 13, 1);
    printf("window %dx%d indexed %06lx direct %06lx\n", attrs.width, attrs.height, indexed, direct);
    XDestroyImage(img);
    return indexed == 0x000080 && direct == 0x123456;
}

static bool sample(Display *dpy, Window id, const char *xs, const char *ys, const char *rgb) {
    int x, y;
    unsigned long expected;
    XWindowAttributes attrs;
    if (sscanf(xs, "%d", &x) != 1 || sscanf(ys, "%d", &y) != 1 ||
        sscanf(rgb, "%lx", &expected) != 1 || !XGetWindowAttributes(dpy, id, &attrs) ||
        x < 0 || y < 0 || x >= attrs.width || y >= attrs.height) return false;
    XImage *image = XGetImage(dpy, id, x, y, 1, 1, AllPlanes, ZPixmap);
    if (!image) return false;
    unsigned long actual = XGetPixel(image, 0, 0);
    XDestroyImage(image);
    printf("pixel %d %d %06lx\n", x, y, actual);
    return actual == expected;
}

static bool selection_reply(Display *dpy, const XSelectionRequestEvent *req, Atom utf8,
                            const unsigned char *text, int length) {
    Atom property = req->target == utf8 ? req->property : None;
    if (property)
        XChangeProperty(dpy, req->requestor, property, utf8, 8, PropModeReplace, text, length);
    XEvent reply = {.xselection = {
        .type = SelectionNotify, .display = dpy, .requestor = req->requestor,
        .selection = req->selection, .target = req->target, .time = req->time, .property = property,
    }};
    bool ok = XSendEvent(dpy, req->requestor, False, 0, &reply);
    XFlush(dpy);
    return ok;
}

static unsigned char *selection_read(Display *dpy, Window id, Atom selection, Atom utf8,
                                     unsigned long *length) {
    Atom property = XInternAtom(dpy, "NITTY_PROBE_READ", False);
    XConvertSelection(dpy, selection, utf8, property, id, CurrentTime);
    XFlush(dpy);
    for (int step = 0; step < 100; ++step) {
        XEvent ev;
        if (!XCheckTypedWindowEvent(dpy, id, SelectionNotify, &ev)) { pause_briefly(); continue; }
        if (ev.xselection.selection != selection || ev.xselection.target != utf8 ||
            ev.xselection.property != property) return NULL;
        Atom type;
        int format;
        unsigned long after;
        unsigned char *text = NULL;
        if (XGetWindowProperty(dpy, id, property, 0, 1024, True, utf8,
                               &type, &format, length, &after, &text) == Success &&
            type == utf8 && format == 8 && !after) return text;
        if (text) XFree(text);
        break;
    }
    return NULL;
}

static bool selection_probe(Display *dpy, const char *op, const char *name, const char *expected) {
    Atom selection = XInternAtom(dpy, name, False);
    Atom clipboard = XInternAtom(dpy, "CLIPBOARD", False);
    Atom utf8 = XInternAtom(dpy, "UTF8_STRING", False);
    Window id = XCreateSimpleWindow(dpy, DefaultRootWindow(dpy), 0, 0, 1, 1, 0, 0, 0);
    if (!strcmp(op, "no-owner")) return XGetSelectionOwner(dpy, selection) == None;
    if (!strcmp(op, "selection-is")) {
        unsigned long length;
        unsigned char *text = selection_read(dpy, id, selection, utf8, &length);
        bool ok = text && length == strlen(expected) && !memcmp(text, expected, length);
        if (text) XFree(text);
        return ok;
    }
    bool manager = !strcmp(op, "manage-selection");
    Atom save = XInternAtom(dpy, "SAVE_TARGETS", False);
    XSetSelectionOwner(dpy, selection, id, CurrentTime);
    if (XGetSelectionOwner(dpy, selection) != id) return false;
    puts("ready");
    fflush(stdout);
    unsigned char *saved = NULL;
    unsigned long saved_length = 0;
    for (;;) {
        XEvent ev;
        XNextEvent(dpy, &ev);
        if (ev.type != SelectionRequest) continue;
        XSelectionRequestEvent request = ev.xselectionrequest;
        if (manager && request.selection == selection && request.target == save) {
            if (saved) XFree(saved);
            saved = selection_read(dpy, id, clipboard, utf8, &saved_length);
            if (!saved) return false;
            XSetSelectionOwner(dpy, clipboard, id, CurrentTime);
            // SAVE_TARGETS uses an empty property as the completion marker.
            if (!selection_reply(dpy, &request, save, NULL, 0)) return false;
        } else if (!manager || (request.selection == clipboard && saved)) {
            const unsigned char *text = manager ? saved : (const unsigned char *)expected;
            int length = manager ? (int)saved_length : (int)strlen(expected);
            if (!selection_reply(dpy, &request, utf8, text, length)) return false;
        }
    }
}

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    Display *dpy = XOpenDisplay(NULL);
    if (!dpy) return 2;
    if ((!strcmp(argv[1], "no-owner") || !strcmp(argv[1], "manage-selection")) && argc == 3) {
        bool ok = selection_probe(dpy, argv[1], argv[2], NULL);
        XCloseDisplay(dpy);
        return ok ? 0 : 1;
    }
    if ((!strcmp(argv[1], "selection-is") || !strcmp(argv[1], "own-selection")) && argc == 4) {
        bool ok = selection_probe(dpy, argv[1], argv[2], argv[3]);
        XCloseDisplay(dpy);
        return ok ? 0 : 1;
    }
    Window id = target(dpy, argv[2]);
    bool ok = false;
    if (id && !strcmp(argv[1], "find") && argc == 3) ok = true;
    if (id && argc == 3 && (!strcmp(argv[1], "focus") || !strcmp(argv[1], "blur"))) {
        XSetInputFocus(dpy, !strcmp(argv[1], "focus") ? id : None,
                       RevertToParent, CurrentTime);
        XSync(dpy, False);
        ok = true;
    }
    if (id && !strcmp(argv[1], "paste") && argc == 4) ok = paste(dpy, id, argv[3]);
    if (id && !strcmp(argv[1], "key") && argc == 4) ok = send_key(dpy, id, XStringToKeysym(argv[3]), NoSymbol, NoSymbol);
    if (id && !strcmp(argv[1], "shift") && argc == 4) ok = send_key(dpy, id, XStringToKeysym(argv[3]), XK_Shift_L, NoSymbol);
    if (id && !strcmp(argv[1], "control") && argc == 4) ok = send_key(dpy, id, XStringToKeysym(argv[3]), XK_Control_L, NoSymbol);
    if (id && !strcmp(argv[1], "shortcut") && argc == 4)
        ok = send_key(dpy, id, XStringToKeysym(argv[3]), XK_Control_L, XK_Shift_L);
    if (id && !strcmp(argv[1], "close") && argc == 3) {
        XEvent ev = {.xclient = {
            .type = ClientMessage, .display = dpy, .window = id,
            .message_type = XInternAtom(dpy, "WM_PROTOCOLS", False), .format = 32,
            .data.l = {(long)XInternAtom(dpy, "WM_DELETE_WINDOW", False), CurrentTime},
        }};
        ok = XSendEvent(dpy, id, False, 0, &ev);
        XSync(dpy, False);
    }
    if (id && !strcmp(argv[1], "resize") && argc == 3) {
        XResizeWindow(dpy, id, 12 * 12, 4 * 22);
        XSync(dpy, False);
        ok = true;
    }
    if (id && !strcmp(argv[1], "pixels") && argc == 3) ok = image_has_colors(dpy, id);
    if (id && !strcmp(argv[1], "size") && argc == 5) {
        XWindowAttributes attrs;
        int width, height;
        ok = sscanf(argv[3], "%d", &width) == 1 && sscanf(argv[4], "%d", &height) == 1 &&
             XGetWindowAttributes(dpy, id, &attrs) && attrs.width == width && attrs.height == height;
    }
    if (id && !strcmp(argv[1], "sample") && argc == 6)
        ok = sample(dpy, id, argv[3], argv[4], argv[5]);
    XCloseDisplay(dpy);
    return ok ? 0 : 1;
}
