// MMX: eight bytes at a time. All of it is done in SSE's registers, so there's nothing to clear after it.
#ifndef __NPKCEE_MMINTRIN_H
#define __NPKCEE_MMINTRIN_H

#include <emmintrin.h>

typedef int __v2si __attribute__((__vector_size__(8)));
typedef unsigned __v2su __attribute__((__vector_size__(8)));
typedef short __v4hi __attribute__((__vector_size__(8)));
typedef unsigned short __v4hu __attribute__((__vector_size__(8)));
typedef char __v8qi __attribute__((__vector_size__(8)));
typedef signed char __v8qs __attribute__((__vector_size__(8)));
typedef unsigned char __v8qu __attribute__((__vector_size__(8)));

// In the lower half of one of SSE's registers, and back.
#define __npkcee_in(__a) ((__m128i){ ((__m64)(__a))[0], 0 })
#define __npkcee_two(__a, __b) ((__m128i){ ((__m64)(__a))[0], ((__m64)(__b))[0] })
#define __npkcee_out(__a) ((__m64){ ((__v2di)(__m128i)(__a))[0] })

__NPKCEE_SSE void _mm_empty(void) { }
__NPKCEE_SSE __m64 _mm_cvtsi32_si64(int __a) { return (__m64)(__v2si){ __a, 0 }; }
__NPKCEE_SSE int _mm_cvtsi64_si32(__m64 __a) { return ((__v2si)__a)[0]; }
__NPKCEE_SSE __m64 _mm_cvtsi64_m64(long long __a) { return (__m64){ __a }; }
__NPKCEE_SSE long long _mm_cvtm64_si64(__m64 __a) { return __a[0]; }
__NPKCEE_SSE __m64 _mm_setzero_si64(void) { return (__m64){ 0 }; }
__NPKCEE_SSE __m64 _mm_set_pi32(int __b, int __a) { return (__m64)(__v2si){ __a, __b }; }
__NPKCEE_SSE __m64 _mm_set_pi16(short __d, short __c, short __b, short __a) { return (__m64)(__v4hi){ __a, __b, __c, __d }; }
__NPKCEE_SSE __m64 _mm_set_pi8(char __h, char __g, char __f, char __e, char __d, char __c, char __b, char __a) { return (__m64)(__v8qi){ __a, __b, __c, __d, __e, __f, __g, __h }; }
__NPKCEE_SSE __m64 _mm_setr_pi32(int __a, int __b) { return (__m64)(__v2si){ __a, __b }; }
__NPKCEE_SSE __m64 _mm_setr_pi16(short __a, short __b, short __c, short __d) { return (__m64)(__v4hi){ __a, __b, __c, __d }; }
__NPKCEE_SSE __m64 _mm_setr_pi8(char __a, char __b, char __c, char __d, char __e, char __f, char __g, char __h) { return (__m64)(__v8qi){ __a, __b, __c, __d, __e, __f, __g, __h }; }
__NPKCEE_SSE __m64 _mm_set1_pi32(int __a) { return (__m64)(__v2si){ __a, __a }; }
__NPKCEE_SSE __m64 _mm_set1_pi16(short __a) { return (__m64)(__v4hi){ __a, __a, __a, __a }; }
__NPKCEE_SSE __m64 _mm_set1_pi8(char __a) { return (__m64)(__v8qi){ __a, __a, __a, __a, __a, __a, __a, __a }; }

