/* C17 7.3. The C library's own, and CMPLX, which it only gives to compilers that it knows. */
#include_next <complex.h>
#ifndef CMPLX
# define CMPLX(x, y) __builtin_complex((double)(x), (double)(y))
# define CMPLXF(x, y) __builtin_complex((float)(x), (float)(y))
# define CMPLXL(x, y) __builtin_complex((long double)(x), (long double)(y))
#endif
