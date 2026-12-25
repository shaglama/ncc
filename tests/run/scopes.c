// Names: which one is meant, declarations that go together, and types that are hard to read.
#include <stdio.h>
#include <signal.h>
typedef int T; typedef T *PT, AT[3]; typedef struct S S; struct S { S *s; T t; }; typedef int F(int); static F twice; static int twice(int n) { return n * 2; } int g; extern int g; int g; static int h; static int h; static int h = 4; extern int v[]; int v[4] = { 1, 2, 3 }; static T t(T t) { return t + 1; } enum e { X, Y, Z }; int x = 1;
static int (*(*maker(int n))[2])(int) { static F *table[2] = { twice, t }; return n ? &table : 0; } static void (*(*sig)(int, void (*)(int)))(int) = signal; static char *(*(*deep[2])(void))[3]; static const char *const names[] = { "a", "b" }; int unsigned long const long static huge = 5; static int (((parens))) = 6; static int old(a, b, c) int a, b; char c; { return a * 100 + b * 10 + c; }
static int f(void) { extern int g; g = 7; { int g = 8; { extern int g; g++; } } return g; } static int shadow(int x) { { int x = 5; { extern int x; x += 1; return x * 10; } } }
int main(void)
{
    T T = 3; printf("%d\n", T); { typedef char T; T c = 'c'; printf("%zu %c\n", sizeof(T), c); } PT p = &g; AT a = { 1, 2, 3 }; printf("%d %d %d\n", *p, a[2], (int)sizeof(AT)); S s = { &s, 5 }; printf("%d\n", s.s->s->t); printf("%d %d\n", (*(*maker(1))[0])(5), (*maker(1))[1](5)); printf("%d\n", sig == signal); printf("%zu %s\n", sizeof deep, names[1]); printf("%lld %d\n", huge, parens); printf("%d\n", old(1, 2, 3)); printf("%d ", f()); printf("%d\n", g); printf("%d ", shadow(3)); printf("%d\n", x); printf("%zu\n", sizeof(int (*)[5]) + sizeof(int[5]) + sizeof(struct { char c[3]; }));
    enum e e = Z; { enum e { X = 9 } e = X; printf("%d\n", e); } printf("%d %d\n", e, X); struct in { struct later *l; int n; } i = { 0, 1 }; struct later { int q; } l = { 5 }; i.l = &l; printf("%d\n", i.l->q); int X = 4; printf("%d\n", X); for (int i = 0; i < 1; i++) { int i = 9; printf("%d\n", i); } int sizeof_ = sizeof(T) + sizeof T; printf("%d\n", sizeof_); { int printf_ = 1; (void)printf_; } int (*fp)(int) = twice; fp = &twice; fp = *twice; printf("%d %d\n", fp(1), (***fp)(2)); int y = x, x = y + 1; printf("%d\n", x); return t(-1);
}
