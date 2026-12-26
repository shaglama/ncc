// Things that real programs do and that npkcee once got wrong.
#define A_HEADER <stddef.h>
#include A_HEADER
#include A_HEADER
#include A_HEADER
#include <stdio.h>
// gnulib's intprops.h: known when the program is compiled.
#define OVER(op, a, b) __builtin_##op##_overflow_p(a, b, (__typeof__((a) + (b)))0)
_Static_assert(OVER(add, __INT_MAX__, 1) && !OVER(add, __INT_MAX__, -1) && OVER(sub, -__INT_MAX__, 2) && !OVER(sub, 5u, 5u) && OVER(sub, 5u, 6u), "sums");
_Static_assert(OVER(mul, __INT_MAX__, 2) && !OVER(mul, 65535, 32768) && OVER(mul, 65536, 32768) && !OVER(mul, -65536, 32768) && OVER(mul, ~0ul, 2ul) && !OVER(mul, ~0ul, 1ul), "products");
_Static_assert(__builtin_add_overflow_p(200, 100, (unsigned char)0) && !__builtin_add_overflow_p(200, 55, (unsigned char)0) && __builtin_mul_overflow_p(~0ul, ~0ul, (__int128)0) && !__builtin_mul_overflow_p(~0ul, ~0ul, (unsigned __int128)0), "of other types");
_Static_assert(__builtin_sub_overflow_p(-__LONG_MAX__ - 1, 1, 0L) && !__builtin_sub_overflow_p(-__LONG_MAX__ - 1, 1, (__int128)0) && __builtin_sub_overflow_p(0, 1, 0ul), "at the ends");
int sizes[OVER(add, __LONG_MAX__, 1L) ? 3 : 4];
int main(void)
{
    __builtin_ia32_pause();
    unsigned long long then = __builtin_ia32_rdtsc();
    __builtin_ia32_mfence(); __builtin_ia32_lfence(); __builtin_ia32_sfence();
    printf("%zu %d\n", sizeof sizes, __builtin_ia32_rdtsc() > then);
    return 0;
}