__NPKCEE_SSE __m64 _mm_add_pi8(__m64 __a, __m64 __b) { return (__m64)((__v8qu)__a + (__v8qu)__b); }
__NPKCEE_SSE __m64 _mm_add_pi16(__m64 __a, __m64 __b) { return (__m64)((__v4hu)__a + (__v4hu)__b); }
__NPKCEE_SSE __m64 _mm_add_pi32(__m64 __a, __m64 __b) { return (__m64)((__v2su)__a + (__v2su)__b); }
__NPKCEE_SSE __m64 _mm_add_si64(__m64 __a, __m64 __b) { return (__m64){ (long long)((unsigned long long)__a[0] + (unsigned long long)__b[0]) }; }
__NPKCEE_SSE __m64 _mm_adds_pi8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_adds_epi8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_adds_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_adds_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_adds_pu8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_adds_epu8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_adds_pu16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_adds_epu16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_sub_pi8(__m64 __a, __m64 __b) { return (__m64)((__v8qu)__a - (__v8qu)__b); }
__NPKCEE_SSE __m64 _mm_sub_pi16(__m64 __a, __m64 __b) { return (__m64)((__v4hu)__a - (__v4hu)__b); }
__NPKCEE_SSE __m64 _mm_sub_pi32(__m64 __a, __m64 __b) { return (__m64)((__v2su)__a - (__v2su)__b); }
__NPKCEE_SSE __m64 _mm_sub_si64(__m64 __a, __m64 __b) { return (__m64){ (long long)((unsigned long long)__a[0] - (unsigned long long)__b[0]) }; }
__NPKCEE_SSE __m64 _mm_subs_pi8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_subs_epi8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_subs_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_subs_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_subs_pu8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_subs_epu8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_subs_pu16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_subs_epu16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_mullo_pi16(__m64 __a, __m64 __b) { return (__m64)((__v4hu)__a * (__v4hu)__b); }
__NPKCEE_SSE __m64 _mm_mulhi_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_mulhi_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_mulhi_pu16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_mulhi_epu16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_madd_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_madd_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_avg_pu8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_avg_epu8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_avg_pu16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_avg_epu16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_sad_pu8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_sad_epu8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_max_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_max_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_min_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_min_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_max_pu8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_max_epu8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_min_pu8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_min_epu8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_mul_su32(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_mul_epu32(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_unpacklo_pi8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_unpacklo_epi8(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_unpacklo_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_unpacklo_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_unpacklo_pi32(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_unpacklo_epi32(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_unpackhi_pi8(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_srli_si128(_mm_unpacklo_epi8(__npkcee_in(__a), __npkcee_in(__b)), 8))); }
__NPKCEE_SSE __m64 _mm_unpackhi_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_srli_si128(_mm_unpacklo_epi16(__npkcee_in(__a), __npkcee_in(__b)), 8))); }
__NPKCEE_SSE __m64 _mm_unpackhi_pi32(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_srli_si128(_mm_unpacklo_epi32(__npkcee_in(__a), __npkcee_in(__b)), 8))); }
__NPKCEE_SSE __m64 _mm_packs_pi16(__m64 __a, __m64 __b) { __m128i __w = __npkcee_two(__a, __b); return __npkcee_out(_mm_packs_epi16(__w, __w)); }
__NPKCEE_SSE __m64 _mm_packs_pi32(__m64 __a, __m64 __b) { __m128i __w = __npkcee_two(__a, __b); return __npkcee_out(_mm_packs_epi32(__w, __w)); }
__NPKCEE_SSE __m64 _mm_packs_pu16(__m64 __a, __m64 __b) { __m128i __w = __npkcee_two(__a, __b); return __npkcee_out(_mm_packus_epi16(__w, __w)); }
__NPKCEE_SSE __m64 _mm_and_si64(__m64 __a, __m64 __b) { return (__m64)(__a & __b); }
__NPKCEE_SSE __m64 _mm_or_si64(__m64 __a, __m64 __b) { return (__m64)(__a | __b); }
__NPKCEE_SSE __m64 _mm_xor_si64(__m64 __a, __m64 __b) { return (__m64)(__a ^ __b); }
__NPKCEE_SSE __m64 _mm_andnot_si64(__m64 __a, __m64 __b) { return (__m64)(~__a & __b); }
__NPKCEE_SSE __m64 _mm_cmpeq_pi8(__m64 __a, __m64 __b) { return (__m64)((__v8qs)__a == (__v8qs)__b); }
__NPKCEE_SSE __m64 _mm_cmpgt_pi8(__m64 __a, __m64 __b) { return (__m64)((__v8qs)__a > (__v8qs)__b); }
__NPKCEE_SSE __m64 _mm_cmpeq_pi16(__m64 __a, __m64 __b) { return (__m64)((__v4hi)__a == (__v4hi)__b); }
__NPKCEE_SSE __m64 _mm_cmpgt_pi16(__m64 __a, __m64 __b) { return (__m64)((__v4hi)__a > (__v4hi)__b); }
__NPKCEE_SSE __m64 _mm_cmpeq_pi32(__m64 __a, __m64 __b) { return (__m64)((__v2si)__a == (__v2si)__b); }
__NPKCEE_SSE __m64 _mm_cmpgt_pi32(__m64 __a, __m64 __b) { return (__m64)((__v2si)__a > (__v2si)__b); }
__NPKCEE_SSE __m64 _mm_sll_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_sll_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_slli_pi16(__m64 __a, int __n) { return __npkcee_out(_mm_slli_epi16(__npkcee_in(__a), __n)); }
__NPKCEE_SSE __m64 _mm_sll_pi32(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_sll_epi32(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_slli_pi32(__m64 __a, int __n) { return __npkcee_out(_mm_slli_epi32(__npkcee_in(__a), __n)); }
__NPKCEE_SSE __m64 _mm_sll_si64(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_sll_epi64(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_slli_si64(__m64 __a, int __n) { return __npkcee_out(_mm_slli_epi64(__npkcee_in(__a), __n)); }
__NPKCEE_SSE __m64 _mm_srl_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_srl_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_srli_pi16(__m64 __a, int __n) { return __npkcee_out(_mm_srli_epi16(__npkcee_in(__a), __n)); }
__NPKCEE_SSE __m64 _mm_srl_pi32(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_srl_epi32(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_srli_pi32(__m64 __a, int __n) { return __npkcee_out(_mm_srli_epi32(__npkcee_in(__a), __n)); }
__NPKCEE_SSE __m64 _mm_srl_si64(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_srl_epi64(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_srli_si64(__m64 __a, int __n) { return __npkcee_out(_mm_srli_epi64(__npkcee_in(__a), __n)); }
__NPKCEE_SSE __m64 _mm_sra_pi16(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_sra_epi16(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_srai_pi16(__m64 __a, int __n) { return __npkcee_out(_mm_srai_epi16(__npkcee_in(__a), __n)); }
__NPKCEE_SSE __m64 _mm_sra_pi32(__m64 __a, __m64 __b) { return (__m64)(__npkcee_out(_mm_sra_epi32(__npkcee_in(__a), __npkcee_in(__b)))); }
__NPKCEE_SSE __m64 _mm_srai_pi32(__m64 __a, int __n) { return __npkcee_out(_mm_srai_epi32(__npkcee_in(__a), __n)); }
__NPKCEE_SSE int _mm_movemask_pi8(__m64 __a) { return _mm_movemask_epi8(__npkcee_in(__a)); }
__NPKCEE_SSE int _mm_extract_pi16(__m64 __a, int __n) { return ((__v4hu)__a)[__n & 3]; }
__NPKCEE_SSE __m64 _mm_insert_pi16(__m64 __a, int __b, int __n) { __v4hi __r = (__v4hi)__a; __r[__n & 3] = (short)__b; return (__m64)__r; }
#define _mm_shuffle_pi16(__a, __n) ((__m64)__builtin_shufflevector((__v4hi)(__m64)(__a), (__v4hi){ 0 }, (__n) & 3, (__n) >> 2 & 3, (__n) >> 4 & 3, (__n) >> 6 & 3))
__NPKCEE_SSE void _mm_stream_pi(__m64 *__p, __m64 __a) { _mm_stream_si64((long long *)__p, __a[0]); }

// --- to and from SSE's own --------------------------------------------------------------------------
__NPKCEE_SSE __m64 _mm_movepi64_pi64(__m128i __a) { return __npkcee_out(__a); }
__NPKCEE_SSE __m128i _mm_movpi64_epi64(__m64 __a) { return __npkcee_in(__a); }
__NPKCEE_SSE __m128i _mm_set_epi64(__m64 __b, __m64 __a) { return __npkcee_two(__a, __b); }
__NPKCEE_SSE __m128i _mm_setr_epi64(__m64 __a, __m64 __b) { return __npkcee_two(__a, __b); }
__NPKCEE_SSE __m128i _mm_set1_epi64(__m64 __a) { return __npkcee_two(__a, __a); }
__NPKCEE_SSE __m128 _mm_cvtpi32_ps(__m128 __a, __m64 __b) { return _mm_shuffle_ps(_mm_cvtepi32_ps(__npkcee_in(__b)), __a, _MM_SHUFFLE(3, 2, 1, 0)); }
__NPKCEE_SSE __m128 _mm_cvtpi32x2_ps(__m64 __a, __m64 __b) { return _mm_cvtepi32_ps(__npkcee_two(__a, __b)); }
__NPKCEE_SSE __m128 _mm_cvtpi16_ps(__m64 __a) { __v4hi __s = (__v4hi)__a; return (__m128)(__v4sf){ __s[0], __s[1], __s[2], __s[3] }; }
__NPKCEE_SSE __m128 _mm_cvtpu16_ps(__m64 __a) { __v4hu __s = (__v4hu)__a; return (__m128)(__v4sf){ __s[0], __s[1], __s[2], __s[3] }; }
__NPKCEE_SSE __m64 _mm_cvtps_pi32(__m128 __a) { return __npkcee_out(_mm_cvtps_epi32(__a)); }
__NPKCEE_SSE __m64 _mm_cvttps_pi32(__m128 __a) { return __npkcee_out(_mm_cvttps_epi32(__a)); }
__NPKCEE_SSE __m64 _mm_cvtps_pi16(__m128 __a) { __m128i __w = _mm_cvtps_epi32(__a); return __npkcee_out(_mm_packs_epi32(__w, __w)); }
__NPKCEE_SSE __m128d _mm_cvtpi32_pd(__m64 __a) { return _mm_cvtepi32_pd(__npkcee_in(__a)); }
__NPKCEE_SSE __m64 _mm_cvtpd_pi32(__m128d __a) { return __npkcee_out(_mm_cvtpd_epi32(__a)); }
__NPKCEE_SSE __m64 _mm_cvttpd_pi32(__m128d __a) { return __npkcee_out(_mm_cvttpd_epi32(__a)); }

#define _m_empty _mm_empty
#define _m_from_int _mm_cvtsi32_si64
#define _m_to_int _mm_cvtsi64_si32
#define _m_from_int64 _mm_cvtsi64_m64
#define _m_to_int64 _mm_cvtm64_si64
#define _m_packsswb _mm_packs_pi16
#define _m_packssdw _mm_packs_pi32
#define _m_packuswb _mm_packs_pu16
#define _m_punpckhbw _mm_unpackhi_pi8
#define _m_punpckhwd _mm_unpackhi_pi16
#define _m_punpckhdq _mm_unpackhi_pi32
#define _m_punpcklbw _mm_unpacklo_pi8
#define _m_punpcklwd _mm_unpacklo_pi16
#define _m_punpckldq _mm_unpacklo_pi32
#define _m_paddb _mm_add_pi8
#define _m_paddw _mm_add_pi16
#define _m_paddd _mm_add_pi32
#define _m_psubb _mm_sub_pi8
#define _m_psubw _mm_sub_pi16
#define _m_psubd _mm_sub_pi32
#define _m_pmaddwd _mm_madd_pi16
#define _m_pmulhw _mm_mulhi_pi16
#define _m_pmullw _mm_mullo_pi16
#define _m_pand _mm_and_si64
#define _m_pandn _mm_andnot_si64
#define _m_por _mm_or_si64
#define _m_pxor _mm_xor_si64
#define _m_pextrw _mm_extract_pi16
#define _m_pinsrw _mm_insert_pi16
#define _m_pshufw _mm_shuffle_pi16
#define _m_pmovmskb _mm_movemask_pi8
#define _m_pavgb _mm_avg_pu8
#define _m_psadbw _mm_sad_pu8

#endif
