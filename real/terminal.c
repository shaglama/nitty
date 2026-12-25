// By Sol (OpenAI), task by Muse Wonder (Meta).
#define _GNU_SOURCE
#include "host.h"

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>

static bool set_size(int fd, int cols, int rows) {
    struct winsize size = {.ws_col = (unsigned short)cols, .ws_row = (unsigned short)rows};
    return ioctl(fd, TIOCSWINSZ, &size) == 0;
}

static void child_exec(int slave, int errfd, pid_t parent, char **argv, const char *cwd, const char *profile_cwd) {
    // Also close a shell whose supervisor is killed by a Bridge deadline.
    if (prctl(PR_SET_PDEATHSIG, SIGHUP) < 0 || getppid() != parent ||
        setsid() < 0 || ioctl(slave, TIOCSCTTY, 0) < 0 ||
        tcsetpgrp(slave, getpid()) < 0) goto failed;
    for (int fd = 0; fd <= 2; ++fd) {
        if (dup2(slave, fd) < 0) goto failed;
    }
    if ((cwd && (!profile_cwd || profile_cwd[0] != '/') && chdir(cwd) < 0) ||
        (profile_cwd && chdir(profile_cwd) < 0) || setenv("TERM", "xterm", 1) < 0 ||
        unsetenv("COLORTERM") < 0 || unsetenv("NITTY_CONFIG_PATH") < 0 ||
        unsetenv("NITTY_CONFIG_PROFILE") < 0) goto failed;
    execvp(argv[0], argv);
failed:;
    int failure = errno ? errno : EIO;
    if (write(errfd, &failure, sizeof(failure)) < 0) {}
    _exit(127);
}

int terminal_spawn(struct terminal *t, char **argv, const char *cwd, const char *profile_cwd,
                   int cols, int rows, int *peer) {
    int master = posix_openpt(O_RDWR | O_NOCTTY | O_NONBLOCK | O_CLOEXEC);
    if (master < 0) return errno;
    int slave = -1, failure = 0;
    int pipefd[2] = {-1, -1};
    pid_t child = -1;
    if (grantpt(master) < 0 || unlockpt(master) < 0) goto fail;
    // Open the exact slave for this master without resolving its pathname.
    slave = ioctl(master, TIOCGPTPEER, O_RDWR | O_NOCTTY | O_CLOEXEC);
    if (slave < 0 || !set_size(slave, cols, rows)) goto fail;
    if (peer) {
        struct termios raw;
        if (tcgetattr(slave, &raw) < 0) goto fail;
        cfmakeraw(&raw);
        if (tcsetattr(slave, TCSANOW, &raw) < 0) goto fail;
    }
    if (pipe2(pipefd, O_CLOEXEC) < 0) goto fail;
    pid_t parent = getpid();
    child = fork();
    if (child < 0) goto fail;
    if (child == 0) {
        close(master);
        close(pipefd[0]);
        child_exec(slave, pipefd[1], parent, argv, cwd, profile_cwd);
    }
    close(pipefd[1]);
    pipefd[1] = -1;
    // EOF confirms exec closed the status pipe. An errno confirms setup failure.
    ssize_t count;
    do { count = read(pipefd[0], &failure, sizeof(failure)); } while (count < 0 && errno == EINTR);
    if (count != 0) {
        if (count == sizeof(failure)) errno = failure;
        else if (count > 0) errno = EIO;
        goto fail;
    }
    int pidfd = (int)syscall(SYS_pidfd_open, child, 0);
    if (pidfd < 0) goto fail;
    close(pipefd[0]);
    if (peer) *peer = slave;
    else close(slave);
    *t = (struct terminal){.master = master, .pidfd = pidfd, .child = child};
    return 0;
fail:
    failure = errno;
    if (child > 0) {
        kill(child, SIGKILL);
        while (waitpid(child, NULL, 0) < 0 && errno == EINTR) {}
    }
    if (pipefd[0] >= 0) close(pipefd[0]);
    if (pipefd[1] >= 0) close(pipefd[1]);
    if (slave >= 0) close(slave);
    close(master);
    return failure;
}

bool terminal_exit(struct terminal *t, struct event *ev, bool wait) {
    if (t->child <= 0 || t->exited) return false;
    int status;
    pid_t done;
    do { done = waitpid(t->child, &status, wait ? 0 : WNOHANG); } while (done < 0 && errno == EINTR);
    if (done != t->child) return false;
    t->exited = true;
    t->writable = false;
    *ev = WIFEXITED(status) ? event(EXITED, PTY, WEXITSTATUS(status), 0)
                           : event(EXITED, PTY, 128 + WTERMSIG(status), WTERMSIG(status));
    return true;
}

struct event terminal_read(struct terminal *t, unsigned char *scratch, size_t cap) {
    if (t->ended) return (struct event){0};
    ssize_t count;
    do { count = read(t->master, scratch, cap); } while (count < 0 && errno == EINTR);
    if (count > 0) {
        struct event ev = event(OUTPUT, PTY, count, 0);
        for (ssize_t i = 0; i < count; ++i) ev.bytes[i] = scratch[i];
        return ev;
    }
    if (count < 0 && (errno == EAGAIN || errno == EWOULDBLOCK)) return (struct event){0};
    t->ended = true;
    // Linux's master reports EIO when the final slave reference is closed.
    return event(END, PTY, count == 0 || errno == EIO ? END_NORMAL : END_ERROR, 0);
}

void terminal_write(struct terminal *t, const void *data, size_t length, struct event *response) {
    if (t->exited || t->child <= 0) {
        response->b = 1;
        return;
    }
    ssize_t count;
    do { count = write(t->master, data, length); } while (count < 0 && errno == EINTR);
    if (count < 0 && errno != EAGAIN && errno != EWOULDBLOCK) {
        response->b = errno == EIO ? 1 : 2;
        return;
    }
    response->a = count < 0 ? 0 : count;
    t->writable = (size_t)response->a < length;
}

bool terminal_resize(struct terminal *t, int cols, int rows) {
    return t->child <= 0 || set_size(t->master, cols, rows);
}

bool terminal_signal(struct terminal *t, int sig) {
    if (t->child <= 0 || t->exited) return false;
    pid_t group = tcgetpgrp(t->master);
    return kill(-(group > 0 ? group : t->child), sig) == 0;
}

bool terminal_close(struct terminal *t) {
    if (t->child <= 0) return true;
    if (!t->exited) terminal_signal(t, SIGHUP);
    close(t->master);
    bool settled = true;
    if (!t->exited) {
        struct pollfd ready = {.fd = t->pidfd, .events = POLLIN};
        if (poll(&ready, 1, 0) <= 0) kill(t->child, SIGKILL);
        struct event ignored;
        settled = terminal_exit(t, &ignored, true);
    }
    close(t->pidfd);
    *t = (struct terminal){.master = -1, .pidfd = -1, .ended = true};
    return settled;
}
