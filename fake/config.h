// By Sol (OpenAI), task by Muse Wonder (Meta).
#ifndef NITTY_CONFIG_WIRE_H
#define NITTY_CONFIG_WIRE_H

#include "wire.h"
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum config_status { CONFIG_OK, CONFIG_UNREADABLE, CONFIG_OVERSIZED, CONFIG_BAD_NAME };

struct config_input {
    int64_t status, size, name_size;
    unsigned char name[CONFIG_NAME_CAP];
    unsigned char file[CONFIG_FILE_CAP + 1];
};

_Static_assert(offsetof(struct config_input, file) == 56, "config input layout");
_Static_assert(3 * sizeof(int64_t) + 3 * CONFIG_LINE_CAP < CONFIG_GET_SIZE,
               "projected spawn values must fit before the config input");

static inline enum config_state config_at_launch(void) {
    return getenv("NITTY_CONFIG_PATH") || getenv("NITTY_CONFIG_PROFILE")
        ? CONFIG_PENDING : CONFIG_DISABLED;
}

// Read at most one byte beyond the limit directly into the Bridge response.
static inline void config_read(struct config_input *out) {
    out->status = CONFIG_OK;
    out->size = 0;
    out->name_size = 0;
    const char *name = getenv("NITTY_CONFIG_PROFILE");
    if (name) {
        size_t length = strnlen(name, CONFIG_NAME_CAP + 1);
        if (!length || length > CONFIG_NAME_CAP) {
            out->status = CONFIG_BAD_NAME;
            return;
        }
        memcpy(out->name, name, length);
        out->name_size = (int64_t)length;
    }
    const char *path = getenv("NITTY_CONFIG_PATH");
    if (!path) return;
    int fd = open(path, O_RDONLY | O_CLOEXEC | O_NONBLOCK);
    if (fd < 0) {
        out->status = CONFIG_UNREADABLE;
        return;
    }
    struct stat statbuf;
    if (fstat(fd, &statbuf) < 0 || !S_ISREG(statbuf.st_mode)) {
        out->status = CONFIG_UNREADABLE;
    } else {
        size_t used = 0;
        while (used < sizeof(out->file)) {
            ssize_t count = read(fd, out->file + used, sizeof(out->file) - used);
            if (count < 0 && errno == EINTR) continue;
            if (count < 0) out->status = CONFIG_UNREADABLE;
            if (count <= 0) break;
            used += (size_t)count;
        }
        if (used > CONFIG_FILE_CAP) out->status = CONFIG_OVERSIZED;
        out->size = (int64_t)used;
    }
    close(fd);
}

// Validate the length-delimited projection before either host consumes it.
static inline bool config_spawn_wire(const int64_t *lengths, size_t payload) {
    const unsigned char *data = (const unsigned char *)(lengths + 3);
    size_t used = 0;
    for (size_t i = 0; i < 3; ++i) {
        int64_t length = lengths[i];
        if (length == -1) continue;
        if (length < 0 || length > CONFIG_LINE_CAP || (size_t)length > payload - used) return false;
        if (i == 1 && length > 0) {
            size_t argc = 1;
            bool starts_argument = true;
            for (int64_t j = 0; j < length; ++j) {
                bool separator = data[used + (size_t)j] == 0;
                if (separator && (starts_argument || ++argc > CONFIG_ARG_CAP)) return false;
                starts_argument = separator;
            }
            if (starts_argument) return false;
        } else if (i != 1 && (!length || memchr(data + used, 0, (size_t)length))) {
            return false;
        }
        used += (size_t)length;
    }
    return used == payload;
}

#endif
