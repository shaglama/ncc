// Complex numbers: C17 6.2.5p11, 6.3.1.6 to 8, 7.3 and Annex G, with GNU's whole ones, `i` and __real__.
#include <stdio.h>
#include <complex.h>
#include <math.h>
#ifndef CMPLX                      // Clang has none, with GNU's library
# define CMPLX(x, y) __builtin_complex((double)(x), (double)(y))
#endif
#include <stdarg.h>
#include <string.h>
#define P(z) do { __typeof__(z) z_ = (z); printf("%s = %.17g %.17g\n", #z, (double)__real__ z_, (double)__imag__ z_); } while (0)
#define PL(z) printf("%s = %.20Lg %.20Lg\n", #z, (long double)creall(z), (long double)cimagl(z))
typedef double complex dc; typedef float complex fc; typedef long double complex lc;
static dc s1 = 1 + 2 * I, s2 = (1 + 2 * I) * (3 - 4 * I), s3 = (1 + 2 * I) / (3 - 4 * I), s4 = 2.5, s5 = -I, s6[3] = { 1, I, 1 + I };
static fc f1 = 1.5f + 2.5fi; static lc l1 = 1.0L / (2 + 3.0Li); static _Complex int i1 = 3 + 4i; static double from = (double)(3 + 4i); static struct { char c; fc z; short n; lc w; } st = { 'a', 1 + 2i, 7, 3 - 4i };
dc add(dc a, dc b) { return a + b; } fc fm(fc a, fc b) { return a * b; } lc ld(lc a, lc b) { return a / b; }
dc dv(dc a, dc b) { return a / b; } dc rd(double a, dc b) { return a / b; } dc md(dc a, double b) { return a * b; }
struct mix { fc a; double b; }; struct mix mx(struct mix m, dc z, int i, lc w) { m.a += z; m.b *= creall(w) + i; return m; }
static dc sum(int n, ...) { va_list l; va_start(l, n); dc r = 0; for (int i = 0; i < n; i++) { r += va_arg(l, dc); r += va_arg(l, fc); r += va_arg(l, lc); r += va_arg(l, _Complex int); } va_end(l); return r; }
int main(void) {
    P(s1); P(s2); P(s3); P(s4); P(s5); P(s6[1]); P(s6[2]); P(f1); PL(l1); P(i1); P(from); P(st.z); PL(st.w); printf("%zu %zu %zu\n", sizeof st, _Alignof(dc), sizeof(fc));
    volatile double x = 1.25, y = -3.5, inf = INFINITY, nan_ = NAN; dc a = x + y * I, b = y - x * I;
    P(add(a, b)); P(fm(a, b)); PL(ld(a, b)); P(dv(a, b)); P(rd(x, b)); P(md(a, y)); P(a - x); P(x - a); P(x * a); P(a / x); P(-a); P(~a); P(+a); P(conj(a));
    printf("%d %d %d %d %d %d\n", a == b, a != b, a == a, x == a, a - y * I == x, !a); if (a) puts("yes"); dc zero = 0; if (zero) puts("no"); puts(zero ? "no" : "zero"); printf("%d %d\n", zero || a, zero && a); dc n = nan_; puts(n ? "nan" : "no");
    P((inf + 0 * I) * a); dc hard = CMPLX(inf, nan_); P(hard * a); P(a / zero); P(hard / a); P(a / hard);
    a += 1; P(a); a -= 2 * I; P(a); a *= b; P(a); a /= b; P(a); a *= 2; P(a); a /= 2; P(a); P(a++); P(a); P(--a); P(a--); double r = 5; r += a; printf("%.17g\n", r); r *= a; printf("%.17g\n", r); int k = 5; k += 2.5 + a; printf("%d\n", k);
    __real__ a = 9; __imag__ a += 1; P(a); double *q = &__imag__ a; *q = 4; P(a); ((double *)&a)[0] = 1; P(a); P(__real__ 3); P(__imag__ 3.5); __real__ r = 2; printf("%g\n", r);
    struct mix m = mx((struct mix){ 1 + 2i, 3 }, a, 2, 3 + 4i); P(m.a); printf("%g\n", m.b); P(sum(2, a, f1, l1, i1, b, (fc)a, (lc)b, (_Complex int)a));
    _Complex int ci = 7 + 3i, cj = 2 - 5i; P(ci * cj); P(ci / cj); P(ci + 2.5); P(ci == 7 + 3i); P(-ci); P(~ci); _Complex char cc = 100 + 100i; cc += cc; P(cc); P((_Complex unsigned)-1); P(cabs(a)); P(csqrt(-1)); P(cexp(I * M_PI)); P(k ? a : 2); P(a ?: b); P((a, b)); P(({ dc t = a; t * t; }));
    dc arr[2] = { [1] = 3i }; P(arr[0]); P(arr[1]); dc e = { }; P(e); dc g = { 5 }; P(g); volatile dc v = a; v *= 2; P(v); _Bool t = a; printf("%d %d\n", t, (_Bool)zero); P((fc)(1e300 + 1i)); P((dc)0.1f); printf("%d\n", _Generic(a, float complex: 1, double complex: 2, default: 3) * 10 + _Generic(1.0if, float complex: 1, default: 3)); P(1e2j); P(0x1p3i); P(2ui);
    struct __attribute__((packed)) { char c; dc z; lc w; } pk = { 1, 2 + 3i, 4 + 5i }; pk.z += 1; pk.w *= 2; P(pk.z); PL(pk.w); P(creal(a) + cimagf(f1)); return creal(s1) != 1;
}
