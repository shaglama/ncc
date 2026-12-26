/* npkcee: -std=c90 */
/* C90 has no comments that end with the line, so this divides. */
#include <stdio.h>
int main(void) {
    int i = 8 //**/ 2
    ;
    printf("%d\n", i);
    return 0;
}
