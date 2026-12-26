// SSSE3. See xmmintrin.h on how this is written. What works in MMX's registers isn't here.
#ifndef __NPKCEE_TMMINTRIN_H
#define __NPKCEE_TMMINTRIN_H

#include <pmmintrin.h>

__NPKCEE_SSE __m128i _mm_hadd_epi16(__m128i __a, __m128i __b) { __asm__("phaddw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_hadd_epi32(__m128i __a, __m128i __b) { __asm__("phaddd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_hadds_epi16(__m128i __a, __m128i __b) { __asm__("phaddsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_hsub_epi16(__m128i __a, __m128i __b) { __asm__("phsubw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_hsub_epi32(__m128i __a, __m128i __b) { __asm__("phsubd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_hsubs_epi16(__m128i __a, __m128i __b) { __asm__("phsubsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_maddubs_epi16(__m128i __a, __m128i __b) { __asm__("pmaddubsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_mulhrs_epi16(__m128i __a, __m128i __b) { __asm__("pmulhrsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_shuffle_epi8(__m128i __a, __m128i __b) { __asm__("pshufb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_sign_epi8(__m128i __a, __m128i __b) { __asm__("psignb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_sign_epi16(__m128i __a, __m128i __b) { __asm__("psignw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_sign_epi32(__m128i __a, __m128i __b) { __asm__("psignd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_abs_epi8(__m128i __a) { __m128i __r; __asm__("pabsb %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_abs_epi16(__m128i __a) { __m128i __r; __asm__("pabsw %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_abs_epi32(__m128i __a) { __m128i __r; __asm__("pabsd %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
#define _mm_alignr_epi8(__a, __b, __n) (__extension__({ __m128i __r = (__a); __asm__("palignr %2, %1, %0" : "+x"(__r) : "x"((__m128i)(__b)), "i"(__n)); __r; }))

#endif
