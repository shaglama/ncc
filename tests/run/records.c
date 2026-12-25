// Structs and unions: where members are, copying them whole, and passing them about.
#include <stdio.h>
#include <stddef.h>
#include <string.h>
struct a { char c; short s; int i; long l; char d; }; struct b { char c; struct a a; double d; char e[3]; }; union u { int i; float f; unsigned char c[8]; struct { short lo, hi; }; };
struct packed { char c; int i; short s; } __attribute__((packed)); struct al { char c; _Alignas(16) char d; }; struct flex { int n; char data[]; }; struct empty { };
struct anon { int x; union { int y; float z; }; struct { int p, q; } in; struct { int r; union { long s; char t; }; }; }; struct self { struct self *me; int (*f)(struct self); };
#pragma pack(push, 2)
struct pp { char c; long l; }; 
#pragma pack(pop)
struct small { char a, b, c; }; struct pair { long a; double b; }; struct large { int v[10]; };
static struct small mk3(int n) { return (struct small){ n, n + 1, n + 2 }; } static struct pair mkp(long a, double b) { struct pair p = { a, b }; return p; } static struct large mkl(int n) { struct large l; for (int i = 0; i < 10; i++) l.v[i] = n + i; return l; }
static int eat(struct small s, struct pair p, struct large l, struct empty e) { s.a++; l.v[3] = 0; return s.a + s.b + s.c + p.a + (int)p.b + l.v[3] + l.v[9]; } static int self_f(struct self s) { return s.me != 0; }
#define AT(t, m) printf(#t "." #m " %zu, ", offsetof(struct t, m))
#define SIZE(t) printf(#t " %zu %zu\n", sizeof(t), _Alignof(t))
int main(void)
{
    AT(a, s); AT(a, i); AT(a, l); AT(a, d); AT(b, a); AT(b, a.d); AT(b, d); AT(b, e[2]); AT(packed, i); AT(packed, s); AT(al, d); AT(flex, data); AT(anon, z); AT(anon, in.q); AT(anon, t); AT(pp, l); puts("");
    SIZE(struct a); SIZE(struct b); SIZE(union u); SIZE(struct packed); SIZE(struct al); SIZE(struct flex); SIZE(struct empty); SIZE(struct anon); SIZE(struct pp); SIZE(struct small); SIZE(struct large);
    struct a x = { 1, 2, 3, 4, 5 }, y = x, z; z = y = x; y.i = 99; printf("%d %d %d %ld %d\n", z.c, z.s, z.i, z.l, y.i); struct b n = { 1, { 2, 3, 4, 5, 6 }, 7.5, "ab" }, *pn = &n; printf("%d %d %g %s\n", n.a.i, pn->a.d, pn->d, pn->e); pn->a = x; printf("%d %d\n", n.a.i, (&n.a)->s);
    union u v; v.f = 1; printf("%#x %d %d %d\n", v.i, v.lo, v.hi, v.c[3]); v.c[0] = 5; printf("%#x\n", v.i); struct anon an = { 1, { 2 }, { 3, 4 }, { 5, { 6 } } }; printf("%d %d %d %d %ld %d\n", an.x, an.y, an.in.q, an.r, an.s, an.t); an.z = 0; printf("%d\n", an.y);
    struct small s3 = mk3(5); struct pair p = mkp(10, 2.5); struct large l = mkl(100); struct empty e; printf("%d %d %d %ld %g %d %d\n", s3.a, s3.b, s3.c, p.a, p.b, l.v[0], l.v[9]); printf("%d %d %d\n", eat(s3, p, l, e), s3.a, l.v[3]);
    printf("%d %g %d\n", mk3(1).c, mkp(1, 3.25).b, mkl(7).v[4]); printf("%d %d\n", (x.i > 2 ? x : y).i, (0, y).i); struct self me = { &me, self_f }; printf("%d %d\n", me.f(me), me.me->me->f(*me.me));
    struct { struct flex f; char room[8]; } fl; fl.f.n = 3; strcpy(fl.f.data, "abc"); printf("%s %zu\n", fl.f.data, sizeof(struct flex)); struct packed pk = { 1, 0x12345678, -2 }; pk.i++; printf("%#x %d\n", pk.i, pk.s); struct packed ps[3] = { { 1, 2, 3 }, { 4, 5, 6 } }; ps[2] = ps[1]; printf("%d %d %zu\n", ps[2].i, ps[1].s, sizeof ps);
    struct pp q = { 1, -5 }; printf("%ld\n", q.l); struct large ls[2]; ls[0] = l; ls[1] = ls[0]; ls[1].v[2]++; printf("%d %d\n", ls[0].v[2], ls[1].v[2]); int i = 1; ls[i].v[i + 1] = i; printf("%d\n", ls[1].v[2]); struct a arr[2] = { x, { .i = 8 } }; printf("%d %d %ld\n", arr[0].i, arr[1].i, arr[1].l);
    struct tag { int a; } t1 = { 1 }; { struct tag { double b; } t2 = { 2.5 }; printf("%zu %g\n", sizeof t2, t2.b); } printf("%zu %d\n", sizeof(struct tag), t1.a); volatile struct small vs = { 1, 2, 3 }; vs.b = 7; struct small got = vs; printf("%d\n", got.b); const struct pair cp = mkp(3, 4); printf("%ld\n", cp.a);
}
