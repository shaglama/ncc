// SSE4.1 and SSE4.2. See xmmintrin.h on how this is written.
#ifndef __NPKCEE_SMMINTRIN_H
#define __NPKCEE_SMMINTRIN_H

#include <tmmintrin.h>

#include <popcntintrin.h>

__NPKCEE_SSE __m128i _mm_cmpeq_epi64(__m128i __a, __m128i __b) { __asm__("pcmpeqq %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_min_epi8(__m128i __a, __m128i __b) { __asm__("pminsb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_max_epi8(__m128i __a, __m128i __b) { __asm__("pmaxsb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_min_epu16(__m128i __a, __m128i __b) { __asm__("pminuw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_max_epu16(__m128i __a, __m128i __b) { __asm__("pmaxuw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_min_epi32(__m128i __a, __m128i __b) { __asm__("pminsd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_max_epi32(__m128i __a, __m128i __b) { __asm__("pmaxsd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_min_epu32(__m128i __a, __m128i __b) { __asm__("pminud %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_max_epu32(__m128i __a, __m128i __b) { __asm__("pmaxud %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_mullo_epi32(__m128i __a, __m128i __b) { __asm__("pmulld %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_mul_epi32(__m128i __a, __m128i __b) { __asm__("pmuldq %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_packus_epi32(__m128i __a, __m128i __b) { __asm__("packusdw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_minpos_epu16(__m128i __a) { __m128i __r; __asm__("phminposuw %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepi8_epi16(__m128i __a) { __m128i __r; __asm__("pmovsxbw %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepi8_epi32(__m128i __a) { __m128i __r; __asm__("pmovsxbd %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepi8_epi64(__m128i __a) { __m128i __r; __asm__("pmovsxbq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepi16_epi32(__m128i __a) { __m128i __r; __asm__("pmovsxwd %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepi16_epi64(__m128i __a) { __m128i __r; __asm__("pmovsxwq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepi32_epi64(__m128i __a) { __m128i __r; __asm__("pmovsxdq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepu8_epi16(__m128i __a) { __m128i __r; __asm__("pmovzxbw %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepu8_epi32(__m128i __a) { __m128i __r; __asm__("pmovzxbd %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepu8_epi64(__m128i __a) { __m128i __r; __asm__("pmovzxbq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepu16_epi32(__m128i __a) { __m128i __r; __asm__("pmovzxwd %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepu16_epi64(__m128i __a) { __m128i __r; __asm__("pmovzxwq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtepu32_epi64(__m128i __a) { __m128i __r; __asm__("pmovzxdq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }

// Which one, for each element: what the highest bit of the mask's says.
__NPKCEE_SSE __m128i _mm_blendv_epi8(__m128i __a, __m128i __b, __m128i __m) { __m = (__m128i)((__v16qs)__m < 0); return __a & ~__m | __b & __m; }
__NPKCEE_SSE __m128 _mm_blendv_ps(__m128 __a, __m128 __b, __m128 __m) { __v4si __w = (__v4si)__m < 0; return (__m128)((__v4si)__a & ~__w | (__v4si)__b & __w); }
__NPKCEE_SSE __m128d _mm_blendv_pd(__m128d __a, __m128d __b, __m128d __m) { __v2di __w = (__v2di)__m < 0; return (__m128d)((__v2di)__a & ~__w | (__v2di)__b & __w); }
#define _mm_blend_epi16(__a, __b, __n) (__extension__({ __m128i __r = (__a); __asm__("pblendw %2, %1, %0" : "+x"(__r) : "x"((__m128i)(__b)), "i"(__n)); __r; }))
#define _mm_blend_ps(__a, __b, __n) (__extension__({ __m128 __r = (__a); __asm__("blendps %2, %1, %0" : "+x"(__r) : "x"((__m128)(__b)), "i"(__n)); __r; }))
#define _mm_blend_pd(__a, __b, __n) (__extension__({ __m128d __r = (__a); __asm__("blendpd %2, %1, %0" : "+x"(__r) : "x"((__m128d)(__b)), "i"(__n)); __r; }))
#define _mm_dp_ps(__a, __b, __n) (__extension__({ __m128 __r = (__a); __asm__("dpps %2, %1, %0" : "+x"(__r) : "x"((__m128)(__b)), "i"(__n)); __r; }))
#define _mm_dp_pd(__a, __b, __n) (__extension__({ __m128d __r = (__a); __asm__("dppd %2, %1, %0" : "+x"(__r) : "x"((__m128d)(__b)), "i"(__n)); __r; }))
#define _mm_insert_ps(__a, __b, __n) (__extension__({ __m128 __r = (__a); __asm__("insertps %2, %1, %0" : "+x"(__r) : "x"((__m128)(__b)), "i"(__n)); __r; }))
#define _mm_mpsadbw_epu8(__a, __b, __n) (__extension__({ __m128i __r = (__a); __asm__("mpsadbw %2, %1, %0" : "+x"(__r) : "x"((__m128i)(__b)), "i"(__n)); __r; }))

__NPKCEE_SSE int _mm_extract_epi8(__m128i __a, int __n) { return ((__v16qu)__a)[__n & 15]; }
__NPKCEE_SSE int _mm_extract_epi32(__m128i __a, int __n) { return ((__v4si)__a)[__n & 3]; }
__NPKCEE_SSE long long _mm_extract_epi64(__m128i __a, int __n) { return ((__v2di)__a)[__n & 1]; }
__NPKCEE_SSE int _mm_extract_ps(__m128 __a, int __n) { return ((__v4si)__a)[__n & 3]; }
__NPKCEE_SSE __m128i _mm_insert_epi8(__m128i __a, int __b, int __n) { __v16qi __r = (__v16qi)__a; __r[__n & 15] = (char)__b; return (__m128i)__r; }
__NPKCEE_SSE __m128i _mm_insert_epi32(__m128i __a, int __b, int __n) { __v4si __r = (__v4si)__a; __r[__n & 3] = __b; return (__m128i)__r; }
__NPKCEE_SSE __m128i _mm_insert_epi64(__m128i __a, long long __b, int __n) { __v2di __r = (__v2di)__a; __r[__n & 1] = __b; return (__m128i)__r; }
#define _MM_EXTRACT_FLOAT(__to, __a, __n) ((__to) = ((__v4sf)(__m128)(__a))[(__n) & 3])
#define _MM_MK_INSERTPS_NDX(__from, __to, __zeros) ((__from) << 6 | (__to) << 4 | (__zeros))
#define _MM_PICK_OUT_PS(__a, __n) _mm_insert_ps(_mm_setzero_ps(), (__a), _MM_MK_INSERTPS_NDX((__n), 0, 14))
__NPKCEE_SSE __m128i _mm_stream_load_si128(__m128i *__p) { __m128i __r; __asm__("movntdqa %1, %0" : "=x"(__r) : "m"(*__p)); return __r; }

__NPKCEE_SSE int _mm_testz_si128(__m128i __a, __m128i __b) { unsigned char __r; __asm__("ptest %2, %1; sete %0" : "=q"(__r) : "x"(__a), "x"(__b) : "cc"); return __r; }
__NPKCEE_SSE int _mm_testc_si128(__m128i __a, __m128i __b) { unsigned char __r; __asm__("ptest %2, %1; setc %0" : "=q"(__r) : "x"(__a), "x"(__b) : "cc"); return __r; }
__NPKCEE_SSE int _mm_testnzc_si128(__m128i __a, __m128i __b) { unsigned char __r; __asm__("ptest %2, %1; seta %0" : "=q"(__r) : "x"(__a), "x"(__b) : "cc"); return __r; }
#define _mm_test_all_zeros(__a, __b) _mm_testz_si128((__a), (__b))
#define _mm_test_mix_ones_zeros(__a, __b) _mm_testnzc_si128((__a), (__b))
__NPKCEE_SSE int _mm_test_all_ones(__m128i __a) { return _mm_testc_si128(__a, (__m128i){ -1, -1 }); }

// --- to whole numbers ---------------------------------------------------------------------------
#define _MM_FROUND_TO_NEAREST_INT 0
#define _MM_FROUND_TO_NEG_INF 1
#define _MM_FROUND_TO_POS_INF 2
#define _MM_FROUND_TO_ZERO 3
#define _MM_FROUND_CUR_DIRECTION 4
#define _MM_FROUND_RAISE_EXC 0
#define _MM_FROUND_NO_EXC 8
#define _MM_FROUND_NINT 0
#define _MM_FROUND_FLOOR 1
#define _MM_FROUND_CEIL 2
#define _MM_FROUND_TRUNC 3
#define _MM_FROUND_RINT 4
#define _MM_FROUND_NEARBYINT 12
#define _mm_round_ps(__a, __n) (__extension__({ __m128 __r; __asm__("roundps %2, %1, %0" : "=x"(__r) : "x"((__m128)(__a)), "i"(__n)); __r; }))
#define _mm_round_pd(__a, __n) (__extension__({ __m128d __r; __asm__("roundpd %2, %1, %0" : "=x"(__r) : "x"((__m128d)(__a)), "i"(__n)); __r; }))
#define _mm_round_ss(__a, __b, __n) (__extension__({ __m128 __r = (__a); __asm__("roundss %2, %1, %0" : "+x"(__r) : "x"((__m128)(__b)), "i"(__n)); __r; }))
#define _mm_round_sd(__a, __b, __n) (__extension__({ __m128d __r = (__a); __asm__("roundsd %2, %1, %0" : "+x"(__r) : "x"((__m128d)(__b)), "i"(__n)); __r; }))
__NPKCEE_SSE __m128 _mm_ceil_ps(__m128 __a) { return _mm_round_ps(__a, 2); }
__NPKCEE_SSE __m128d _mm_ceil_pd(__m128d __a) { return _mm_round_pd(__a, 2); }
__NPKCEE_SSE __m128 _mm_ceil_ss(__m128 __a, __m128 __b) { return _mm_round_ss(__a, __b, 2); }
__NPKCEE_SSE __m128d _mm_ceil_sd(__m128d __a, __m128d __b) { return _mm_round_sd(__a, __b, 2); }
__NPKCEE_SSE __m128 _mm_floor_ps(__m128 __a) { return _mm_round_ps(__a, 1); }
__NPKCEE_SSE __m128d _mm_floor_pd(__m128d __a) { return _mm_round_pd(__a, 1); }
__NPKCEE_SSE __m128 _mm_floor_ss(__m128 __a, __m128 __b) { return _mm_round_ss(__a, __b, 1); }
__NPKCEE_SSE __m128d _mm_floor_sd(__m128d __a, __m128d __b) { return _mm_round_sd(__a, __b, 1); }

// --- SSE4.2 -------------------------------------------------------------------------------------
__NPKCEE_SSE __m128i _mm_cmpgt_epi64(__m128i __a, __m128i __b) { __asm__("pcmpgtq %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE unsigned _mm_crc32_u8(unsigned __c, unsigned char __v) { __asm__("crc32b %1, %0" : "+r"(__c) : "qm"(__v)); return __c; }
__NPKCEE_SSE unsigned _mm_crc32_u16(unsigned __c, unsigned short __v) { __asm__("crc32w %1, %0" : "+r"(__c) : "r"(__v)); return __c; }
__NPKCEE_SSE unsigned _mm_crc32_u32(unsigned __c, unsigned __v) { __asm__("crc32l %1, %0" : "+r"(__c) : "r"(__v)); return __c; }
__NPKCEE_SSE unsigned long long _mm_crc32_u64(unsigned long long __c, unsigned long long __v) { __asm__("crc32q %1, %0" : "+r"(__c) : "r"(__v)); return __c; }

// Text: what's compared, how, and what's told of it.
#define _SIDD_UBYTE_OPS 0
#define _SIDD_UWORD_OPS 1
#define _SIDD_SBYTE_OPS 2
#define _SIDD_SWORD_OPS 3
#define _SIDD_CMP_EQUAL_ANY 0
#define _SIDD_CMP_RANGES 4
#define _SIDD_CMP_EQUAL_EACH 8
#define _SIDD_CMP_EQUAL_ORDERED 12
#define _SIDD_POSITIVE_POLARITY 0
#define _SIDD_NEGATIVE_POLARITY 16
#define _SIDD_MASKED_POSITIVE_POLARITY 32
#define _SIDD_MASKED_NEGATIVE_POLARITY 48
#define _SIDD_LEAST_SIGNIFICANT 0
#define _SIDD_MOST_SIGNIFICANT 64
#define _SIDD_BIT_MASK 0
#define _SIDD_UNIT_MASK 64
#define __npkcee_text(__a, __b, __n, __cc) (__extension__({ int __i; unsigned char __r; \
    __asm__("pcmpistri %4, %3, %2; set" __cc " %1" : "=c"(__i), "=q"(__r) : "x"((__m128i)(__a)), "x"((__m128i)(__b)), "i"(__n) : "cc"); (int)__r; }))
#define __npkcee_sized(__a, __la, __b, __lb, __n, __cc) (__extension__({ int __i; unsigned char __r; \
    __asm__("pcmpestri %4, %3, %2; set" __cc " %1" : "=c"(__i), "=q"(__r) : "x"((__m128i)(__a)), "x"((__m128i)(__b)), "i"(__n), "a"((int)(__la)), "d"((int)(__lb)) : "cc"); (int)__r; }))
#define _mm_cmpistri(__a, __b, __n) (__extension__({ int __i; __asm__("pcmpistri %3, %2, %1" : "=c"(__i) : "x"((__m128i)(__a)), "x"((__m128i)(__b)), "i"(__n) : "cc"); __i; }))
#define _mm_cmpestri(__a, __la, __b, __lb, __n) (__extension__({ int __i; \
    __asm__("pcmpestri %3, %2, %1" : "=c"(__i) : "x"((__m128i)(__a)), "x"((__m128i)(__b)), "i"(__n), "a"((int)(__la)), "d"((int)(__lb)) : "cc"); __i; }))
#define _mm_cmpistrm(__a, __b, __n) (__extension__({ __m128i __r; \
    __asm__("pcmpistrm %3, %2, %1; movdqa %%xmm0, %0" : "=x"(__r) : "x"((__m128i)(__a)), "x"((__m128i)(__b)), "i"(__n) : "cc", "xmm0"); __r; }))
#define _mm_cmpestrm(__a, __la, __b, __lb, __n) (__extension__({ __m128i __r; \
    __asm__("pcmpestrm %3, %2, %1; movdqa %%xmm0, %0" : "=x"(__r) : "x"((__m128i)(__a)), "x"((__m128i)(__b)), "i"(__n), "a"((int)(__la)), "d"((int)(__lb)) : "cc", "xmm0"); __r; }))
#define _mm_cmpistra(__a, __b, __n) __npkcee_text(__a, __b, __n, "a")
#define _mm_cmpestra(__a, __la, __b, __lb, __n) __npkcee_sized(__a, __la, __b, __lb, __n, "a")
#define _mm_cmpistrc(__a, __b, __n) __npkcee_text(__a, __b, __n, "c")
#define _mm_cmpestrc(__a, __la, __b, __lb, __n) __npkcee_sized(__a, __la, __b, __lb, __n, "c")
#define _mm_cmpistro(__a, __b, __n) __npkcee_text(__a, __b, __n, "o")
#define _mm_cmpestro(__a, __la, __b, __lb, __n) __npkcee_sized(__a, __la, __b, __lb, __n, "o")
#define _mm_cmpistrs(__a, __b, __n) __npkcee_text(__a, __b, __n, "s")
#define _mm_cmpestrs(__a, __la, __b, __lb, __n) __npkcee_sized(__a, __la, __b, __lb, __n, "s")
#define _mm_cmpistrz(__a, __b, __n) __npkcee_text(__a, __b, __n, "z")
#define _mm_cmpestrz(__a, __la, __b, __lb, __n) __npkcee_sized(__a, __la, __b, __lb, __n, "z")

#endif
