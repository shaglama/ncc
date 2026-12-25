// Typedefs' names, wherever a type can have one.
#include <stdint.h>
#include <stddef.h>
typedef unsigned char byte;
typedef const byte cbyte;
typedef byte block[16];
typedef struct { int x, y; } point;
typedef struct node { struct node *next; point at; cbyte *text; } node, *nodes;
typedef int (*compare)(const point *, nodes, byte, block);
typedef enum { RED, GREEN } color;
typedef compare table[3];
typedef struct node *restrict only;
typedef union { float f; uint32_t bits; } both;
typedef double grid[2][3];
typedef point path[];

struct uses {
    uint8_t small;
    block first, more[2];
    volatile byte moving;
    compare how;
    byte *const *deep;
    color c : 4;
    both b;
    byte (*to_block)[16];
    int (*plain)(int);
};

typedef int simple(int);
static int twice(int x) { return 2 * x; }
static int through(simple f, simple *g) { return f(1) + g(2); }      // calls
static int less(const point *a, nodes n, byte b, block k) { return a->x + n->at.y + b + k[1]; }
extern int64_t total;
int64_t total = 7;
static const point origin = { 1, 2 };
grid g = { { 1, 2, 3 }, { 4, 5, 6 } };
path way = { { 1, 2 }, { 3, 4 }, { 5, 6 } };
table all = { less };

static size_t work(uint16_t n, cbyte *t, byte list[], compare f, const grid m, only o, color hue)
{
    typedef long mine;
    mine here = n;
    const mine *p = &here;
    block k = { 1, 2 };
    uint8_t row[n];
    row[0] = 5;
    node one = { 0, { 3, 4 }, t };
    struct uses u = { 1, { 2 }, { { 3 } }, 4, f, 0, GREEN, { 1.5f }, &k };
    here += f(&origin, &one, list[0], k) + (int)m[1][1] + (o != 0) + hue + row[0] + (long)u.b.f + (int)*p;
    return here;                                        // stop
}
int main(void)
{
    byte list[4] = { 9 };
    return work(3, (cbyte *)"abc", list, less, g, 0, RED) + total + way[1].x + through(twice, twice) + (all[0] == less) == 0;
}
