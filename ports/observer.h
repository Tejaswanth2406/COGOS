#ifndef COGOS_PORTS_OBSERVER_H
#define COGOS_PORTS_OBSERVER_H

#include <stdbool.h>
#include <stdint.h>

typedef enum cg_psi_resource {
    CG_PSI_CPU = 0,
    CG_PSI_MEMORY,
    CG_PSI_IO
} cg_psi_resource;

typedef struct cg_psi_sample {
    uint64_t timestamp_ns;
    cg_psi_resource resource;
    bool valid;
    double avg10;
    double avg60;
    double avg300;
    uint64_t total_us;
} cg_psi_sample;

#endif
