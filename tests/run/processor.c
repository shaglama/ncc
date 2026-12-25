// <cpuid.h> and <x86intrin.h>: what every x86-64 processor has.
#include <cpuid.h>
#include <stdio.h>
#include <x86intrin.h>
int main(void)
{
    unsigned a, b, c, d;
    printf("%d %d\n", __get_cpuid(1, &a, &b, &c, &d), (d & bit_SSE2) && (d & bit_SSE) && (d & bit_CMOV));
    printf("%d %d\n", __get_cpuid(0x7fffffff, &a, &b, &c, &d), __get_cpuid_max(0x80000000, 0) > 0x80000000);
    unsigned long long one = __rdtsc(), two = __rdtsc();
    printf("%d %x %llx\n", two > one, __bswapd(0x12345678), __bswapq(0x123456789abcdef0));
    __m128i v = _mm_add_epi32(_mm_set_epi32(4, 3, 2, 1), _mm_set1_epi32(10));
    printf("%d %d\n", _mm_cvtsi128_si32(_mm_srli_si128(v, 12)), _mm_movemask_epi8(_mm_cmpgt_epi32(v, _mm_set1_epi32(12))));
#ifdef __SSE2__
    puts("and it says so");
#endif
}
