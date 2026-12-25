/* npkcee: -w */
// What a program starts with can come from what's in a const: GCC and Clang both let it.
#include <stdio.h>
struct P { int a : 5; int b : 7; const char *n; struct { short z[3]; } in; };
union U { int i; float f; };
static const int t[3] = { 1, 2, 3 };
int b = t[1], e = *&t[2], zero[4] = { t[0], [3] = t[2] * 7 };
const struct { int x; struct { char c[3]; } y; } s = { 5, { "ab" } };
int c = s.y.c[1] + s.x, late = s.y.c[2];
static const int *const p = &t[2];
const int *q = p;
int d = "abc"[1], wide = L"xyz"[2];
static const struct P w[2] = { { 3, -9, "hey", { { 1, 2, 3 } } }, { -4, 8, "ho", { { 4, 5, 6 } } } };
struct P copy = w[1], both[2] = { w[1], w[0] };
struct { char lead; struct P in; } around = { 'z', w[0] };
const char *name = w[0].n, *later = w[0].n + 1;
int fields = w[0].b + w[1].a;
short deep = w[1].in.z[2];
double real = (double)w[1].in.z[0] / 8;
const float ff[2] = { 1.5f, 2.5f };
float twice = ff[1] * 2;
const union U u = { 7 };
int from_union = u.i;
const _Bool yes = 5;
int one = yes, same = &b == &b, other = &b != &c;
const long double ld[2] = { 1.25L, -3.5L };
long double pick = ld[1];
const unsigned char big = 250;
int added = big + 10;
struct T { struct { int m[2]; } in; } nested = { .in = { (int){ 4 } } };
int from_literal = (int){ 12 }, part = (struct P){ 3, 4 }.b;
#define X __builtin_complex
#define I __builtin_inf()
#define N __builtin_nan("")
double _Complex z[] = { X(1., 1.) / X(0., N), X(1e300, 1e300) / X(1e300, 2e300), X(1., 2.) / X(0., 0.), X(-I, 2.) / X(3., 4.),
    X(1., 2.) / X(I, -I), X(I, N) * X(1., 2.), X(I, I) * X(N, 1.), X(3., -4.) / X(-0., 0.), X(1e-300, 1e-300) / X(1e-300, 0.) };
float _Complex zf[] = { X(1.f, 2.f) / X(3e30f, 4e30f), X(3e30f, 1.f) / X(1e30f, 1e30f) };
static int kept(void)
{
    const int k = 7;
    static int from_local = k + 1;
    static const struct P again = { 1, 2, "in" };
    static int inner = again.b;
    return from_local++ + inner;
}
static void show(double v)
{
    if (v != v) printf(" nan"); else printf(" %g", v);
}
int main(void)
{
    printf("%d %d %d %d %d %d %d %d %d %d\n", b, e, zero[0], zero[1], zero[3], c, late, *q, d, wide);
    printf("%d %d %s %d %s %s %d %d %g %g\n", copy.a, copy.b, copy.n, copy.in.z[1], name, later, fields, deep, real, twice);
    printf("%s %s %d %c %s %d\n", both[0].n, both[1].n, both[1].in.z[2], around.lead, around.in.n, around.in.b);
    printf("%d %d %d %d %Lg %d %d\n", from_union, one, same, other, pick, added, nested.in.m[0]);
    printf("%d %d\n", from_literal, part);
    printf("%d", kept());
    printf(" %d\n", kept());
    for (int i = 0; i < sizeof z / sizeof *z; i++) { show(__real__ z[i]); show(__imag__ z[i]); puts(""); }
    for (int i = 0; i < 2; i++) printf("%g %g\n", __real__ zf[i], __imag__ zf[i]);
}
