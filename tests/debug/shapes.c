// Types of all kinds, and names that hide others, for gdb to print. There are few typedefs:
// npkcee doesn't tell a debugger their names, but where a type has no other.
#include <stdatomic.h>
#include <stdio.h>
#include "shapes.h"

struct List { struct List *next, **back; const struct Unknown *who; };
typedef enum { LOW, HIGH = 0x7fffffff } Level;
enum { BIT = 1u << 31 };
typedef struct { union { struct { short lo, hi; }; int both; }; Level level; } Mix;
struct Deep { struct Inner { char c; struct { long l; } in[2]; } inner[3]; int (*call)(struct Deep *, int, ...); };
struct Bits { unsigned long a : 40; unsigned long b : 20; signed char c : 3; _Bool d : 1; int : 5; int e : 31; };
struct Tail { int n; char data[]; };
struct __attribute__((packed)) Tight { char c; int i; double d; };
union Num { float f; double d; long double ld; unsigned char raw[16]; };

struct List loop = { &loop, 0, 0 };
Mix mix = { { { 3, 4 } }, HIGH };
struct Deep deep = { { { 'a', { { 1 }, { 2 } } }, { 'b', { { 3 }, { 4 } } } }, 0 };
struct Bits bits = { 1ul << 39, 77, -2, 1, -5 };
struct Tight tight = { 'x', 9, 0.25 };
union Num num = { .d = 0.5 };
int rows[2][4] = { { 1, 2 }, { 3 } };
volatile int moving = 5;
_Atomic long shared = 6;
int *restrict lone;
const int fixed_row[4] = { 7, 8, 9, 10 };
void (*handler)(int);
unsigned long long big = 18446744073709551615ull;
signed char sc = -4;
static const double third = 1.0 / 3;
extern int elsewhere;
int elsewhere = 12;
struct Tail *tail;
int four __attribute__((vector_size(16))) = { 1, -2, 3 }; _Complex double turn = 1 - 2i;

static int hiding(int x) {
    int r = x;
    {
        int x = 10;
        r += x;
        {
            static int still = 100;
            long r2 = still;
            r += r2;
        }
        r += x;
    }
    return r + x;
}

static int jumping(int n) {
    int t = 0;
again:
    if (n == 0) goto out;
    t += n;
    n--;
    goto again;
out:
    return t;
}

static Mix give(struct Deep d, Mix m, int row[4], double *out) {
    *out = d.inner[1].in[0].l;
    m.lo += row[1];
    return m;
}

int main(void) {
    double got = 0;
    Mix m = give(deep, mix, rows[0], &got);
    int h = hiding(1);
    int j = jumping(3);
    int k = from_header(5);
    do {
        k--;
    } while (k > 14);
    printf("%d %d %d %d %g %d\n", m.lo, h, j, k, got, third > 0 && lone == 0 && bits.d);
    return 0;
}
