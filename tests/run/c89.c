/* npkcee: -w -std=c89 */
/* C89 had no blocks but those in braces: what a condition declares goes on after it. */
#include <stdio.h>
struct S { char c; };
int main(void)
{
    if (sizeof(struct S { int a[5]; }) == 20) printf("%d ", (int)sizeof(struct S));
    printf("%d\n", (int)sizeof(struct S));
    {
        while (sizeof(enum { FIRST = 4, SECOND }) != 4) ;
        printf("%d\n", SECOND);
    }
    return 0;
}
