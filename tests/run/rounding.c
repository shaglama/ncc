/* npkcee: -std=gnu17 */
// The rounding of floating numbers, changed while the program runs, and the errors that it can ask for.
#include <fenv.h>
#include <float.h>
#include <math.h>
#include <stdio.h>

__attribute__((noinline)) static double third(double a, double b) { return a / b; }                   // no pragma here: to the nearest, or what's set

#pragma STDC FENV_ACCESS ON
static const int modes[4] = { FE_TONEAREST, FE_DOWNWARD, FE_UPWARD, FE_TOWARDZERO };
static volatile double one = 1;
static double still = 1.0 / 3.0;                        // a constant, whatever is set
typedef double pair[2];
typedef float four __attribute__((vector_size(16)));

static const char *flags(void) {
    static char text[8];
    int set = fetestexcept(FE_ALL_EXCEPT), n = 0;
    if (set & FE_INVALID) text[n++] = 'v';
    if (set & FE_DIVBYZERO) text[n++] = 'z';
    if (set & FE_OVERFLOW) text[n++] = 'o';
    if (set & FE_UNDERFLOW) text[n++] = 'u';
    if (set & FE_INEXACT) text[n++] = 'x';
    text[n] = 0;
    feclearexcept(FE_ALL_EXCEPT);
    return text;
}

static void constants(void) {
    static double kept = 1.0 / 3.0;
    enum { COUNT = (int)10.5 };
    int sized[(int)(7.0 / 2.0)];
    pair both = { 1.0 / 3.0, 2.0 };
    printf("  %a %a %a %d %zu\n", 1.0 / 3.0, kept, both[0], COUNT, sizeof sized / sizeof *sized);
    float f = 0.1; double d = 0.1f; long double l = 1.0L / 3.0L;
    printf("  %a %a %La %a\n", f, d, l, (float)16777217);
    printf("  %a %a %a\n", 1.0 + DBL_EPSILON / 4, 1.0 - DBL_EPSILON / 8, 0.1 * 0.1);
    printf("  %a %a\n", still, third(one, 3));
}

static void numbers(double a, double b, float c, long long n, unsigned long long u) {
    four v = { 1, 2, 3, 4 }, w = { 3, 3, 7, 7 };
    v = v / w;
    float sum = c;
    sum += 0.1;
    a += b; int cut = (int)-2.7; unsigned q = (unsigned)3.9;
    printf("  %a %a %a %a\n", a, a * b, a - b / 7, sum);
    printf("  %a %a %a %a\n", (float)a, (float)n, (double)n, (double)u);
    printf("  %a %a %a %a %d %u\n", v[0], v[1], v[2], v[3], cut, q);
    printf("  %.0f %.0f %ld %ld\n", rint(2.5), nearbyint(-2.5), lrint(1.5), lrint(-0.5));
}

static void errors(double zero, double big, double nan, double small) {
    int less;
    double r = 1.0 / 0.0; printf(" %s", flags());
    r = 1.0 / zero; printf(" %s", flags());
    r = zero / zero; printf(" %s", flags());
    r = big * big; printf(" %s", flags());
    r = small * small; printf(" %s", flags());
    r = 1.0 + 2.0; printf(" [%s]", flags());
    r = 1.0 / 3.0; printf(" %s", flags());
    float f = 0.1; printf(" %s", flags());
    f = (float)big; printf(" %s", flags());
    less = nan < 1; printf(" %d%s", less, flags());
    less = nan == 1; printf(" [%d%s]", less, flags());
    less = isless(nan, 1); printf(" [%d%s]", less, flags());
    less = (int)nan == 5; printf(" %s", flags());
    less = (int)2.5; flags(); printf(" %d\n", less);           // GCC does this early, and Clang when it gets there
    (void)r; (void)f;
}
#pragma STDC FENV_ACCESS OFF

static int within(double a, double b) {
    {
#pragma STDC FENV_ACCESS ON
        fesetround(FE_UPWARD);
        double up = 1.0 / 3.0, x = a / b;
        fesetround(FE_DOWNWARD);
        double down = 1.0 / 3.0, y = a / b;
        fesetround(FE_TONEAREST);
        return up > down && x > y;
    }
}

int main(void) {
    _Pragma("STDC FENV_ACCESS ON")
    for (int i = 0; i < 4; i++) {
        fesetround(modes[i]);
        printf("%d\n", i);
        constants();
        numbers(0.1, 0.2, 0.3f, 1234567890123456789, 0xfffffffffffffff1);
    }
    fesetround(FE_TONEAREST);
    feclearexcept(FE_ALL_EXCEPT);
    errors(0, DBL_MAX, NAN, DBL_MIN);
    printf("%d\n", within(1, 3));
    return 0;
}
