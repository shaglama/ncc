#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
typedef struct { int x, y; } Point;
enum Colour { RED, GREEN = 5, BLUE = -3 };
struct Node { int v; struct Node *next; unsigned a:3, b:5; int :0; int c:9; Point p; union { float f; int i; } u; };
static struct Node head = { 1, 0, 2, 3, 4, { 5, 6 }, { 1.5f } };
int counter = 7;
const char *const word = "hello";
static int total(struct Node *n, int depth) {
    int sum = 0;
    for (int i = 0; i < depth; i++) {
        int twice = n->v * 2;
        sum += twice;
    }
    return sum;
}
static double many(int n, ...) {
    va_list ap;
    double s = 0;
    va_start(ap, n);
    while (n-- > 0)
        s += va_arg(ap, double);
    va_end(ap);
    return s;
}
int grid(int n) {
    int a[n][3];
    static int calls;
    calls++;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < 3; j++)
            a[i][j] = i * j;
    return a[n - 1][2];
}
int main(int argc, char **argv) {
    enum Colour c = BLUE;
    int table[2][3] = { { 1, 2, 3 }, { 4, 5, 6 } };
    Point p = { 3, 4 };
    int (*f)(int) = grid;
    long double ld = 2.5L;
    _Bool yes = 1;
    unsigned char uc = 'A';
    switch (argc) {
    case 1:
        counter++;
        break;
    default:
        counter--;
    }
    printf("%d %g %d %d\n", total(&head, 3), many(2, 1.5, 2.5), f(4), c);
    return p.x + table[1][2] + (int)ld + yes + uc - 77;
}
