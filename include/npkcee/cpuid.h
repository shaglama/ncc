// What the processor says of itself: the CPUID instruction.
#ifndef __NPKCEE_CPUID_H
#define __NPKCEE_CPUID_H

#define __cpuid(__leaf, __a, __b, __c, __d) \
    __asm__ __volatile__("cpuid" : "=a"(__a), "=b"(__b), "=c"(__c), "=d"(__d) : "0"(__leaf))
#define __cpuid_count(__leaf, __part, __a, __b, __c, __d) \
    __asm__ __volatile__("cpuid" : "=a"(__a), "=b"(__b), "=c"(__c), "=d"(__d) : "0"(__leaf), "2"(__part))

// Some of the bits of leaf 1, in ecx and in edx, and of leaf 7, in ebx.
#define bit_SSE3 (1 << 0)
#define bit_PCLMUL (1 << 1)
#define bit_SSSE3 (1 << 9)
#define bit_FMA (1 << 12)
#define bit_SSE4_1 (1 << 19)
#define bit_SSE4_2 (1 << 20)
#define bit_MOVBE (1 << 22)
#define bit_POPCNT (1 << 23)
#define bit_AES (1 << 25)
#define bit_OSXSAVE (1 << 27)
#define bit_AVX (1 << 28)
#define bit_F16C (1 << 29)
#define bit_RDRND (1 << 30)
#define bit_CMOV (1 << 15)
#define bit_MMX (1 << 23)
#define bit_SSE (1 << 25)
#define bit_SSE2 (1 << 26)
#define bit_BMI (1 << 3)
#define bit_AVX2 (1 << 5)
#define bit_BMI2 (1 << 8)
#define bit_ERMS (1 << 9)
#define bit_AVX512F (1 << 16)
#define bit_SHA (1 << 29)

// The largest leaf there is, from `__from` on: 0, or 0x80000000.
static __inline__ __attribute__((__unused__)) unsigned int __get_cpuid_max(unsigned int __from, unsigned int *__maker) {
    unsigned int __a, __b, __c, __d;
    __cpuid(__from, __a, __b, __c, __d);
    if (__maker) *__maker = __b;
    return __a;
}
// 1, or 0 when there's no such leaf.
static __inline__ __attribute__((__unused__)) int __get_cpuid_count(unsigned int __leaf, unsigned int __part, unsigned int *__a, unsigned int *__b, unsigned int *__c, unsigned int *__d) {
    unsigned int __most = __get_cpuid_max(__leaf & 0x80000000, 0);
    if (__most == 0 || __most < __leaf) return 0;
    __cpuid_count(__leaf, __part, *__a, *__b, *__c, *__d);
    return 1;
}
static __inline__ __attribute__((__unused__)) int __get_cpuid(unsigned int __leaf, unsigned int *__a, unsigned int *__b, unsigned int *__c, unsigned int *__d) {
    return __get_cpuid_count(__leaf, 0, __a, __b, __c, __d);
}

#endif
