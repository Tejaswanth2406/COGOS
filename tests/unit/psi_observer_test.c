#include "adapters/linux/psi_observer.h"

#include <assert.h>
#include <math.h>
#include <stdint.h>

int main(void)
{
    double avg10 = 0.0;
    double avg60 = 0.0;
    double avg300 = 0.0;
    uint64_t total_us = 0;

    assert(cg_psi_parse_line(
        "some avg10=1.25 avg60=2.50 avg300=3.75 total=123456\n",
        &avg10,
        &avg60,
        &avg300,
        &total_us
    ) == 0);
    assert(avg10 == 1.25);
    assert(avg60 == 2.50);
    assert(avg300 == 3.75);
    assert(total_us == 123456);

    assert(cg_psi_parse_line("broken\n", &avg10, &avg60, &avg300, &total_us) != 0);
    assert(cg_psi_parse_line(
        "some avg10=101 avg60=2.5 avg300=3.75 total=123456\n",
        &avg10,
        &avg60,
        &avg300,
        &total_us
    ) != 0);

    cg_psi_sample unavailable;
    assert(cg_psi_read(CG_PSI_MEMORY, UINT64_C(42), &unavailable) == 0);
    assert(unavailable.timestamp_ns == UINT64_C(42));
    assert(unavailable.resource == CG_PSI_MEMORY);
    return 0;
}
