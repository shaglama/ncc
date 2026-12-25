// <tgmath.h>: one name for every type of argument, and each argument worked out once. C17 7.25.
#include <tgmath.h>
#include <stdio.h>
#define SIZE(x) printf("%s %zu\n", #x, sizeof(x))
#define SHOW(x) printf("%s %.10Lg\n", #x, (long double)(x))
#define SHOWZ(x) do { _Complex long double z_ = (x); printf("%s %.10Lg %.10Lg\n", #x, creall(z_), cimagl(z_)); } while (0)
int main(void)
{
    float f = 2; double d = 3; long double l = 5; int i = 7, n; char c = 1; unsigned long u = 9;
    _Complex float zf = 1 + 2i; _Complex double z = 3 - 4i; _Complex long double zl = 1i;
    SIZE(sqrt(f)); SIZE(sqrt(d)); SIZE(sqrt(l)); SIZE(sqrt(i)); SIZE(sqrt(c)); SIZE(sqrt(zf)); SIZE(sqrt(z)); SIZE(sqrt(zl)); SIZE(fabs(zf)); SIZE(fabs(z)); SIZE(fabs(zl));
    SIZE(pow(f, f)); SIZE(pow(f, i)); SIZE(pow(f, d)); SIZE(pow(f, l)); SIZE(pow(f, zf)); SIZE(pow(d, zf)); SIZE(pow(zf, l)); SIZE(fmax(f, i)); SIZE(atan2(f, f)); SIZE(fma(f, f, l)); SIZE(ldexp(f, 2)); SIZE(ilogb(l)); SIZE(cimag(zf)); SIZE(carg(l)); SIZE(conj(f));
    SHOW(sqrt(f)); SHOW(sqrt(l)); SHOW(sqrt(u)); SHOW(sin(f)); SHOW(exp(d)); SHOW(cbrt(l)); SHOW(hypot(f, 3)); SHOW(fma(f, d, l)); SHOW(frexp(l, &n)); SHOW(n); SHOW(lround(2.5f)); SHOW(remquo(l, 3, &n)); SHOW(n); SHOW(fabs(-f)); SHOW(fabs(z)); SHOW(nexttoward(f, 3) > f);
    SHOWZ(sqrt(z)); SHOWZ(exp(zf)); SHOWZ(pow(z, 2)); SHOWZ(conj(z)); SHOWZ(cproj(z)); SHOW(creal(z)); SHOW(cimag(zl)); SHOW(carg(-1)); SHOW(fabs(i++)); SHOW(i); SHOW(floor(f += 0.5f)); SHOW(f);
    return 0;
}
