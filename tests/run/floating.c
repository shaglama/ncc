// Floating point: arithmetic, comparisons with what's not a number, and turning into integers and back.
#include <stdio.h>
#include <math.h>
#include <float.h>
static volatile float f = 1.1f, fz = 0; static volatile double d = 2.2, dz = 0, inf, nan_; static volatile long double e = 3.3L, ez = 0;
#define D(x) printf("%-22s %a\n", #x, (double)(x))
#define L(x) printf("%-22s %La\n", #x, (long double)(x))
#define I(x) printf("%-22s %lld\n", #x, (long long)(x))
#define B(x) printf("%-22s %d\n", #x, (x) != 0)
int main(void)
{
    inf = 1 / dz; nan_ = inf - inf;
    D(f + d); D(f * f); D(f / 3); D(d - f); D(-d); D(-dz); D(0.0 - dz); D(d / -dz); L(e * e); L(e + d); L(e / 3); L(-ez); L(f + 1.0L); D(f + 1); D(1 / 3); D(1 / 3.0); D(1 / 3.0f);
    I(d); I(-d); I(f * 100); I(e * 1e15L); I((int)-2.99); I((unsigned)3e9); I((unsigned char)200.7); I((long)1e18); I((unsigned long)1.5e19 >> 1); I((short)-300.5);
    D(16777217); D((float)16777217); D((float)0x7fffffffffffffff); D((double)0xffffffffffffffffu); D((float)(__int128)1e30); L(0xffffffffffffffffu); L((long)-5); D(9007199254740993);
    B(nan_ == nan_); B(nan_ != nan_); B(nan_ < 1); B(nan_ > 1); B(nan_ <= 1); B(nan_ >= 1); B(!(nan_ < 1)); B(!nan_); B(nan_ && 1); B(inf > DBL_MAX); B(-inf < -DBL_MAX); B(dz == -dz); B(!dz); B(!-dz);
    B(isnan(nan_)); B(isinf(inf)); B(isfinite(d)); B(isnormal(DBL_MIN / 2)); B(signbit(-dz)); B(isgreater(nan_, 1)); B(isunordered(nan_, 1)); B(islessgreater(1.0, 2.0));
    I(fpclassify(dz) == FP_ZERO); I(fpclassify(nan_) == FP_NAN); I(fpclassify(inf) == FP_INFINITE); I(fpclassify(d) == FP_NORMAL); I(fpclassify(DBL_MIN / 4) == FP_SUBNORMAL);
    D(FLT_MAX); D(FLT_MIN); D(FLT_EPSILON); D(DBL_MAX); D(DBL_MIN); D(DBL_EPSILON); L(LDBL_MAX); L(LDBL_MIN); L(LDBL_EPSILON); I(LDBL_MANT_DIG); I(sizeof e); I(FLT_EVAL_METHOD);
    D(sqrt(2)); D(floor(-2.5)); D(fmod(7, 2.5)); D(fabs(-3)); D(sqrtf(2)); L(sqrtl(2)); D(HUGE_VAL); D(INFINITY); D(pow(2, 0.5)); D(ldexp(1, -1074)); D(copysign(1, -0.0));
    f += 0.1; D(f); f *= 3; D(f); d /= f; D(d); d -= 1; D(d); f++; D(f); --d; D(d); D(d++); e++; L(e); f = 0.1; D(f); D(f == 0.1); D(f == 0.1f); D(1 ? 1 : 2.0); D(d ? 1 : 2);
    if (dz) puts("no"); else puts("zero is false"); if (nan_) puts("nan is true"); while (fz) puts("no"); D((float)d); D((double)(float)0.1); D(1e39f); D((float)1e-46);
}
