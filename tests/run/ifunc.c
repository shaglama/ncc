// A function that another one chooses while the program is loading.
#include <stdio.h>
#if __has_attribute(ifunc) && __has_attribute(no_stack_protector)
enum { KNOWN = 1 };
#endif
typedef int binary(int, int);
static int calls;
static int slow(int a, int b) { calls++; return a * 10 + b; }
static int quick(int a, int b) { calls++; return a * 10 + b + 1000; }
static binary *choose(void) { return quick; }
static binary *choose_slow(void) { return slow; }
int join(int, int) __attribute__((ifunc("choose")));
static int inner(int, int) __attribute__((__ifunc__("choose_slow")));
extern int join(int a, int b);
__attribute__((no_stack_protector)) static int bare(char *p) { char room[32]; int i; for (i = 0; p[i]; i++) room[i] = p[i]; return room[i - 1]; }
int main(void) {
    binary *p = join;
    printf("%d %d %d", join(1, 2), p(3, 4), inner(5, 6));
    printf(" %d\n", calls);
    printf("%d %d %c\n", p == join, KNOWN, bare("abc"));
    return 0;
}
