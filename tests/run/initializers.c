// First values: in order, named, nested, with braces left out, and worked out before the program starts.
#include <stdio.h>
#include <stddef.h>
struct p { int x, y; }; struct l { struct p a, b; int n[3]; const char *s; }; union u { char c; int i; double d; }; struct w { char name[4]; struct p at[2]; union u u; };
int a1[5] = { 1, 2, [4] = 5 }, a2[] = { [3] = 1, 2, [1] = 7, 8 }, a3[2][3] = { 1, 2, 3, 4 }, a4[2][3] = { { 1 }, { [1] = 2 } }, a5[] = { [0 ... 3] = 9, [2] = 1 }, a6[2][2][2] = { 1, 2, { 3 }, { { 5, 6 }, 7 } };
struct l l1 = { 1, 2, 3, 4, 5, 6, 7, "s" }, l2 = { { 1 }, .b.y = 9, .n = { [1] = 4, 5 }, .s = "t" }, l3[] = { { .s = "u" }, [2].a = { 3, 4 }, [1] = { .n = { [2] = 6 } } }; struct w w1 = { "abcd", { { 1, 2 }, 3 }, { 'x' } }, w2 = { { 'a' }, .at[1].y = 8, .u.d = 2.5 };
union u u1 = { .i = 0x01020304 }, u2 = { 65 }; struct p *where = &l1.b, *second = &(struct p){ 5, 6 }; int *into = &a3[1][2], *past = a1 + 5; ptrdiff_t apart = &a1[4] - &a1[1]; size_t off = offsetof(struct l, n[2]), size = sizeof(a2) / sizeof *a2;
char c1[] = "abc", c2[5] = "abc", c3[] = { "xyz" }, c4[3] = { 'a', 'b' }, *c5[] = { "p", "q" }, c6[2][3] = { "ab", "cd" }; int e1 = 3 * 4 + (7 > 2), e2 = sizeof(int) == 4 ? 10 : 20, e3 = 'a' + 1, e4 = (int)3.9, e5 = -(-5) % 3, e6 = !0; double f1 = 1 / 4.0, f2 = 3, f3 = 1e10 * 2; float f4 = 0.1; _Bool b1 = 4, b2 = 0.5;
long g1 = (long)&((struct l *)0)->s, g2 = 1L << 40, g3 = -1; unsigned g4 = -1; enum { E1 = 5, E2, E3 = E2 * 2 } en = E3; extern int late; int *to_late = &late; int late = 77; int tentative; int tentative; int tentative = 3; int (*fn)(const char *, ...) = printf; void *self = &self; const int cn = 6; int zero[3]; static struct { int a; struct { int b[2]; }; } an = { 1, { { 2, 3 } } };
static int calls; static int next(void) { return ++calls; }
int main(void)
{
#define ALL(a) for (unsigned i = 0; i < sizeof a / sizeof(int); i++) printf("%d ", ((int *)a)[i]); puts(#a)
    ALL(a1); ALL(a2); ALL(a3); ALL(a4); ALL(a5); ALL(a6); ALL(zero); printf("%d %d %d %d %d %s\n", l1.a.y, l1.b.x, l1.b.y, l1.n[0], l1.n[2], l1.s); printf("%d %d %d %d %d %s\n", l2.a.x, l2.a.y, l2.b.y, l2.n[1], l2.n[2], l2.s); printf("%zu %s %d %d\n", sizeof l3 / sizeof *l3, l3[0].s, l3[1].n[2], l3[2].a.y);
    printf("%.4s %d %d %c\n", w1.name, w1.at[0].y, w1.at[1].x, w1.u.c); printf("%d %d %d %g\n", w2.name[0], w2.name[1], w2.at[1].y, w2.u.d); printf("%d %d %d %d %d %d\n", u1.c, u2.c, where->x, second->y, *into, (int)(past - a1)); printf("%td %zu %zu\n", apart, off, size);
    printf("%s %zu %s %d %s %c%c%d %s %.3s\n", c1, sizeof c1, c2, c2[4], c3, c4[0], c4[1], c4[2], c5[1], c6[1]); printf("%d %d %d %d %d %d %g %g %g %.9g %d %d\n", e1, e2, e3, e4, e5, e6, f1, f2, f3, f4, b1, b2); printf("%ld %ld %ld %u %d %d %d %d %d\n", g1, g2, g3, g4, en, *to_late, tentative, self == &self, cn); fn("%d %d\n", an.b[0], an.b[1]);
    int x = 3, v[] = { x, x * 2, [5] = x + 1 }; ALL(v); struct l s = { .n = { x }, .a = { .y = x }, .s = "local" }; printf("%d %d %d %s\n", s.n[0], s.a.y, s.b.x, s.s); struct p q = { next(), next() }, r[2] = { q, { 8 } }, *t = (struct p[]){ { 1, 2 }, q }; printf("%d %d %d %d\n", q.x, r[0].y, r[1].y, t[1].x);
    static int st = 5; static int *sp = &st; ++*sp; printf("%d\n", st); for (int i = 0; i < 3; i++) { static int kept = 10; int fresh = 10; printf("%d %d, ", kept++, fresh++); } puts(""); char s1[] = "local", s2[10] = "ab"; printf("%zu %d\n", sizeof s1, s2[9]); int big[100] = { [50] = 1 }; int n = 0; for (int i = 0; i < 100; i++) n += big[i]; printf("%d\n", n);
    int *cl = (int[]){ 1, 2, 3 }; cl[1] = 9; printf("%d %d\n", cl[1], (int){ 7 }); struct l e = { }; printf("%d %d\n", e.a.x, e.s == 0); int y = { 5 }; printf("%d\n", y); int self2 = sizeof self2; printf("%d\n", self2); struct p sw = { .y = 1, .x = 2 }; printf("%d %d\n", sw.x, sw.y); union u uu = { }; printf("%g\n", uu.d); struct p over = { .x = 1, .x = 2 }; printf("%d %d\n", over.x, over.y);
}
