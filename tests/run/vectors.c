// GNU's vectors: what each operator does, how they're passed, and the three functions that are built in.
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#define V(name, type, size) typedef type name __attribute__((vector_size(size)))
V(v2qi, char, 2); V(v8qi, signed char, 8); V(v1df, double, 8); V(v2si, int, 8); V(v4si, int, 16); V(v1ti, __int128, 16); V(v8si, int, 32); V(v4sf, float, 16); V(v2df, double, 16); V(v4ui, unsigned, 16);
V(v8hi, short, 16); V(v2di, long, 16); V(v16si, int, 64); V(v4df, double, 32); V(v4hi, short, 8); V(v4di, long, 32);
enum { ELEMENTS = 4 }; typedef int counted __attribute__((__vector_size__(ELEMENTS * sizeof(int)))); 
#ifdef __clang__            // which has no ++ for vectors, no __builtin_shuffle, and no vector_size on a pointer or an array
static v4si *through, row[2];
#define UP(v) (v += 1)
#define DOWN(v) (v -= 1)
static v4si pick(v4si a, v4si b, v4si m) { v4si r; for (int i = 0; i < 4; i++) { int k = m[i] & 7; r[i] = k < 4 ? a[k] : b[k - 4]; } return r; }
#define PICK(a, m) pick(a, a, m)
#define PICK2(a, b, m) pick(a, b, m)
#else
static int *through __attribute__((vector_size(16))), row[2] __attribute__((vector_size(16)));
#define UP(v) (v++, v)
#define DOWN(v) (--v)
#define PICK(a, m) __builtin_shuffle(a, m)
#define PICK2(a, b, m) __builtin_shuffle(a, b, m)
#endif
#if defined __GNUC__ && __GNUC__ > 4        // GCC has no casts here. And its (*next())[1] += 5 calls next twice
#define AS_GCC(x) (x)
v2di bytes = { 0x200000001, 0x400000003 }; v4si later[3] = { [2] = { 7 }, [0] = { 6 } };
#else
#define AS_GCC(x)
v2di bytes = (v2di)(v4si){ 1, 2, 3, 4 }; v4si later[3] = { [2] = { 7 }, [0] = (v4si){ 8, 9 }, [0] = { 6 } };
#endif
static v4si plain = { 1, 2, 3 }; static const v4sf two[2] = { { 1.5f, 2 }, 3, 4 }; struct mixed { char c; v4si v; int t; } mixed = { 1, { 4, 5, 6, 7 }, 9 }; struct tight { char c; v4si v; } __attribute__((packed)) tight = { 1, { 2, 3, 4, 5 } };
static void pi(const char *what, v4si a) { printf("%s %d %d %d %d\n", what, a[0], a[1], a[2], a[3]); }
static void pf(const char *what, v4sf a) { printf("%s %g %g %g %g\n", what, a[0], a[1], a[2], a[3]); }
static v4si sum(int n, ...)
{
    va_list l; va_start(l, n); v4si t = { 0 };
    while (n--) { t += va_arg(l, v4si); t[n & 3] += va_arg(l, int); v8si w = va_arg(l, v8si); t[0] += w[7]; v2si h = va_arg(l, v2si); t[1] += h[1]; v2qi c = va_arg(l, v2qi); t[2] += c[1]; v1df d = va_arg(l, v1df); t[3] += d[0]; }
    va_end(l); return t;
}
static v16si large(v16si a, v4df b) { a[15] = b[3]; return a * 2; }
static struct mixed changed(struct mixed m) { m.v = -m.v; return m; }
static int calls; static v4si *next(void) { calls++; return &plain; }
int main(void)
{
    v4si a = { 1, -2, 3, 4 }, b = { 10, 20, 30, 0x7fffffff }; v4sf f = { 1.5f, -2, 3.25f, 1e9f }; v4ui u = { 1, 2, 0xffffffffu, 4 }; int k = 2;
    pi("+", a + b); pi("-", a - b); pi("*", a * b); pi("/", b / a); pi("%", b % a); pi("&", a & b); pi("|", a | b); pi("^", a ^ b); pi("<<", a << k); pi(">>", a >> 1); pi("n>>", b >> (v4si){ 1, 2, 3, 4 }); pi("1<<", 1 << (v4si){ 1, 2, 3, 4 });
    pi("neg", -a); pi("not", ~a); pi("plus", +a); pi("<", a < b); pi("==", a == 3); pi("u<", (v4si)(u < 3)); pi("u>>", (v4si)(u >> 1)); pi("u/", (v4si)(u / 2)); pi("f<", f < 2); pi("f!=", f != f);
    pf("f+", f + 1); pf("f*", f * 2.0); pf("f/", f / f); pf("-f", -f); pf("to float", __builtin_convertvector(a, v4sf)); pi("to int", __builtin_convertvector(f, v4si)); pf("the same bytes", (v4sf)(a + 0x3f800000));
    v4di wide = __builtin_convertvector(u, v4di); v4hi thin = __builtin_convertvector(b, v4hi); printf("%ld %d %d\n", wide[2], thin[3], (int)__builtin_convertvector((v2df){ -1.5, 7e9 }, v2di)[0]);
    v8hi h = { 1, 2, 3, 4, 5, 6, 7, -8 }; h[2] = 77; h[k]++; UP(h); DOWN(h); h <<= 1; h += h; for (int i = 0; i < 8; i++) printf("%d ", h[i]); puts("");
    pi("shuffle", PICK2(a, b, ((v4si){ 0, 5, 7, -1 }))); v4si m = { 3, 2, 9, 0 }; pi("by one", PICK(a, m)); pi("of two", PICK2(a, b, m)); pi("vector", __builtin_shufflevector(a, b, 7, 6, 1, 0)); v2si half = __builtin_shufflevector(a, a, 1, -1); printf("%d %zu\n", half[0], sizeof half);
    printf("%d %d %ld %ld\n", (a + b)[1], plain[2], (long)(v2si){ 1, 2 }, (long)((v2si)5l)[0]); pf("second", two[1]); pi("member", mixed.v); printf("%d %zu %zu %zu\n", mixed.t, sizeof mixed, __alignof__(v8si), sizeof(v16si)); printf("%lx %lx\n", bytes[0], bytes[1]);
    pi("va_arg", sum(2, a, 5, (v8si){ 1 }, (v2si){ 1, 2 }, (v2qi){ 3, 4 }, (v1df){ 5 }, b, 6, (v8si){ 0, 0, 0, 0, 0, 0, 0, 1000 }, (v2si){ 1, 2 }, (v2qi){ 3, 4 }, (v1df){ 5 }));
    v16si l = large((v16si){ 1, 2, 3 }, (v4df){ 0, 0, 0, 21 }); printf("%d %d\n", l[2], l[15]); pi("in a struct", changed(mixed).v); tight.v += tight.v; pi("packed", tight.v); pi("later", later[0]); pi("chosen", k ? a : b);
    int *e = (int *)&a; e[1] = 55; pi("one of them", a); through = &b; (*through)[0] = 1; through[0][1] = 2; pi("pointer", *through); row[1] = b; pi("row", row[1]); (*next())[1] += 5; (*next())[1] = 11; AS_GCC(calls = 2); pi("once", plain); printf("%d\n", calls);
    v2df d = { 1, 2 }; d = d * 3 + 0.5; printf("%g %g\n", d[0], d[1]); v1ti big = { 1 }; big <<= 100; printf("%lx\n", (long)(big[0] >> 64)); counted c = { 1 }; c = c + 1; pi("counted", c); v8qi q = { 100 }; q = q + q; printf("%d\n", q[0]);
    __asm__("paddd %1, %0" : "+x"(a) : "x"(b)); pi("asm", a); __asm__("paddd %1, %0" : "+x"(a) : "m"(b)); pi("asm", a); volatile v4si v = a; v += 1; pi("volatile", v); v4si *_Atomic p = &a; pi("atomic pointer", *p); __typeof__(a < b) t = a < b; pi("typeof", t);
    printf("%d %d %d\n", _Generic(u < u, v4si: 1, default: 2), _Generic(f > f, v4si: 1, default: 2), _Generic(a[0], int: 1, default: 2)); return 0;
}
