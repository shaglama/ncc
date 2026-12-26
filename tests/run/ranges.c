// `[a ... b] = e` works `e` out once, whatever it does besides, and all of them get that.
#include <stdio.h>
struct P { int a, b; };
static int calls;
static int next(void) { return ++calls; }
static struct P pair(void) { calls++; return (struct P){ calls, -calls }; }

int main(void) {
    int c = 0;
    int plain[] = { [0 ... 2] = ++c, [3 ... 4] = next(), ++c };
    for (int i = 0; i < 6; i++) printf("%d ", plain[i]);
    printf("| %d %d\n", c, calls);
    struct P whole[4] = { [0 ... 2] = pair(), [1] = { 7, 8 } };
    for (int i = 0; i < 4; i++) printf("%d,%d ", whole[i].a, whole[i].b);
    printf("| %d\n", calls);
    struct P parts[4] = { [1 ... 3] = { next(), c++ } };
    for (int i = 0; i < 4; i++) printf("%d,%d ", parts[i].a, parts[i].b);
    printf("| %d %d\n", calls, c);
    int deep[2][3] = { [0 ... 1][0 ... 1] = next() };
    for (int i = 0; i < 6; i++) printf("%d ", deep[0][i]);
    printf("| %d\n", calls);
    double *d = (double[4]){ [0 ... 3] = next() };
    printf("%g %g %g %g | %d\n", d[0], d[1], d[2], d[3], calls);
    int first_gone[3] = { [0 ... 2] = next(), [0] = 5 };
    printf("%d %d %d | %d\n", first_gone[0], first_gone[1], first_gone[2], calls);
    return 0;
}
