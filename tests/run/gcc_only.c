// What GCC has and Clang hasn't: __builtin_add_overflow_p and its like, and 8 bytes of a string's size.
#include <stdio.h>
int main(void)
{
    volatile int i = 200;
    printf("%d %d\n", __builtin_add_overflow_p(i, 100, (unsigned char)0), __builtin_add_overflow_p(i, 55, (unsigned char)0));
    printf("%d %d\n", __builtin_mul_overflow_p(i, 1 << 30, 0), __builtin_sub_overflow_p(i, 201, 0u));
}
