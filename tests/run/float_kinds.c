// The kinds of numbers that are asked about by name.
#include <stdio.h>
#include <string.h>
#define ASK(x) (__builtin_iszero(x) + 2 * __builtin_issubnormal(x) + 4 * __builtin_isnormal(x) + 8 * __builtin_issignaling(x) + 16 * __builtin_isnan(x) + 32 * __builtin_isinf(x))
#define ALL(T, S, tiny, small) { T v[] = { 0.0##S, -0.0##S, tiny, -tiny, small, small / 2, -small / 4, 1.0##S, 1e30##S, __builtin_inf(), -__builtin_inf(), __builtin_nan##S(""), -__builtin_nan##S("7"), __builtin_nans##S(""), -__builtin_nans##S("9") }; \
    static int known[] = { ASK(0.0##S), ASK(-0.0##S), ASK(tiny), ASK(-tiny), ASK(small), ASK(small / 2), ASK(-small / 4), ASK(1.0##S), ASK(1e30##S), ASK((T)__builtin_inf()), ASK(-(T)__builtin_inf()), ASK(__builtin_nan##S("")), ASK(-__builtin_nan##S("7")), ASK(__builtin_nans##S("")), ASK(-__builtin_nans##S("9")) }; \
    for (unsigned i = 0; i < sizeof v / sizeof *v; i++) { volatile T x = v[i]; T y = x; printf(" %d%s", ASK(y), ASK(y) == known[i] ? "" : "?"); } printf("\n"); }
int main(void) {
    ALL(float, f, __FLT_DENORM_MIN__, __FLT_MIN__)
    ALL(double, , __DBL_DENORM_MIN__, __DBL_MIN__)
    ALL(long double, l, __LDBL_DENORM_MIN__, __LDBL_MIN__)
    return 0;
}
