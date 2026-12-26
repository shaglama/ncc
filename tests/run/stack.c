// Room on the stack that's given back by hand.
#include <math.h>
#include <stdio.h>
#include <string.h>
static int fill(int n) {
    void *top = __builtin_stack_save();
    char *p = __builtin_alloca(n);
    memset(p, n & 127, n);
    int last = p[n - 1];
    __builtin_stack_restore(top);
    return last;
}
static int many(void) {
    int sum = 0;
    // 3 GB altogether, which there's no room for at once.
    for (int i = 0; i < 3000; i++) {
        void *top = __builtin_stack_save();
        volatile char *p = __builtin_alloca(1 << 20);
        p[i] = 1;
        sum += p[i];
        __builtin_stack_restore(top);
    }
    return sum;
}
static __attribute__((noinline)) int place(void) { return __builtin_extract_return_addr(__builtin_return_address(0)) == __builtin_frob_return_addr(__builtin_return_address(0)); }
int main(void) {
    volatile long double x = 2.75L;
    long double whole;
    long double rest = __builtin_modfl(x, &whole);
    printf("%d %d %d %.2Lf %.2Lf\n", fill(100), many(), place(), rest, whole);
    return 0;
}
