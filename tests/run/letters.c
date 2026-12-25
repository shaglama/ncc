/* npkcee: -w -std=gnu17 */
// A name can have letters written as numbers, and is the same name as the one with the letters.
#include <stdio.h>
struct \u00C0 { int \u00C1; long é; };
int \u4e2d\U0001F600 = 5, naïve = 6;
#define \u00fc(x) #x x
static void show_é(void) { printf("%s\n", __func__); }
int main(void)
{
    struct À x = { 1, 2 }, *y = &x;
    y->\U000000C1 += 3;
    printf("%d %ld %d %d\n", x.Á, x.\u00e9, 中😀, na\u00efve);
    printf("%s\n", ü("a"));
    show_\u00e9();
    goto \u00ff;
    printf("not here\n");
ÿ:  return 0;
}
