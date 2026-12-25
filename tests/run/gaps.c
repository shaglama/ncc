/* What the first tests missed: each of these is here because a mistake went by unnoticed. */
#include <stdio.h>
#include <string.h>

// A flexible member's last values are zeros, and are part of the variable all the same.
struct words { int n; char t[]; };
static struct words w = { 2, "abc" };
struct __attribute__((packed)) pair { short a, b; };
static struct { char c; struct pair p[]; } flexible = { 1, { { 1, 2 }, { 0, 3 }, { 0, 0 } } };

// NaNs that signal: what's worked out from one doesn't, and is never an infinity.
static unsigned long bits(double d) { unsigned long u; memcpy(&u, &d, 8); return u; }
static unsigned bitsf(float f) { unsigned u; memcpy(&u, &f, 4); return u; }
static float narrow = (float)__builtin_nans("1"), kept = __builtin_nansf("9");
static double wide = (double)__builtin_nansf("1"), less = 1.0 - __builtin_nan("3"), more = __builtin_nans("9") + 1;

_Pragma("pack(push, 1)")
struct tight { char c; long l; };
_Pragma("pack(pop)")
struct loose { char c; long l; };

// The distance between labels, in 8 bytes and in 4.
static int labels(int n) {
    static const long far[] = { &&one - &&one, &&two - &&one };
    static const int near[] = { &&one - &&one, &&two - &&one };
    goto *(&&one + (n < 2 ? far[n] : near[n - 2]));
one:
    return 1;
two:
    return 2;
}

// What starts a volatile variable is there when something jumps back.
static int once(int n) { volatile int v = 5, a[3] = { n, 2 }; v += a[0] + a[1] + a[2]; return v; }

// Where a constant is needed, what isn't known yet is a no.
static int asked(int x) { _Static_assert(!__builtin_constant_p(x), "no"); enum { A = __builtin_constant_p(x) ? 4 : 7 }; switch (x) { case A: return 20; } return __builtin_choose_expr(__builtin_constant_p(x), 1, 2); }
int main(void) {
    printf("%s %d %d %d %d\n", w.t, w.t[3], flexible.p[1].b, flexible.p[2].a, flexible.p[2].b);
    printf("%x %x %lx %lx %lx\n", bitsf(narrow), bitsf(kept), bits(wide), bits(less), bits(more));
    printf("%zu %zu\n", sizeof(struct tight), sizeof(struct loose));
    printf("%d%d%d%d %d\n", labels(0), labels(1), labels(2), labels(3), once(1));
    long double root, x87 = 2.25L; double angle; float four;
    __asm__("fsqrt" : "=t"(root) : "0"(x87)); __asm__("fpatan" : "=t"(angle) : "0"(1.0), "u"(1.0) : "st(1)"); __asm__("sqrtss %1, %0" : "=x"(four) : "x"(16.0f));
    printf("%Lg %.6f %g\n", root, angle, four);
    printf("%d %d %d\n", asked(7), asked(1), (int)sizeof(char[__builtin_constant_p(angle) + 2]));
    return 0;
}
