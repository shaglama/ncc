// The processor's own instructions, as far as ncc has them: SSE and SSE2, and a few that stand alone.
#ifndef __NCC_IMMINTRIN_H
#define __NCC_IMMINTRIN_H

#include <emmintrin.h>

__NCC_SSE unsigned long long __rdtsc(void) { unsigned __a, __d; __asm__ __volatile__("rdtsc" : "=a"(__a), "=d"(__d)); return (unsigned long long)__d << 32 | __a; }
__NCC_SSE unsigned long long _rdtsc(void) { return __rdtsc(); }
__NCC_SSE unsigned long long __rdtscp(unsigned *__p) {
    unsigned __a, __d; __asm__ __volatile__("rdtscp" : "=a"(__a), "=d"(__d), "=c"(*__p)); return (unsigned long long)__d << 32 | __a;
}
__NCC_SSE int __bswapd(int __a) { return (int)__builtin_bswap32((unsigned)__a); }
__NCC_SSE long long __bswapq(long long __a) { return (long long)__builtin_bswap64((unsigned long long)__a); }

#endif
