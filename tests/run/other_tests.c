// What another C compiler's tests showed: each of these went wrong, or was refused.
#include <stddef.h>
#include <stdio.h>
#include <string.h>

// A designator that goes on inside one member of a union, after another member had a value.
struct pair { union { struct { int i, j; } s1, s2; } u; };
static struct pair p1 = { .u.s2.i = 7, .u.s1.j = 3 }, p2 = { .u.s1 = { 1, 2 }, .u.s1.j = 5 }, p3 = { .u.s2 = { 1, 2 }, .u.s1.i = 6 }, p4 = { .u.s1.i = 7, .u.s1.j = 3 };
static void pairs(void) {
    struct pair q = { .u.s2.i = 7, .u.s1.j = 3 };
    printf("pairs %d %d, %d %d, %d %d, %d %d, %d %d\n", p1.u.s1.i, p1.u.s1.j, p2.u.s1.i, p2.u.s1.j, p3.u.s1.i, p3.u.s1.j, p4.u.s1.i, p4.u.s1.j, q.u.s1.i, q.u.s1.j);
}

// Which zeros are null pointers? Linux asks this way whether something is an integer constant expression.
#define IS_CONSTANT(x) (sizeof(int) == sizeof(*(1 ? ((void *)((long)(x) * 0l)) : (int *)1)))
#define KIND(e) _Generic((e), void *: 'v', char *: 'c', int *: 'i')
static void nulls(int n) {
    volatile double f = 1;
    printf("nulls %c%c%c%c ", KIND(n ? "a" : (void *)(void *)0), KIND(n ? "a" : (void *)0), KIND(n ? (int *)0 : (void *)(1 - 1)), KIND(n ? (int *)0 : (void *)(char *)0));
    printf("%d%d%d%d%d%d%d%d ", IS_CONSTANT(3), IS_CONSTANT(n), IS_CONSTANT(0 && n), IS_CONSTANT(1 || n), IS_CONSTANT(1 ? 1 : n), IS_CONSTANT(0 ? n : 1), IS_CONSTANT(!"a"), IS_CONSTANT(0 ? f : 1));
    printf("%d%d%d%d%d\n", IS_CONSTANT(sizeof n), IS_CONSTANT(1 ? 1 : 2), IS_CONSTANT((int)2.5), IS_CONSTANT(0 && 1), IS_CONSTANT((char)300 << 2));
}

// Whether something is at an address is known.
extern int somewhere;
_Static_assert((_Bool)"abc" && (_Bool)&somewhere + (_Bool)nulls == 2, "");
int somewhere;

// What a comparison leaves in the processor's flags.
static void flags(long a, long b) {
    int z; char c; long l; _Bool be;
    __asm__("cmp %5,%4" : "=@ccz"(z), "=@ccc"(c), "=@ccl"(l), "=@ccbe"(be) : "r"(a), "r"(b));
    printf("flags %d %d %ld %d\n", z, c, l, be);
}

// Labels that a block keeps to itself, beside one that comes after it.
static int labels(int v) {
    { __label__ again; if (v) goto again; goto out; again: v = 5; }
    { __label__ again; again: if (v++ < 9) goto again; }
    v += ({ __label__ inner; if (v > 100) goto out; inner: 3; });
    do { __label__ here; __asm__ goto("jmp %l[here]" :::: here, out); v = 0; here: v++; } while (v < 16);
out:
    return v;
}

// Macros.
#define TEXT(x) #x
#define SHOW(x) TEXT(x)
#define MESSAGE "bar"
#define PRAGMAS _Pragma("foo") _Pragma(MESSAGE)
#define END(X, ...) __VA_OPT__(a X) ## b
#define BEGIN(X, ...) a ## __VA_OPT__(X b)
#define END2(X, ...) __VA_OPT__(a X ## X) ## b
#define BEGIN2(X, ...) a ## __VA_OPT__(X ## X b)
#define BOTH(X, ...) l ## __VA_OPT__(X m X) ## r

int main(void) {
    pairs();
    nulls(0);
    flags(1, 2); flags(2, 2); flags(-1, 1);
    printf("labels %d %d\n", labels(0), labels(1));
    printf("macros %s [%s] [%s] [%s] [%s] [%s] [%s]\n", SHOW(PRAGMAS), SHOW(END(,.)), SHOW(BEGIN(,.)), SHOW(END2(,.)), SHOW(BEGIN2(,.)), SHOW(BOTH(,.)), SHOW(BOTH(q,.)));
    printf("%d %d\n", (int)strlen(__TIMESTAMP__), (int)strlen(__DATE__ __TIME__));
    return 0;
}
