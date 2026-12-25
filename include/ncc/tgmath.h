/* C17 7.25: the names of <math.h> and <complex.h> for every type of argument. The C library's
   own header only knows compilers with a __float128.

   An integer counts as a double. No argument is worked out more than once: what's asked in a
   _Generic isn't worked out at all. */
#ifndef __NCC_TGMATH_H
#define __NCC_TGMATH_H
#include <math.h>
#include <complex.h>

/* A zero of the real type that an argument is worth. */
#define __ncc_real(x) _Generic((x), float: 0.0f, _Complex float: 0.0f, long double: 0.0L, _Complex long double: 0.0L, default: 0.0)
#define __ncc_kind(x) _Generic((x), float: 0.0f, _Complex float: 0.0if, long double: 0.0L, _Complex long double: 0.0iL, _Complex double: 0.0i, default: 0.0)

/* Of one argument, or by the first; by two; and those that take complex numbers too. */
#define __ncc_1(fn, x) _Generic(__ncc_real(x), float: fn##f, long double: fn##l, default: fn)
#define __ncc_2(fn, x, y) _Generic(__ncc_real(x) + __ncc_real(y), float: fn##f, long double: fn##l, default: fn)
#define __ncc_c(fn, x) _Generic(__ncc_kind(x), float: fn##f, long double: fn##l, _Complex float: c##fn##f, _Complex long double: c##fn##l, _Complex double: c##fn, default: fn)

#undef acos
#define acos(x) __ncc_c(acos, x)(x)
#undef asin
#define asin(x) __ncc_c(asin, x)(x)
#undef atan
#define atan(x) __ncc_c(atan, x)(x)
#undef acosh
#define acosh(x) __ncc_c(acosh, x)(x)
#undef asinh
#define asinh(x) __ncc_c(asinh, x)(x)
#undef atanh
#define atanh(x) __ncc_c(atanh, x)(x)
#undef cos
#define cos(x) __ncc_c(cos, x)(x)
#undef sin
#define sin(x) __ncc_c(sin, x)(x)
#undef tan
#define tan(x) __ncc_c(tan, x)(x)
#undef cosh
#define cosh(x) __ncc_c(cosh, x)(x)
#undef sinh
#define sinh(x) __ncc_c(sinh, x)(x)
#undef tanh
#define tanh(x) __ncc_c(tanh, x)(x)
#undef exp
#define exp(x) __ncc_c(exp, x)(x)
#undef log
#define log(x) __ncc_c(log, x)(x)
#undef sqrt
#define sqrt(x) __ncc_c(sqrt, x)(x)
#undef pow
#define pow(x, y) _Generic(__ncc_kind(x) + __ncc_kind(y), float: powf, long double: powl, _Complex float: cpowf, _Complex long double: cpowl, _Complex double: cpow, default: pow)((x), (y))
#undef fabs
#define fabs(x) _Generic(__ncc_kind(x), float: fabsf, long double: fabsl, _Complex float: cabsf, _Complex long double: cabsl, _Complex double: cabs, default: fabs)(x)

#undef cbrt
#define cbrt(x) __ncc_1(cbrt, x)(x)
#undef ceil
#define ceil(x) __ncc_1(ceil, x)(x)
#undef erf
#define erf(x) __ncc_1(erf, x)(x)
#undef erfc
#define erfc(x) __ncc_1(erfc, x)(x)
#undef exp2
#define exp2(x) __ncc_1(exp2, x)(x)
#undef expm1
#define expm1(x) __ncc_1(expm1, x)(x)
#undef floor
#define floor(x) __ncc_1(floor, x)(x)
#undef lgamma
#define lgamma(x) __ncc_1(lgamma, x)(x)
#undef log10
#define log10(x) __ncc_1(log10, x)(x)
#undef log1p
#define log1p(x) __ncc_1(log1p, x)(x)
#undef log2
#define log2(x) __ncc_1(log2, x)(x)
#undef logb
#define logb(x) __ncc_1(logb, x)(x)
#undef nearbyint
#define nearbyint(x) __ncc_1(nearbyint, x)(x)
#undef rint
#define rint(x) __ncc_1(rint, x)(x)
#undef round
#define round(x) __ncc_1(round, x)(x)
#undef tgamma
#define tgamma(x) __ncc_1(tgamma, x)(x)
#undef trunc
#define trunc(x) __ncc_1(trunc, x)(x)
#undef ilogb
#define ilogb(x) __ncc_1(ilogb, x)(x)
#undef llrint
#define llrint(x) __ncc_1(llrint, x)(x)
#undef llround
#define llround(x) __ncc_1(llround, x)(x)
#undef lrint
#define lrint(x) __ncc_1(lrint, x)(x)
#undef lround
#define lround(x) __ncc_1(lround, x)(x)
#undef atan2
#define atan2(x, y) __ncc_2(atan2, x, y)((x), (y))
#undef copysign
#define copysign(x, y) __ncc_2(copysign, x, y)((x), (y))
#undef fdim
#define fdim(x, y) __ncc_2(fdim, x, y)((x), (y))
#undef fmax
#define fmax(x, y) __ncc_2(fmax, x, y)((x), (y))
#undef fmin
#define fmin(x, y) __ncc_2(fmin, x, y)((x), (y))
#undef fmod
#define fmod(x, y) __ncc_2(fmod, x, y)((x), (y))
#undef hypot
#define hypot(x, y) __ncc_2(hypot, x, y)((x), (y))
#undef nextafter
#define nextafter(x, y) __ncc_2(nextafter, x, y)((x), (y))
#undef remainder
#define remainder(x, y) __ncc_2(remainder, x, y)((x), (y))
#undef fma
#define fma(x, y, z) _Generic(__ncc_real(x) + __ncc_real(y) + __ncc_real(z), float: fmaf, long double: fmal, default: fma)((x), (y), (z))
#undef remquo
#define remquo(x, y, q) __ncc_2(remquo, x, y)((x), (y), (q))
#undef frexp
#define frexp(x, p) __ncc_1(frexp, x)((x), (p))
#undef ldexp
#define ldexp(x, n) __ncc_1(ldexp, x)((x), (n))
#undef nexttoward
#define nexttoward(x, y) __ncc_1(nexttoward, x)((x), (y))
#undef scalbn
#define scalbn(x, n) __ncc_1(scalbn, x)((x), (n))
#undef scalbln
#define scalbln(x, n) __ncc_1(scalbln, x)((x), (n))

#undef carg
#define carg(z) __ncc_1(carg, z)(z)
#undef cimag
#define cimag(z) __ncc_1(cimag, z)(z)
#undef conj
#define conj(z) __ncc_1(conj, z)(z)
#undef cproj
#define cproj(z) __ncc_1(cproj, z)(z)
#undef creal
#define creal(z) __ncc_1(creal, z)(z)

#endif
