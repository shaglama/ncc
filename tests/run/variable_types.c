/* npkcee: -std=gnu17 */
// Types whose size is worked out when the program gets there: in which order, and in functions' types.
#include <stdio.h>
#include <stdlib.h>
static char tmp[200];
static int data[4][6];
static int (*rows(void))[6] { return data; }
static int first(int n, int (*a(void))[n]) { return a()[2][1] + (int)sizeof *a(); }
static int at(int n, int (*(*f)(void))[n], int i, int j) { return (*f())[j] + f()[i][j]; }
static int before(int n, char (*x)[sizeof(*(++n, (char (*)[n])&tmp))]) { return (int)sizeof *x + n; }
static int inside(int n, char (*x)[sizeof(*(char (*)[++n])&tmp)]) { return (int)sizeof *x + n; }

int main(void) {
    for (int i = 0; i < 24; i++) data[0][i] = i;
    int m = 6, n = 1;
    int (*(*local)(void))[m] = rows;
    int (*(*many[m])(void))[m]; many[3] = rows;
    printf("%d %d %d %d %d\n", first(6, rows), at(6, rows, 1, 2), local()[3][m - 1], many[3]()[1][0], (int)sizeof *local());
    printf("%d %d\n", before(1, (void *)tmp), inside(1, (void *)tmp));
    int a = (++n, sizeof(char[n]));
    char *p = (char *)((++n, (char (*)[n])tmp) + 1);
    printf("%d %d %d\n", a, n, (int)(p - tmp));
    printf("%d ", (int)sizeof(*(++n, (char (*)[n])tmp)));
    int c = n > 100 && sizeof(char[++n]);
    printf("%d %d %d\n", c, n, n > 100 ? 1 : (int)sizeof(char[n]));
    printf("%d\n", (int)sizeof(*({ n = 7; (char (*)[n])tmp; })));
    return 0;
}
