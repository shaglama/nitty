// Throwaway Cycle 2.0 spike. By Sol (OpenAI), task by Muse Wonder (Meta).
// Linux x86-64, raw Bridge v3 wire from pin/lib/nbridge.npk, interface hash 0.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pty.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { CONFIG = 1, NEXT, RESIZE, WRITE_PTY, PRESENT, STATS, HOLD, BARRIER };
enum { PROBE, IDLE, HUMAN, BURST, BULK, DEADLINE };
enum { RESIZED = 1, OUTPUT_END = 2, CHILD_EXIT = 4, DONE = 8 };
enum { CTRL = 3, CHUNK = 16384, MAX_KEYS = 16, KEY_COUNT = 1000,
       COLS = 80, ROWS = 25, FRAME_NS = 16666667, MAP_SIZE = 131072 };
#define MS INT64_C(1000000)
#define BULK_BYTES (INT64_C(10) * 1024 * 1024 + 11)

struct Request {
    uint32_t seq, kernel;
    uint64_t arg_off, arg_len, resp_off;
};

struct Events {
    int64_t count, keys, flags;
    unsigned char output[CHUNK], input[MAX_KEYS];
};

struct Cell {
    uint64_t attributes, shape, scalar[4]; // shape = span * 256 + cluster count
};

struct Frame {
    int64_t cols, rows, row, col, parsed;
    struct Cell cells[ROWS * COLS];
};

_Static_assert(sizeof(struct Request) == 32 && sizeof(struct Frame) == 96040 &&
               sizeof(struct Events) == 16424, "Bridge layout");

static int mode, pty = -1, child_status;
static pid_t child;
static int resize_pending, ended, exited, report_ready;
static int64_t start, output_end, offered, echoed, written, presented_bytes;
static int64_t scheduled[KEY_COUNT], latency[KEY_COUNT];
static int64_t last_present, min_gap, frames, polls, batch, frame_batch;
static int64_t max_readable, max_payload, max_key_backlog, max_write, max_ring;
static uint64_t checksum;

static void require(int ok, const char *what) {
    if (ok) return;
    fprintf(stderr, "driver finding: %s (errno=%d)\n", what, errno);
    exit(1);
}

static int64_t now(void) {
    struct timespec ts;
    require(!clock_gettime(CLOCK_MONOTONIC, &ts), "monotonic clock");
    return ts.tv_sec * INT64_C(1000000000) + ts.tv_nsec;
}

static int64_t max(int64_t a, int64_t b) { return a > b ? a : b; }

static void send_all(int fd, const void *bytes, size_t length) {
    const unsigned char *p = bytes;
    while (length) {
        ssize_t n = write(fd, p, length);
        if (n < 0 && errno == EINTR) continue;
        require(n > 0, "write message");
        p += n;
        length -= (size_t)n;
    }
}

static int read_all(int fd, void *bytes, size_t length) {
    unsigned char *p = bytes;
    size_t used = 0;
    while (used < length) {
        ssize_t n = read(fd, p + used, length - used);
        if (n < 0 && errno == EINTR) continue;
        if (!n && !used) return 0;
        require(n > 0, "read message");
        used += (size_t)n;
    }
    return 1;
}

