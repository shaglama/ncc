// Bit-fields: where the bits are, what's read back, and what they're promoted to.
#include <stdio.h>
#include <string.h>
struct a { int x : 3; unsigned y : 5; int z : 1; unsigned : 0; unsigned w : 31; } a; struct b { char c; long l : 40; int i : 20; _Bool b : 1; unsigned char u : 7; } b; struct c { int a : 5; int : 7; int b : 9; short s; int d : 17; } c;
struct d { unsigned long all : 64; unsigned long big : 53; long neg : 11; } d; struct e { char a : 4; int b : 30; char c : 6; } __attribute__((packed)) e; enum colour { RED, GREEN, BLUE = 5 }; struct f { enum colour c : 3; unsigned n : 3; } f; union g { struct { unsigned lo : 4, hi : 4; }; unsigned char all; } g;
#define SAY(v) do { unsigned char t[sizeof v]; memcpy(t, &v, sizeof v); printf(#v " %zu:", sizeof v); for (unsigned i = 0; i < sizeof v; i++) printf(" %02x", t[i]); puts(""); } while (0)
static const struct a fixed_a = { -2, 17, -1, 0x12345678 }; static struct e fixed_e[2] = { { 1, -5, 7 }, { .b = 1 << 28 } };
int main(void)
{
    a.x = 5; a.y = 37; a.z = 1; a.w = ~0u; printf("%d %u %d %u\n", a.x, a.y, a.z, a.w); SAY(a); b.c = 1; b.l = -2; b.i = 0x7ffff; b.b = 6; b.u = 255; printf("%ld %d %d %d\n", (long)b.l, b.i, b.b, b.u); SAY(b);
    c.a = -1; c.b = 255; c.s = -3; c.d = -65536; printf("%d %d %d %d\n", c.a, c.b, c.s, c.d); SAY(c); d.all = ~0ul / 3; d.big = d.all; d.neg = -1000; printf("%lu %lu %ld\n", (long)d.all, (unsigned long)d.big, (long)d.neg); SAY(d);
    e.a = 7; e.b = -123456789; e.c = -9; printf("%d %d %d\n", e.a, e.b, e.c); SAY(e); f.c = BLUE; f.n = 9; printf("%d %d\n", f.c, f.n); g.all = 0xa7; printf("%x %x\n", g.lo, g.hi); g.hi++; printf("%x\n", g.all);
    printf("%d %d %d\n", (a.x = 6), (a.y = 100), (b.b = 3) + 1); printf("%d ", a.x++); printf("%d ", ++a.x); printf("%d\n", --a.y); a.y += 30; printf("%d\n", a.y); a.w <<= 3; printf("%u\n", a.w); a.y -= 40; printf("%d %d\n", a.y, a.y - 40 < 0); a.x |= 1; a.x ^= 7; printf("%d\n", a.x);
    printf("%d %u %d %u\n", fixed_a.x, fixed_a.y, fixed_a.z, fixed_a.w); printf("%d %d %d %d\n", fixed_e[0].a, fixed_e[0].b, fixed_e[0].c, fixed_e[1].b); SAY(fixed_e); struct a copy = a; copy.y = 1; printf("%d %d\n", a.y, copy.y); struct c l = { 1, 2, 3, 4 }; SAY(l); struct a *p = &copy; p->x = -4; p->w = 77; printf("%d %d %d\n", p->x, p->y, p->w); printf("%zu\n", sizeof(+a.y));
}
