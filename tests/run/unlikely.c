/* npkcee: -std=gnu17 */
// What GCC's own compile-only tests found, made into programs that run.
#include <stdio.h>
#include <string.h>
struct large { int a, b, c, d; double e; } s1 = { 1, 2, 3, 4, 5.5 }, s2 = { 6, 7, 8, 9, 10.5 };
struct large pick();
struct large twice(a, b)
    int a, b;
{
    return pick(s1, a, b, s2);
}
struct large pick(x, i, j, y)
    struct large x, y;
    int i, j;
{
    return i < j ? x : y;
}
typedef union { int *i; char *c; const void *v; } any_of __attribute__((transparent_union));
int measure(any_of);
int measure(const void *v) { return v ? *(const char *)v : -1; }
#define GO(n) case n: case n + 1: case n + 2: case n + 3:
static int cases(int x)
{
    switch (x) {
    GO(0) GO(4) GO(8) default: GO(12) return x + 100;
        if (x)
    GO(20) x++;
        else
    GO(30) x--;
        return x;
    }
}
int main(void)
{
    printf("%d %g\n", twice(1, 2).b, twice(2, 1).e);
    printf("%d %d\n", measure("A"), measure((int[]){ 66 }));
    printf("%d %d %d %d\n", cases(5), cases(99), cases(21), cases(31));
    int n = 5;
    int row[n + 1] __attribute__((aligned(32)));
    memset(row, 1, sizeof row);
    printf("%zu %d\n", sizeof row, (int)((unsigned long)row % 32));
    return 0;
}