static unsigned char *handshake(void) {
    unsigned char packet[28];
    union { struct cmsghdr align; unsigned char buf[CMSG_SPACE(sizeof(int))]; } ancillary;
    struct iovec iov = {packet, sizeof(packet)};
    struct msghdr msg = {.msg_iov = &iov, .msg_iovlen = 1, .msg_control = ancillary.buf,
                         .msg_controllen = sizeof(ancillary.buf)};
    ssize_t n = recvmsg(CTRL, &msg, MSG_CMSG_CLOEXEC);
    require(n > 0 && !(msg.msg_flags & MSG_CTRUNC), "INIT_REQ");
    if ((size_t)n < sizeof(packet))
        require(read_all(CTRL, packet + n, sizeof(packet) - (size_t)n), "short INIT_REQ");
    uint32_t header[7];
    memcpy(header, packet, sizeof(header));
    require(header[0] == 1 && header[1] == 20 && header[2] == 3 &&
            header[3] == MAP_SIZE && !header[4] && !header[5] && !header[6], "INIT version and size");
    struct cmsghdr *cmsg = CMSG_FIRSTHDR(&msg);
    require(cmsg && cmsg->cmsg_level == SOL_SOCKET && cmsg->cmsg_type == SCM_RIGHTS &&
            cmsg->cmsg_len == CMSG_LEN(sizeof(int)), "INIT descriptor");
    int fd;
    memcpy(&fd, CMSG_DATA(cmsg), sizeof(fd));
    int seals = fcntl(fd, F_GET_SEALS);
    int required = F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL;
    require(seals >= 0 && (seals & required) == required, "INIT memfd seals");
    unsigned char *map = mmap(NULL, MAP_SIZE, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    require(map != MAP_FAILED, "INIT mmap");
    close(fd);
    uint64_t words[4];
    memcpy(words, map, sizeof(words));
    require(words[0] == UINT64_C(0x4e504b4452563033) && words[1] == UINT64_C(0x0000000100000003) &&
            words[2] == 288 && words[3] == MAP_SIZE - 288, "ring layout");
    uint32_t ack[] = {0x8001, 4, 3};
    send_all(CTRL, ack, sizeof(ack));
    return map;
}

static void start_pty(void) {
    int ready[2];
    require(!pipe2(ready, O_CLOEXEC), "PTY start pipe");
    struct winsize size = {.ws_row = ROWS - 1, .ws_col = COLS};
    child = forkpty(&pty, NULL, NULL, &size);
    require(child >= 0, "forkpty");
    if (!child) {
        close(CTRL);
        close(ready[1]);
        char token;
        if (!read_all(ready[0], &token, 1)) _exit(2);
        close(ready[0]);
        if (setenv("TERM", "xterm", 1)) _exit(3);
        if (mode == PROBE) {
            struct winsize actual;
            char reply[6];
            if (strcmp(getenv("TERM"), "xterm") || ioctl(0, TIOCGWINSZ, &actual) ||
                actual.ws_col != COLS || actual.ws_row != ROWS) _exit(4);
            send_all(1, "ok\033[6n", 6);
            if (!read_all(0, reply, sizeof(reply)) || memcmp(reply, "\033[1;3R", sizeof(reply))) _exit(5);
            _exit(0);
        }
        if (mode == BULK) execl("/bin/cat", "cat", "payload", (char *)NULL);
        else execl("/bin/cat", "cat", (char *)NULL);
        _exit(127);
    }
    close(ready[0]);
    struct termios term;
    require(!tcgetattr(pty, &term), "PTY termios");
    cfmakeraw(&term);
    require(!tcsetattr(pty, TCSANOW, &term), "PTY raw mode");
    size.ws_row = ROWS;
    require(!ioctl(pty, TIOCSWINSZ, &size), "PTY resize");
    require(!fcntl(pty, F_SETFL, O_NONBLOCK), "PTY nonblocking master");
    start = now();
    for (int i = 0; i < KEY_COUNT; ++i) {
        // Steady 20 keys/s with bounded timing variation, or eight keys at
        // 1 ms spacing in each 25 ms burst. First key is at least 20 ms in.
        scheduled[i] = start + 20 * MS + (mode == HUMAN ?
                       (i * 50 + (i % 7) * 3) * MS : (i / 8 * 25 + i % 8) * MS);
    }
    send_all(ready[1], "s", 1);
    close(ready[1]);
}

static unsigned char key_at(int64_t index) {
    return (unsigned char)('a' + index % 26);
}

static int is_key_run(void) {
    return mode == HUMAN || mode == BURST;
}

static int64_t next_key(void) {
    if (is_key_run() && offered < KEY_COUNT) return scheduled[offered];
    return INT64_MAX;
}

static void next_events(int64_t wait, struct Events *event) {
    require(wait >= 0 && wait <= 25 * MS, "poll wait bound");
    *event = (struct Events){0};
    ++batch;
    ++polls;
    if (resize_pending) {
        resize_pending = 0;
        event->flags = RESIZED;
        return;
    }
    require(start != 0, "resize before polling PTY");
    if (report_ready) {
        event->flags = DONE;
        return;
    }
    int64_t stop = now() + wait;
    if (mode == IDLE && start + 60000 * MS < stop) stop = start + 60000 * MS;
    if (next_key() < stop) stop = next_key();
    int64_t remain = max(stop - now(), 0);
    struct timespec timeout = {remain / (1000 * MS), remain % (1000 * MS)};
    struct pollfd read_pty = {ended ? -1 : pty, POLLIN, 0};
    int ready = ppoll(&read_pty, 1, &timeout, NULL);
    require(ready >= 0 || errno == EINTR, "PTY poll");
    if (ready > 0) {
        int readable;
        require(!ioctl(pty, FIONREAD, &readable), "PTY readable backlog");
        max_readable = max(max_readable, readable);
        ssize_t count = read(pty, event->output, sizeof(event->output));
        if (count == 0 || (count < 0 && errno == EIO)) {
            ended = 1;
            output_end = now();
            event->flags |= OUTPUT_END;
        } else if (count < 0) {
            require(errno == EAGAIN || errno == EINTR, "PTY read");
        } else {
            event->count = count;
            max_payload = max(max_payload, count);
            max_readable = max(max_readable, count); // bytes that were readable at read()
            if (is_key_run()) {
                require(echoed + count <= written, "unsolicited echo bytes");
                for (ssize_t i = 0; i < count; ++i)
                    require(event->output[i] == key_at(echoed + i), "echo order/content");
            }
            echoed += count;
        }
    }
    if (!exited) {
        pid_t result = waitpid(child, &child_status, WNOHANG);
        require(result >= 0, "PTY waitpid");
        if (result == child) {
            exited = 1;
            require(WIFEXITED(child_status) && WEXITSTATUS(child_status) == 0, "PTY child status");
            require(mode == PROBE || mode == BULK, "unexpected PTY child exit");
            event->flags |= CHILD_EXIT;
        }
    }
    int64_t stamp = now();
    while (next_key() <= stamp && event->keys < MAX_KEYS) {
        event->input[event->keys++] = key_at(offered++);
    }
    if (event->keys) max_key_backlog = max(max_key_backlog, offered - presented_bytes);
    if (mode == IDLE && stamp - start >= 60000 * MS) event->flags |= DONE;
    if (is_key_run() && presented_bytes == KEY_COUNT) event->flags |= DONE;
    if ((mode == BULK || mode == PROBE) && ended && exited && presented_bytes == echoed)
        event->flags |= DONE;
    report_ready = !!(event->flags & DONE);
}

static void write_pty(const unsigned char *bytes, int64_t n) {
    require(n > 0 && n <= 64, "PTY write size");
    max_write = max(max_write, n);
    if (is_key_run()) {
        require(written + n <= offered, "input bytes offered");
        for (int64_t i = 0; i < n; ++i)
            require(bytes[i] == key_at(written + i), "input dispatch order/content");
    } else {
        require(mode == PROBE && !written && n == 6 && !memcmp(bytes, "\033[1;3R", 6), "CPR or silence");
    }
    // This workload has no retained write queue. Short writes would be a
    // finding here. Cycle 2.1 owns the partial-write contract tests.
    require(write(pty, bytes, (size_t)n) == n, "PTY accepted full write");
    written += n;
}

static void check_ascii(const struct Frame *frame, const char *text, int64_t len) {
    // Key trials never fill the viewport. At a right edge the logical
    // cursor stays on the last cell while the core has a pending wrap.
    int64_t last = len ? len - 1 : 0;
    require(frame->row == last / COLS &&
            frame->col == (len % COLS ? len % COLS : last % COLS), "frame cursor");
    for (int64_t i = 0; i < ROWS * COLS; ++i) {
        struct Cell cell = frame->cells[i];
        uint64_t expected = 0;
        if (i < len) expected = text ? (unsigned char)text[i] : key_at(i);
        require(cell.shape == (expected ? 257u : 256u) && cell.attributes == 0 &&
                cell.scalar[0] == expected && !cell.scalar[1] && !cell.scalar[2] &&
                !cell.scalar[3], "frame cells");
    }
}

static int64_t present(const struct Frame *frame) {
    require(frame->cols == COLS && frame->rows == ROWS && frame->parsed == echoed &&
            frame->row >= 0 && frame->row < ROWS && frame->col >= 0 && frame->col < COLS, "frame shape");
    if (is_key_run()) check_ascii(frame, NULL, echoed);
    if (mode == PROBE) check_ascii(frame, "ok", echoed ? 2 : 0);
    if (mode == IDLE) check_ascii(frame, "", 0);
    if (mode == BULK && echoed == BULK_BYTES) check_ascii(frame, "done", 4);
    checksum = UINT64_C(14695981039346656037);
    const unsigned char *bytes = (const unsigned char *)frame->cells;
    for (size_t i = 0; i < sizeof(frame->cells); ++i)
        checksum = (checksum ^ bytes[i]) * UINT64_C(1099511628211);

    int64_t accepted = now();
    require(batch > frame_batch, "one frame per batch");
    if (frames) {
        int64_t gap = accepted - last_present;
        require(gap >= FRAME_NS, "60 fps cap");
        if (!min_gap || gap < min_gap) min_gap = gap;
    }
    if (is_key_run()) {
        for (int64_t i = presented_bytes; i < echoed; ++i) latency[i] = accepted - scheduled[i];
    }
    frame_batch = batch;
    last_present = accepted;
    presented_bytes = echoed;
    ++frames;
    return accepted;
}

static int compare_latency(const void *a, const void *b) {
    int64_t x = *(const int64_t *)a, y = *(const int64_t *)b;
    return (x > y) - (x < y);
}

static void stats(void) {
    require(report_ready && frames && presented_bytes == echoed, "completed run");
    if (mode == PROBE) require(echoed == 6 && written == 6 && exited && ended, "probe totals");
    if (mode == IDLE) require(!echoed && !written && frames == 1, "idle traffic");
    if (mode == BULK) require(echoed == BULK_BYTES && !written && ended && exited, "bulk totals");
    if (is_key_run()) {
        require(offered == KEY_COUNT && echoed == KEY_COUNT && written == KEY_COUNT, "key totals");
        qsort(latency, KEY_COUNT, sizeof(latency[0]), compare_latency);
        fprintf(stderr, "keys=%d median_ms=%.3f p95_ms=%.3f\n", KEY_COUNT,
                (latency[499] + latency[500]) / 2e6, latency[949] / 1e6);
    }
    fprintf(stderr, "pty_bytes=%ld pty_write=%ld elapsed_s=%.6f eof_s=%.6f "
            "frames=%ld min_gap_ms=%.3f polls=%ld checksum=%016lx "
            "max_readable=%ld max_payload=%ld max_keys_pending=%ld max_write=%ld max_ring=%ld\n",
            echoed, written, (now() - start) / 1e9, output_end ? (output_end - start) / 1e9 : 0,
            frames, min_gap / 1e6, polls, checksum,
            max_readable, max_payload, max_key_backlog, max_write, max_ring);
}

int main(void) {
    // The pin sets SOCK_NONBLOCK at socketpair creation, on both endpoints.
    // This synchronous driver owns the other file description from the client.
    int flags = fcntl(CTRL, F_GETFL);
    require(flags >= 0 && !fcntl(CTRL, F_SETFL, flags & ~O_NONBLOCK), "blocking driver socket");
    unsigned char *map = handshake();
    _Atomic uint64_t *head = (_Atomic uint64_t *)(map + 64);
    _Atomic uint64_t *tail = (_Atomic uint64_t *)(map + 128);
    uint32_t header[2];
    while (read_all(CTRL, header, sizeof(header))) {
        if (header[0] == 255 && !header[1]) break;
        uint32_t notification[2];
        require(header[0] == 2 && header[1] == 8 &&
                read_all(CTRL, notification, sizeof(notification)), "EXEC_NOTIFY");
        uint64_t read_index = atomic_load(tail);
        uint64_t pending = atomic_load(head) - read_index;
        require(pending == 1, "one outstanding request");
        max_ring = max(max_ring, (int64_t)pending);

        struct Request req;
        memcpy(&req, map + 256, sizeof(req)); // one-slot ring
        require(req.seq == (uint32_t)read_index && req.seq == notification[0] &&
                req.kernel == notification[1] && req.arg_off == 288 &&
                req.arg_len <= sizeof(struct Frame) &&
                req.resp_off == ((req.arg_off + req.arg_len + 7) & ~UINT64_C(7)) &&
                req.resp_off + sizeof(struct Events) <= MAP_SIZE, "descriptor");
        unsigned char *arg = map + req.arg_off, *response = map + req.resp_off;
        int64_t value = 0;
        if (req.arg_len >= sizeof(value)) memcpy(&value, arg, sizeof(value));
        switch (req.kernel) {
        case CONFIG:
            require(req.arg_len == 8 && value >= PROBE && value <= DEADLINE, "mode");
            mode = (int)value;
            resize_pending = (mode != DEADLINE);
            break;
        case NEXT: {
            require(req.arg_len == 8, "next_events argument");
            struct Events event;
            next_events(value, &event);
            memcpy(response, &event, sizeof(event));
            break;
        }
        case RESIZE:
            require(req.arg_len == 8 && value == ROWS && pty < 0, "resize argument");
            start_pty();
            break;
        case WRITE_PTY:
            require(req.arg_len >= 9 && value == (int64_t)req.arg_len - 8, "write argument");
            write_pty(arg + 8, value);
            break;
        case PRESENT: {
            require(req.arg_len == sizeof(struct Frame), "frame argument");
            struct Frame frame;
            memcpy(&frame, arg, sizeof(frame));
            int64_t accepted = present(&frame);
            memcpy(response, &accepted, sizeof(accepted));
            break;
        }
        case STATS:
            stats();
            break;
        case HOLD: {
            require(mode == DEADLINE, "deadline mode");
            fprintf(stderr, "driver entered held dispatch\n");
            struct timespec hold = {1, 0};
            while (nanosleep(&hold, &hold) < 0 && errno == EINTR) {}
            break;
        }
        case BARRIER:
            break;
        default:
            require(0, "unknown dispatch");
        }
        atomic_store(tail, read_index + 1);
        uint32_t complete[] = {0x8002, 8, req.seq, 0};
        send_all(CTRL, complete, sizeof(complete));
    }
    if (pty >= 0) {
        close(pty);
        if (!exited) {
            require(!kill(child, SIGKILL) || errno == ESRCH, "PTY child kill");
            int status;
            require(waitpid(child, &status, 0) == child, "PTY child reap");
        }
    }
    munmap(map, MAP_SIZE);
    return 0;
}
