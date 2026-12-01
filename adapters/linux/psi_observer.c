#include "adapters/linux/psi_observer.h"

#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int cg_parse_prefix(const char **cursor, const char *prefix)
{
    size_t length = strlen(prefix);
    if (strncmp(*cursor, prefix, length) != 0) {
        return -1;
    }
    *cursor += length;
    return 0;
}

int cg_psi_parse_line(
    const char *line,
    double *avg10,
    double *avg60,
    double *avg300,
    uint64_t *total_us
)
{
    if (line == NULL || avg10 == NULL || avg60 == NULL || avg300 == NULL || total_us == NULL) {
        return -1;
    }

    const char *cursor = line;
    if (cg_parse_prefix(&cursor, "some ") != 0 && cg_parse_prefix(&cursor, "full ") != 0) {
        return -1;
    }

    char *end = NULL;
    if (strncmp(cursor, "avg10=", 6) != 0) {
        return -1;
    }
    cursor += 6;
    errno = 0;
    *avg10 = strtod(cursor, &end);
    if (errno != 0 || end == cursor || end == NULL) {
        return -1;
    }
    cursor = end;
    if (strncmp(cursor, " avg60=", 7) != 0) {
        return -1;
    }
    cursor += 7;
    errno = 0;
    *avg60 = strtod(cursor, &end);
    if (errno != 0 || end == cursor || end == NULL) {
        return -1;
    }
    cursor = end;
    if (strncmp(cursor, " avg300=", 8) != 0) {
        return -1;
    }
    cursor += 8;
    errno = 0;
    *avg300 = strtod(cursor, &end);
    if (errno != 0 || end == cursor || end == NULL) {
        return -1;
    }
    if (!isfinite(*avg10) || !isfinite(*avg60) || !isfinite(*avg300) ||
        *avg10 < 0.0 || *avg10 > 100.0 ||
        *avg60 < 0.0 || *avg60 > 100.0 ||
        *avg300 < 0.0 || *avg300 > 100.0) {
        return -1;
    }
    cursor = end;
    if (strncmp(cursor, " total=", 7) != 0) {
        return -1;
    }
    cursor += 7;
    errno = 0;
    unsigned long long parsed_total = strtoull(cursor, &end, 10);
    if (errno != 0 || end == cursor || end == NULL) {
        return -1;
    }
    *total_us = (uint64_t)parsed_total;
    return 0;
}

int cg_psi_read(cg_psi_resource resource, uint64_t timestamp_ns, cg_psi_sample *out)
{
    if (out == NULL || resource < CG_PSI_CPU || resource > CG_PSI_IO) {
        return -1;
    }

    const char *path = NULL;
    switch (resource) {
        case CG_PSI_CPU:
            path = "/proc/pressure/cpu";
            break;
        case CG_PSI_MEMORY:
            path = "/proc/pressure/memory";
            break;
        case CG_PSI_IO:
            path = "/proc/pressure/io";
            break;
    }

    FILE *file = fopen(path, "rb");
    if (file == NULL) {
        out->timestamp_ns = timestamp_ns;
        out->resource = resource;
        out->valid = false;
        return 0;
    }

    char line[256];
    while (fgets(line, sizeof(line), file) != NULL) {
        double avg10 = 0.0;
        double avg60 = 0.0;
        double avg300 = 0.0;
        uint64_t total_us = 0;
        if (cg_psi_parse_line(line, &avg10, &avg60, &avg300, &total_us) == 0) {
            out->timestamp_ns = timestamp_ns;
            out->resource = resource;
            out->valid = true;
            out->avg10 = avg10;
            out->avg60 = avg60;
            out->avg300 = avg300;
            out->total_us = total_us;
            fclose(file);
            return 0;
        }
    }

    fclose(file);
    out->timestamp_ns = timestamp_ns;
    out->resource = resource;
    out->valid = false;
    return 0;
}
