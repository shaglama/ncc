/* npkcee: -O2 */
// What real programs had, and npkcee hadn't: from TinyCC's tests, Janet, Redis and others.
#include <stdio.h>
extern int weak_one __attribute__((weak)); static int own; static struct { int a, b[3]; } st;
int s1[] = { "a" ? 5 : 6, &s1 ? 42 : -1, !&own, &own && 1, &s1[1] ? 1 : 2 }, s2 = st.b ? 7 : 8;
int shared __attribute__((common));
// Where this goes is aligned to 16, and where it's from only to 8.
typedef struct { long t; void *ref; } Type;
typedef struct { Type type; union { long double x; long i; } c; } Value;
char filler = 1; Type kinds[5] = { { 1 }, { 2 }, { 3 }, { 4 }, { 5 } }; Value stack[4], *top = stack;
__attribute__((noinline)) static void give(int k) { top->type = kinds[k]; top++; }
static int hot(int x, long p) { if (__builtin_expect(x > 5, 0)) return 1; return __builtin_expect(!!(p & 3), 1) ? 2 : (int)__builtin_expect_with_probability(x, 3, 0.9); }
int main(int n, char **v)
{
    printf("%d %d %d %d %d %d\n", s1[0], s1[1], s1[2], s1[3], s1[4], s2);
    int k = 0, x = ({ a: b: k++; }), y = ({ int m = 4; again: if (m-- > 0) goto again; last: m; });
    printf("%d %d %d %d\n", x, y, &weak_one ? 1 : 0, shared);
    char *p = __builtin_alloca_with_align(n * 5, 1024), *q = __builtin_alloca_with_align(n, 8); p[4] = 3; q[0] = 1;
    printf("%d %d\n", (int)((unsigned long)p % 128), p[4] + q[0]);
    for (int i = 0; i < 4; i++) give(i);
    printf("%ld %ld\n", stack[0].type.t, stack[3].type.t);
    printf("%d %d %d\n", hot(6, 0), hot(1, 2), hot(3, 4));
    register int five __asm__("%esi") = 5; int six; long where;
    __asm__("lea 1(%1), %0" : "=r"(six) : "r"(five) : "%rcx", "cc"); __asm__("lea %P1, %0" : "=r"(where) : "p"(&st));
    printf("%d %d\n", six, (void *)where == &st);
    return 0;
}
