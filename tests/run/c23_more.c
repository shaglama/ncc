/* npkcee: -std=c23 */
#include <stdio.h>
static int sum(int n)
{
    long row[n][2] = {};                // C23: all of it is 0
    row[n - 1][1]++;
    long t = 0;
    for (int i = 0; i < n; i++) t = t * 3 + row[i][0] + row[i][1];
    return t;
}
int main(void)
{
    char dirty[400];
    for (int i = 0; i < 400; i++) ((volatile char *)dirty)[i] = i;
    for (int i = 1; i < 9; i++) printf("%d ", sum(i));
    puts("");
}
