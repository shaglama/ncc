/* npkcee: -w */
// C99 makes a block of what an `if` or a loop has in it, and sizeof and typeof work out what they're
// given when its size depends on a variable.
#include <stdio.h>
struct S { char c; };
static int calls;
static int bump(void) { return ++calls; }
static int f8(n, w) int n; int w[n][n]; { return sizeof w[0]; }
float half(float);
float half(x) float x; { return x / 2; }
int mix(char, short, float);
int mix(a, b, c) char a; short b; float c; { return a + b + (int)(c * 10); }
int rest(int, ...);
int rest(a) int a; { return a + 1; }
int main(void)
{
    int n = 3, i = 0;
    if (sizeof(struct S { int a[5]; }) == 20) printf("%d ", (int)sizeof(struct S));
    printf("%d\n", (int)sizeof(struct S));
    while (sizeof(struct S { int a[7]; }) == 28 && i++ < 1) ;
    for (int k = 0; k < 1; k++) printf("%d ", (int)sizeof(struct S { double d; }));
    printf("%d\n", (int)sizeof(struct S));
    int size = sizeof(int[bump()]);
    printf("%d %d\n", size, calls);
    size = sizeof(char[bump()][n++]);
    printf("%d %d %d\n", size, calls, n);
    int row[n][n + 1];
    printf("%d %d\n", (int)sizeof row, (int)sizeof row[i++]);       // a VLA, so i counts
    printf("%d %d\n", i, (int)sizeof(row[i++][0]));                 // an int, so it doesn't
    printf("%d\n", i);
    typeof(i++, row[0]) same = row[0];
    printf("%d %d\n", (int)sizeof same, i);
    int (*p)[n] = (int (*)[i++])same;
    printf("%d %d\n", i, (int)((char *)(p + 1) - (char *)p));
    int a[1];
    int (**pp)[1] = &(typeof(++i, (int (*)[i])a)){ &a };
    printf("%d %d\n", i, *pp == &a);
    --(typeof(++i, (int (*)[i])a)){ &a + 1 };
    printf("%d\n", i);
    int fixed[4], (*pf)[4] = &fixed, (*pv)[n] = 0, (*pi)[] = 0;
    printf("%d %d %d\n", (int)sizeof *(n ? pf : pv), (int)sizeof *(n ? pv : pi), (int)sizeof *(n ? pi : pf));
    printf("%d %g %d %d\n", f8(3, 0), half(3), mix(1, 2, 3.75f), rest(4, 5.0));
}
