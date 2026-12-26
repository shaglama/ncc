// SSE3. See xmmintrin.h on how this is written.
#ifndef __NPKCEE_PMMINTRIN_H
#define __NPKCEE_PMMINTRIN_H

#include <emmintrin.h>

__NPKCEE_SSE __m128 _mm_addsub_ps(__m128 __a, __m128 __b) { __asm__("addsubps %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128 _mm_hadd_ps(__m128 __a, __m128 __b) { __asm__("haddps %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128 _mm_hsub_ps(__m128 __a, __m128 __b) { __asm__("hsubps %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128d _mm_addsub_pd(__m128d __a, __m128d __b) { __asm__("addsubpd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128d _mm_hadd_pd(__m128d __a, __m128d __b) { __asm__("haddpd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128d _mm_hsub_pd(__m128d __a, __m128d __b) { __asm__("hsubpd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128 _mm_movehdup_ps(__m128 __a) { return (__m128)__builtin_shufflevector((__v4sf)__a, (__v4sf)__a, 1, 1, 3, 3); }
__NPKCEE_SSE __m128 _mm_moveldup_ps(__m128 __a) { return (__m128)__builtin_shufflevector((__v4sf)__a, (__v4sf)__a, 0, 0, 2, 2); }
__NPKCEE_SSE __m128d _mm_movedup_pd(__m128d __a) { return (__m128d)__builtin_shufflevector((__v2df)__a, (__v2df)__a, 0, 0); }
__NPKCEE_SSE __m128d _mm_loaddup_pd(const double *__p) { return _mm_load1_pd(__p); }
__NPKCEE_SSE __m128i _mm_lddqu_si128(const __m128i *__p) { return _mm_loadu_si128(__p); }

#endif
