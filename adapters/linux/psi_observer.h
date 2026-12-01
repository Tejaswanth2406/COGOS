#ifndef COGOS_ADAPTERS_LINUX_PSI_OBSERVER_H
#define COGOS_ADAPTERS_LINUX_PSI_OBSERVER_H

#include "ports/observer.h"

int cg_psi_parse_line(const char *line, double *avg10, double *avg60, double *avg300, uint64_t *total_us);
int cg_psi_read(cg_psi_resource resource, uint64_t timestamp_ns, cg_psi_sample *out);

#endif
