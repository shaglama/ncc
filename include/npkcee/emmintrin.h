// SSE2: two doubles, or 16 bytes of integers, at a time. See xmmintrin.h on how this is written.
#ifndef __NPKCEE_EMMINTRIN_H
#define __NPKCEE_EMMINTRIN_H

#include <xmmintrin.h>

typedef double __m128d __attribute__((__vector_size__(16), __may_alias__));
typedef long long __m128i __attribute__((__vector_size__(16), __may_alias__));
typedef double __v2df __attribute__((__vector_size__(16)));
typedef long long __v2di __attribute__((__vector_size__(16)));
typedef unsigned long long __v2du __attribute__((__vector_size__(16)));
typedef unsigned int __v4su __attribute__((__vector_size__(16)));
typedef short __v8hi __attribute__((__vector_size__(16)));
typedef unsigned short __v8hu __attribute__((__vector_size__(16)));
typedef char __v16qi __attribute__((__vector_size__(16)));
typedef signed char __v16qs __attribute__((__vector_size__(16)));
typedef unsigned char __v16qu __attribute__((__vector_size__(16)));
struct __npkcee_m128d_u { __m128d __v; } __attribute__((__packed__, __may_alias__));
struct __npkcee_m128i_u { __m128i __v; } __attribute__((__packed__, __may_alias__));
struct __npkcee_f64_u { double __v; } __attribute__((__packed__, __may_alias__));
struct __npkcee_i32_u { int __v; } __attribute__((__packed__, __may_alias__));
struct __npkcee_i16_u { short __v; } __attribute__((__packed__, __may_alias__));

#define _MM_SHUFFLE2(__b, __a) ((__b) << 1 | (__a))

// --- doubles: arithmetic ---------------------------------------------------------------------------
__NPKCEE_SSE __m128d _mm_add_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a + (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_add_sd(__m128d __a, __m128d __b) { __a[0] = __a[0] + __b[0]; return __a; }
__NPKCEE_SSE __m128d _mm_sub_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a - (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_sub_sd(__m128d __a, __m128d __b) { __a[0] = __a[0] - __b[0]; return __a; }
__NPKCEE_SSE __m128d _mm_mul_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a * (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_mul_sd(__m128d __a, __m128d __b) { __a[0] = __a[0] * __b[0]; return __a; }
__NPKCEE_SSE __m128d _mm_div_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a / (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_div_sd(__m128d __a, __m128d __b) { __a[0] = __a[0] / __b[0]; return __a; }
__NPKCEE_SSE __m128d _mm_sqrt_pd(__m128d __a) { __m128d __r; __asm__("sqrtpd %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128d _mm_sqrt_sd(__m128d __a, __m128d __b) { __asm__("sqrtsd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128d _mm_min_pd(__m128d __a, __m128d __b) { __asm__("minpd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128d _mm_min_sd(__m128d __a, __m128d __b) { __asm__("minsd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128d _mm_max_pd(__m128d __a, __m128d __b) { __asm__("maxpd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128d _mm_max_sd(__m128d __a, __m128d __b) { __asm__("maxsd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }

// --- doubles: bits -----------------------------------------------------------------------------------
__NPKCEE_SSE __m128d _mm_and_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2di)__a & (__v2di)__b); }
__NPKCEE_SSE __m128d _mm_andnot_pd(__m128d __a, __m128d __b) { return (__m128d)(~(__v2di)__a & (__v2di)__b); }
__NPKCEE_SSE __m128d _mm_or_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2di)__a | (__v2di)__b); }
__NPKCEE_SSE __m128d _mm_xor_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2di)__a ^ (__v2di)__b); }

// --- comparisons: all of an element's bits, or none ----------------------------------------------------
__NPKCEE_SSE __m128d _mm_cmpeq_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a == (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_cmpeq_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = ((__v2df)__a == (__v2df)__b)[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmplt_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a < (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_cmplt_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = ((__v2df)__a < (__v2df)__b)[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmple_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a <= (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_cmple_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = ((__v2df)__a <= (__v2df)__b)[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpgt_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a > (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_cmpgt_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = ((__v2df)__a > (__v2df)__b)[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpge_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a >= (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_cmpge_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = ((__v2df)__a >= (__v2df)__b)[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpneq_pd(__m128d __a, __m128d __b) { return (__m128d)((__v2df)__a != (__v2df)__b); }
__NPKCEE_SSE __m128d _mm_cmpneq_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = ((__v2df)__a != (__v2df)__b)[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpnlt_pd(__m128d __a, __m128d __b) { return (__m128d)(~((__v2df)__a < (__v2df)__b)); }
__NPKCEE_SSE __m128d _mm_cmpnlt_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = (~((__v2df)__a < (__v2df)__b))[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpnle_pd(__m128d __a, __m128d __b) { return (__m128d)(~((__v2df)__a <= (__v2df)__b)); }
__NPKCEE_SSE __m128d _mm_cmpnle_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = (~((__v2df)__a <= (__v2df)__b))[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpngt_pd(__m128d __a, __m128d __b) { return (__m128d)(~((__v2df)__a > (__v2df)__b)); }
__NPKCEE_SSE __m128d _mm_cmpngt_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = (~((__v2df)__a > (__v2df)__b))[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpnge_pd(__m128d __a, __m128d __b) { return (__m128d)(~((__v2df)__a >= (__v2df)__b)); }
__NPKCEE_SSE __m128d _mm_cmpnge_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = (~((__v2df)__a >= (__v2df)__b))[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpord_pd(__m128d __a, __m128d __b) { return (__m128d)(((__v2df)__a == (__v2df)__a) & ((__v2df)__b == (__v2df)__b)); }
__NPKCEE_SSE __m128d _mm_cmpord_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = (((__v2df)__a == (__v2df)__a) & ((__v2df)__b == (__v2df)__b))[0]; return (__m128d)__r; }
__NPKCEE_SSE __m128d _mm_cmpunord_pd(__m128d __a, __m128d __b) { return (__m128d)(((__v2df)__a != (__v2df)__a) | ((__v2df)__b != (__v2df)__b)); }
__NPKCEE_SSE __m128d _mm_cmpunord_sd(__m128d __a, __m128d __b) { __v2di __r = (__v2di)__a; __r[0] = (((__v2df)__a != (__v2df)__a) | ((__v2df)__b != (__v2df)__b))[0]; return (__m128d)__r; }
__NPKCEE_SSE int _mm_comieq_sd(__m128d __a, __m128d __b) { return __a[0] == __b[0]; }
__NPKCEE_SSE int _mm_comilt_sd(__m128d __a, __m128d __b) { return __a[0] < __b[0]; }
__NPKCEE_SSE int _mm_comile_sd(__m128d __a, __m128d __b) { return __a[0] <= __b[0]; }
__NPKCEE_SSE int _mm_comigt_sd(__m128d __a, __m128d __b) { return __a[0] > __b[0]; }
__NPKCEE_SSE int _mm_comige_sd(__m128d __a, __m128d __b) { return __a[0] >= __b[0]; }
__NPKCEE_SSE int _mm_comineq_sd(__m128d __a, __m128d __b) { return __a[0] != __b[0]; }
__NPKCEE_SSE int _mm_ucomieq_sd(__m128d __a, __m128d __b) { return __a[0] == __b[0]; }
__NPKCEE_SSE int _mm_ucomilt_sd(__m128d __a, __m128d __b) { return __a[0] < __b[0]; }
__NPKCEE_SSE int _mm_ucomile_sd(__m128d __a, __m128d __b) { return __a[0] <= __b[0]; }
__NPKCEE_SSE int _mm_ucomigt_sd(__m128d __a, __m128d __b) { return __a[0] > __b[0]; }
__NPKCEE_SSE int _mm_ucomige_sd(__m128d __a, __m128d __b) { return __a[0] >= __b[0]; }
__NPKCEE_SSE int _mm_ucomineq_sd(__m128d __a, __m128d __b) { return __a[0] != __b[0]; }

// --- doubles: from nothing, and from memory --------------------------------------------------------------
__NPKCEE_SSE __m128d _mm_setzero_pd(void) { return (__m128d){ 0 }; }
__NPKCEE_SSE __m128d _mm_undefined_pd(void) { __m128d __r = { 0 }; return __r; }
__NPKCEE_SSE __m128d _mm_set_sd(double __a) { return (__m128d){ __a, 0 }; }
__NPKCEE_SSE __m128d _mm_set1_pd(double __a) { return (__m128d){ __a, __a }; }
__NPKCEE_SSE __m128d _mm_set_pd1(double __a) { return (__m128d){ __a, __a }; }
__NPKCEE_SSE __m128d _mm_set_pd(double __b, double __a) { return (__m128d){ __a, __b }; }
__NPKCEE_SSE __m128d _mm_setr_pd(double __a, double __b) { return (__m128d){ __a, __b }; }
__NPKCEE_SSE __m128d _mm_load_sd(const double *__p) { return (__m128d){ ((const struct __npkcee_f64_u *)__p)->__v, 0 }; }
__NPKCEE_SSE __m128d _mm_load1_pd(const double *__p) { return _mm_set1_pd(((const struct __npkcee_f64_u *)__p)->__v); }
__NPKCEE_SSE __m128d _mm_load_pd1(const double *__p) { return _mm_set1_pd(((const struct __npkcee_f64_u *)__p)->__v); }
__NPKCEE_SSE __m128d _mm_load_pd(const double *__p) { return *(const __m128d *)__p; }
__NPKCEE_SSE __m128d _mm_loadu_pd(const double *__p) { return ((const struct __npkcee_m128d_u *)__p)->__v; }
__NPKCEE_SSE __m128d _mm_loadr_pd(const double *__p) { __m128d __a = *(const __m128d *)__p; return __builtin_shufflevector(__a, __a, 1, 0); }
__NPKCEE_SSE __m128d _mm_loadl_pd(__m128d __a, const double *__p) { __a[0] = ((const struct __npkcee_f64_u *)__p)->__v; return __a; }
__NPKCEE_SSE __m128d _mm_loadh_pd(__m128d __a, const double *__p) { __a[1] = ((const struct __npkcee_f64_u *)__p)->__v; return __a; }

// --- doubles: to memory -------------------------------------------------------------------------------------
__NPKCEE_SSE void _mm_store_sd(double *__p, __m128d __a) { ((struct __npkcee_f64_u *)__p)->__v = __a[0]; }
__NPKCEE_SSE void _mm_storel_pd(double *__p, __m128d __a) { ((struct __npkcee_f64_u *)__p)->__v = __a[0]; }
__NPKCEE_SSE void _mm_storeh_pd(double *__p, __m128d __a) { ((struct __npkcee_f64_u *)__p)->__v = __a[1]; }
__NPKCEE_SSE void _mm_store_pd(double *__p, __m128d __a) { *(__m128d *)__p = __a; }
__NPKCEE_SSE void _mm_storeu_pd(double *__p, __m128d __a) { ((struct __npkcee_m128d_u *)__p)->__v = __a; }
__NPKCEE_SSE void _mm_store1_pd(double *__p, __m128d __a) { *(__m128d *)__p = __builtin_shufflevector(__a, __a, 0, 0); }
__NPKCEE_SSE void _mm_store_pd1(double *__p, __m128d __a) { *(__m128d *)__p = __builtin_shufflevector(__a, __a, 0, 0); }
__NPKCEE_SSE void _mm_storer_pd(double *__p, __m128d __a) { *(__m128d *)__p = __builtin_shufflevector(__a, __a, 1, 0); }
__NPKCEE_SSE void _mm_stream_pd(double *__p, __m128d __a) { __asm__("movntpd %1, %0" : "=m"(*(__m128d *)__p) : "x"(__a)); }

// --- doubles: moving elements about ----------------------------------------------------------------------------
__NPKCEE_SSE __m128d _mm_move_sd(__m128d __a, __m128d __b) { __a[0] = __b[0]; return __a; }
__NPKCEE_SSE __m128d _mm_unpackhi_pd(__m128d __a, __m128d __b) { return __builtin_shufflevector(__a, __b, 1, 3); }
__NPKCEE_SSE __m128d _mm_unpacklo_pd(__m128d __a, __m128d __b) { return __builtin_shufflevector(__a, __b, 0, 2); }
__NPKCEE_SSE int _mm_movemask_pd(__m128d __a) { int __r; __asm__("movmskpd %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
#define _mm_shuffle_pd(__a, __b, __n) __builtin_shufflevector((__m128d)(__a), (__m128d)(__b), (__n) & 1, ((__n) >> 1 & 1) + 2)

// --- from one kind to another ---------------------------------------------------------------------------------------
__NPKCEE_SSE __m128d _mm_castps_pd(__m128 __a) { return (__m128d)__a; }
__NPKCEE_SSE __m128i _mm_castps_si128(__m128 __a) { return (__m128i)__a; }
__NPKCEE_SSE __m128 _mm_castpd_ps(__m128d __a) { return (__m128)__a; }
__NPKCEE_SSE __m128i _mm_castpd_si128(__m128d __a) { return (__m128i)__a; }
__NPKCEE_SSE __m128 _mm_castsi128_ps(__m128i __a) { return (__m128)__a; }
__NPKCEE_SSE __m128d _mm_castsi128_pd(__m128i __a) { return (__m128d)__a; }
__NPKCEE_SSE __m128 _mm_cvtepi32_ps(__m128i __a) { return (__m128)__builtin_convertvector((__v4si)__a, __v4sf); }
__NPKCEE_SSE __m128d _mm_cvtepi32_pd(__m128i __a) { return (__m128d){ ((__v4si)__a)[0], ((__v4si)__a)[1] }; }
__NPKCEE_SSE __m128d _mm_cvtps_pd(__m128 __a) { return (__m128d){ __a[0], __a[1] }; }
__NPKCEE_SSE __m128 _mm_cvtpd_ps(__m128d __a) { return (__m128){ (float)__a[0], (float)__a[1], 0, 0 }; }
__NPKCEE_SSE __m128i _mm_cvtps_epi32(__m128 __a) { __m128i __r; __asm__("cvtps2dq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvttps_epi32(__m128 __a) { __m128i __r; __asm__("cvttps2dq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvtpd_epi32(__m128d __a) { __m128i __r; __asm__("cvtpd2dq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128i _mm_cvttpd_epi32(__m128d __a) { __m128i __r; __asm__("cvttpd2dq %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE int _mm_cvtsd_si32(__m128d __a) { int __r; __asm__("cvtsd2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE int _mm_cvttsd_si32(__m128d __a) { int __r; __asm__("cvttsd2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvtsd_si64(__m128d __a) { long long __r; __asm__("cvtsd2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvtsd_si64x(__m128d __a) { long long __r; __asm__("cvtsd2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvttsd_si64(__m128d __a) { long long __r; __asm__("cvttsd2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvttsd_si64x(__m128d __a) { long long __r; __asm__("cvttsd2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_cvtsd_ss(__m128 __a, __m128d __b) { __a[0] = (float)__b[0]; return __a; }
__NPKCEE_SSE __m128d _mm_cvtss_sd(__m128d __a, __m128 __b) { __a[0] = __b[0]; return __a; }
__NPKCEE_SSE __m128d _mm_cvtsi32_sd(__m128d __a, int __b) { __a[0] = __b; return __a; }
__NPKCEE_SSE __m128d _mm_cvtsi64_sd(__m128d __a, long long __b) { __a[0] = (double)__b; return __a; }
__NPKCEE_SSE __m128d _mm_cvtsi64x_sd(__m128d __a, long long __b) { __a[0] = (double)__b; return __a; }
__NPKCEE_SSE double _mm_cvtsd_f64(__m128d __a) { return __a[0]; }
__NPKCEE_SSE int _mm_cvtsi128_si32(__m128i __a) { return ((__v4si)__a)[0]; }
__NPKCEE_SSE long long _mm_cvtsi128_si64(__m128i __a) { return __a[0]; }
__NPKCEE_SSE long long _mm_cvtsi128_si64x(__m128i __a) { return __a[0]; }
__NPKCEE_SSE __m128i _mm_cvtsi32_si128(int __a) { return (__m128i)(__v4si){ __a, 0, 0, 0 }; }
__NPKCEE_SSE __m128i _mm_cvtsi64_si128(long long __a) { return (__m128i){ __a, 0 }; }
__NPKCEE_SSE __m128i _mm_cvtsi64x_si128(long long __a) { return (__m128i){ __a, 0 }; }

// --- integers: from nothing, and from memory ------------------------------------------------------------------------
__NPKCEE_SSE __m128i _mm_setzero_si128(void) { return (__m128i){ 0 }; }
__NPKCEE_SSE __m128i _mm_undefined_si128(void) { __m128i __r = { 0 }; return __r; }
__NPKCEE_SSE __m128i _mm_set_epi8(char __p, char __o, char __n, char __m, char __l, char __k, char __j, char __i, char __h, char __g, char __f, char __e, char __d, char __c, char __b, char __a) { return (__m128i)(__v16qi){ __a, __b, __c, __d, __e, __f, __g, __h, __i, __j, __k, __l, __m, __n, __o, __p }; }
__NPKCEE_SSE __m128i _mm_setr_epi8(char __a, char __b, char __c, char __d, char __e, char __f, char __g, char __h, char __i, char __j, char __k, char __l, char __m, char __n, char __o, char __p) { return (__m128i)(__v16qi){ __a, __b, __c, __d, __e, __f, __g, __h, __i, __j, __k, __l, __m, __n, __o, __p }; }
__NPKCEE_SSE __m128i _mm_set1_epi8(char __a) { return (__m128i)(__v16qi){ __a, __a, __a, __a, __a, __a, __a, __a, __a, __a, __a, __a, __a, __a, __a, __a }; }
__NPKCEE_SSE __m128i _mm_set_epi16(short __h, short __g, short __f, short __e, short __d, short __c, short __b, short __a) { return (__m128i)(__v8hi){ __a, __b, __c, __d, __e, __f, __g, __h }; }
__NPKCEE_SSE __m128i _mm_setr_epi16(short __a, short __b, short __c, short __d, short __e, short __f, short __g, short __h) { return (__m128i)(__v8hi){ __a, __b, __c, __d, __e, __f, __g, __h }; }
__NPKCEE_SSE __m128i _mm_set1_epi16(short __a) { return (__m128i)(__v8hi){ __a, __a, __a, __a, __a, __a, __a, __a }; }
__NPKCEE_SSE __m128i _mm_set_epi32(int __d, int __c, int __b, int __a) { return (__m128i)(__v4si){ __a, __b, __c, __d }; }
__NPKCEE_SSE __m128i _mm_setr_epi32(int __a, int __b, int __c, int __d) { return (__m128i)(__v4si){ __a, __b, __c, __d }; }
__NPKCEE_SSE __m128i _mm_set1_epi32(int __a) { return (__m128i)(__v4si){ __a, __a, __a, __a }; }
__NPKCEE_SSE __m128i _mm_set_epi64x(long long __b, long long __a) { return (__m128i){ __a, __b }; }
__NPKCEE_SSE __m128i _mm_set1_epi64x(long long __a) { return (__m128i){ __a, __a }; }
__NPKCEE_SSE __m128i _mm_load_si128(const __m128i *__p) { return *__p; }
__NPKCEE_SSE __m128i _mm_loadu_si128(const __m128i *__p) { return ((const struct __npkcee_m128i_u *)__p)->__v; }
__NPKCEE_SSE __m128i _mm_loadl_epi64(const __m128i *__p) { return (__m128i){ ((const struct __npkcee_m64_u *)__p)->__v, 0 }; }
__NPKCEE_SSE __m128i _mm_loadu_si64(const void *__p) { return (__m128i){ ((const struct __npkcee_m64_u *)__p)->__v, 0 }; }
__NPKCEE_SSE __m128i _mm_loadu_si32(const void *__p) { return _mm_cvtsi32_si128(((const struct __npkcee_i32_u *)__p)->__v); }
__NPKCEE_SSE __m128i _mm_loadu_si16(const void *__p) { return (__m128i)(__v8hi){ ((const struct __npkcee_i16_u *)__p)->__v }; }

// --- integers: to memory ------------------------------------------------------------------------------------------------
__NPKCEE_SSE void _mm_store_si128(__m128i *__p, __m128i __a) { *__p = __a; }
__NPKCEE_SSE void _mm_storeu_si128(__m128i *__p, __m128i __a) { ((struct __npkcee_m128i_u *)__p)->__v = __a; }
__NPKCEE_SSE void _mm_storel_epi64(__m128i *__p, __m128i __a) { ((struct __npkcee_m64_u *)__p)->__v = __a[0]; }
__NPKCEE_SSE void _mm_storeu_si64(void *__p, __m128i __a) { ((struct __npkcee_m64_u *)__p)->__v = __a[0]; }
__NPKCEE_SSE void _mm_storeu_si32(void *__p, __m128i __a) { ((struct __npkcee_i32_u *)__p)->__v = ((__v4si)__a)[0]; }
__NPKCEE_SSE void _mm_storeu_si16(void *__p, __m128i __a) { ((struct __npkcee_i16_u *)__p)->__v = ((__v8hi)__a)[0]; }
__NPKCEE_SSE void _mm_stream_si128(__m128i *__p, __m128i __a) { __asm__("movntdq %1, %0" : "=m"(*__p) : "x"(__a)); }
__NPKCEE_SSE void _mm_stream_si32(int *__p, int __a) { __asm__("movnti %1, %0" : "=m"(*__p) : "r"(__a)); }
__NPKCEE_SSE void _mm_stream_si64(long long *__p, long long __a) { __asm__("movnti %1, %0" : "=m"(*__p) : "r"(__a)); }
__NPKCEE_SSE void _mm_maskmoveu_si128(__m128i __a, __m128i __b, char *__p) { __asm__("maskmovdqu %1, %0" : : "x"(__a), "x"(__b), "D"(__p) : "memory"); }

// --- integers: arithmetic, which wraps ----------------------------------------------------------------------------------------
__NPKCEE_SSE __m128i _mm_add_epi8(__m128i __a, __m128i __b) { return (__m128i)((__v16qu)__a + (__v16qu)__b); }
__NPKCEE_SSE __m128i _mm_sub_epi8(__m128i __a, __m128i __b) { return (__m128i)((__v16qu)__a - (__v16qu)__b); }
__NPKCEE_SSE __m128i _mm_add_epi16(__m128i __a, __m128i __b) { return (__m128i)((__v8hu)__a + (__v8hu)__b); }
__NPKCEE_SSE __m128i _mm_sub_epi16(__m128i __a, __m128i __b) { return (__m128i)((__v8hu)__a - (__v8hu)__b); }
__NPKCEE_SSE __m128i _mm_add_epi32(__m128i __a, __m128i __b) { return (__m128i)((__v4su)__a + (__v4su)__b); }
__NPKCEE_SSE __m128i _mm_sub_epi32(__m128i __a, __m128i __b) { return (__m128i)((__v4su)__a - (__v4su)__b); }
__NPKCEE_SSE __m128i _mm_add_epi64(__m128i __a, __m128i __b) { return (__m128i)((__v2du)__a + (__v2du)__b); }
__NPKCEE_SSE __m128i _mm_sub_epi64(__m128i __a, __m128i __b) { return (__m128i)((__v2du)__a - (__v2du)__b); }
__NPKCEE_SSE __m128i _mm_mullo_epi16(__m128i __a, __m128i __b) { return (__m128i)((__v8hu)__a * (__v8hu)__b); }
__NPKCEE_SSE __m128i _mm_mul_epu32(__m128i __a, __m128i __b) { return (__m128i)(((__v2du)__a & 0xffffffff) * ((__v2du)__b & 0xffffffff)); }

// These hold on to the largest or smallest there is, or keep one half.
__NPKCEE_SSE __m128i _mm_adds_epi8(__m128i __a, __m128i __b) { __asm__("paddsb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_adds_epi16(__m128i __a, __m128i __b) { __asm__("paddsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_adds_epu8(__m128i __a, __m128i __b) { __asm__("paddusb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_adds_epu16(__m128i __a, __m128i __b) { __asm__("paddusw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_subs_epi8(__m128i __a, __m128i __b) { __asm__("psubsb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_subs_epi16(__m128i __a, __m128i __b) { __asm__("psubsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_subs_epu8(__m128i __a, __m128i __b) { __asm__("psubusb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_subs_epu16(__m128i __a, __m128i __b) { __asm__("psubusw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_mulhi_epi16(__m128i __a, __m128i __b) { __asm__("pmulhw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_mulhi_epu16(__m128i __a, __m128i __b) { __asm__("pmulhuw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_madd_epi16(__m128i __a, __m128i __b) { __asm__("pmaddwd %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_avg_epu8(__m128i __a, __m128i __b) { __asm__("pavgb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_avg_epu16(__m128i __a, __m128i __b) { __asm__("pavgw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_sad_epu8(__m128i __a, __m128i __b) { __asm__("psadbw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_min_epi16(__m128i __a, __m128i __b) { __asm__("pminsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_max_epi16(__m128i __a, __m128i __b) { __asm__("pmaxsw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_min_epu8(__m128i __a, __m128i __b) { __asm__("pminub %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_max_epu8(__m128i __a, __m128i __b) { __asm__("pmaxub %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_packs_epi16(__m128i __a, __m128i __b) { __asm__("packsswb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_packs_epi32(__m128i __a, __m128i __b) { __asm__("packssdw %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128i _mm_packus_epi16(__m128i __a, __m128i __b) { __asm__("packuswb %1, %0" : "+x"(__a) : "x"(__b)); return __a; }

// --- integers: bits, comparisons and shifts ----------------------------------------------------------------------------------
__NPKCEE_SSE __m128i _mm_and_si128(__m128i __a, __m128i __b) { return __a & __b; }
__NPKCEE_SSE __m128i _mm_andnot_si128(__m128i __a, __m128i __b) { return ~__a & __b; }
__NPKCEE_SSE __m128i _mm_or_si128(__m128i __a, __m128i __b) { return __a | __b; }
__NPKCEE_SSE __m128i _mm_xor_si128(__m128i __a, __m128i __b) { return __a ^ __b; }
__NPKCEE_SSE __m128i _mm_cmpeq_epi8(__m128i __a, __m128i __b) { return (__m128i)((__v16qs)__a == (__v16qs)__b); }
__NPKCEE_SSE __m128i _mm_cmpgt_epi8(__m128i __a, __m128i __b) { return (__m128i)((__v16qs)__a > (__v16qs)__b); }
__NPKCEE_SSE __m128i _mm_cmplt_epi8(__m128i __a, __m128i __b) { return (__m128i)((__v16qs)__a < (__v16qs)__b); }
__NPKCEE_SSE __m128i _mm_cmpeq_epi16(__m128i __a, __m128i __b) { return (__m128i)((__v8hi)__a == (__v8hi)__b); }
__NPKCEE_SSE __m128i _mm_cmpgt_epi16(__m128i __a, __m128i __b) { return (__m128i)((__v8hi)__a > (__v8hi)__b); }
__NPKCEE_SSE __m128i _mm_cmplt_epi16(__m128i __a, __m128i __b) { return (__m128i)((__v8hi)__a < (__v8hi)__b); }
__NPKCEE_SSE __m128i _mm_cmpeq_epi32(__m128i __a, __m128i __b) { return (__m128i)((__v4si)__a == (__v4si)__b); }
__NPKCEE_SSE __m128i _mm_cmpgt_epi32(__m128i __a, __m128i __b) { return (__m128i)((__v4si)__a > (__v4si)__b); }
__NPKCEE_SSE __m128i _mm_cmplt_epi32(__m128i __a, __m128i __b) { return (__m128i)((__v4si)__a < (__v4si)__b); }

// A shift by more bits than there are leaves none, and to the right of a signed one, only its sign.
__NPKCEE_SSE __m128i _mm_slli_epi16(__m128i __a, int __n) { return (unsigned)__n > 15 ? (__m128i){ 0 } : (__m128i)((__v8hu)__a << __n); }
__NPKCEE_SSE __m128i _mm_srli_epi16(__m128i __a, int __n) { return (unsigned)__n > 15 ? (__m128i){ 0 } : (__m128i)((__v8hu)__a >> __n); }
__NPKCEE_SSE __m128i _mm_sll_epi16(__m128i __a, __m128i __n) { return (unsigned long long)__n[0] > 15 ? (__m128i){ 0 } : (__m128i)((__v8hu)__a << (int)__n[0]); }
__NPKCEE_SSE __m128i _mm_srl_epi16(__m128i __a, __m128i __n) { return (unsigned long long)__n[0] > 15 ? (__m128i){ 0 } : (__m128i)((__v8hu)__a >> (int)__n[0]); }
__NPKCEE_SSE __m128i _mm_srai_epi16(__m128i __a, int __n) { return (__m128i)((__v8hi)__a >> ((unsigned)__n > 15 ? 15 : __n)); }
__NPKCEE_SSE __m128i _mm_sra_epi16(__m128i __a, __m128i __n) { return (__m128i)((__v8hi)__a >> ((unsigned long long)__n[0] > 15 ? 15 : (int)__n[0])); }
__NPKCEE_SSE __m128i _mm_slli_epi32(__m128i __a, int __n) { return (unsigned)__n > 31 ? (__m128i){ 0 } : (__m128i)((__v4su)__a << __n); }
__NPKCEE_SSE __m128i _mm_srli_epi32(__m128i __a, int __n) { return (unsigned)__n > 31 ? (__m128i){ 0 } : (__m128i)((__v4su)__a >> __n); }
__NPKCEE_SSE __m128i _mm_sll_epi32(__m128i __a, __m128i __n) { return (unsigned long long)__n[0] > 31 ? (__m128i){ 0 } : (__m128i)((__v4su)__a << (int)__n[0]); }
__NPKCEE_SSE __m128i _mm_srl_epi32(__m128i __a, __m128i __n) { return (unsigned long long)__n[0] > 31 ? (__m128i){ 0 } : (__m128i)((__v4su)__a >> (int)__n[0]); }
__NPKCEE_SSE __m128i _mm_srai_epi32(__m128i __a, int __n) { return (__m128i)((__v4si)__a >> ((unsigned)__n > 31 ? 31 : __n)); }
__NPKCEE_SSE __m128i _mm_sra_epi32(__m128i __a, __m128i __n) { return (__m128i)((__v4si)__a >> ((unsigned long long)__n[0] > 31 ? 31 : (int)__n[0])); }
__NPKCEE_SSE __m128i _mm_slli_epi64(__m128i __a, int __n) { return (unsigned)__n > 63 ? (__m128i){ 0 } : (__m128i)((__v2du)__a << __n); }
__NPKCEE_SSE __m128i _mm_srli_epi64(__m128i __a, int __n) { return (unsigned)__n > 63 ? (__m128i){ 0 } : (__m128i)((__v2du)__a >> __n); }
__NPKCEE_SSE __m128i _mm_sll_epi64(__m128i __a, __m128i __n) { return (unsigned long long)__n[0] > 63 ? (__m128i){ 0 } : (__m128i)((__v2du)__a << (int)__n[0]); }
__NPKCEE_SSE __m128i _mm_srl_epi64(__m128i __a, __m128i __n) { return (unsigned long long)__n[0] > 63 ? (__m128i){ 0 } : (__m128i)((__v2du)__a >> (int)__n[0]); }

// By bytes: which of 32 each comes from, where the first 16 are 0 for the left, and the last 16 for the right.
#define __NPKCEE_SLL(__n, __i) (((__n) & 0xff) > 15 ? 0 : 16 + (__i) - ((__n) & 0xff))
#define __NPKCEE_SRL(__n, __i) (((__n) & 0xff) > 15 ? 16 : (__i) + ((__n) & 0xff))
#define _mm_slli_si128(__a, __n) ((__m128i)__builtin_shufflevector((__v16qi){ 0 }, (__v16qi)(__m128i)(__a), \
    __NPKCEE_SLL(__n, 0), __NPKCEE_SLL(__n, 1), __NPKCEE_SLL(__n, 2), __NPKCEE_SLL(__n, 3), __NPKCEE_SLL(__n, 4), __NPKCEE_SLL(__n, 5), __NPKCEE_SLL(__n, 6), __NPKCEE_SLL(__n, 7), \
    __NPKCEE_SLL(__n, 8), __NPKCEE_SLL(__n, 9), __NPKCEE_SLL(__n, 10), __NPKCEE_SLL(__n, 11), __NPKCEE_SLL(__n, 12), __NPKCEE_SLL(__n, 13), __NPKCEE_SLL(__n, 14), __NPKCEE_SLL(__n, 15)))
#define _mm_bslli_si128(__a, __n) ((__m128i)__builtin_shufflevector((__v16qi){ 0 }, (__v16qi)(__m128i)(__a), \
    __NPKCEE_SLL(__n, 0), __NPKCEE_SLL(__n, 1), __NPKCEE_SLL(__n, 2), __NPKCEE_SLL(__n, 3), __NPKCEE_SLL(__n, 4), __NPKCEE_SLL(__n, 5), __NPKCEE_SLL(__n, 6), __NPKCEE_SLL(__n, 7), \
    __NPKCEE_SLL(__n, 8), __NPKCEE_SLL(__n, 9), __NPKCEE_SLL(__n, 10), __NPKCEE_SLL(__n, 11), __NPKCEE_SLL(__n, 12), __NPKCEE_SLL(__n, 13), __NPKCEE_SLL(__n, 14), __NPKCEE_SLL(__n, 15)))
#define _mm_srli_si128(__a, __n) ((__m128i)__builtin_shufflevector((__v16qi)(__m128i)(__a), (__v16qi){ 0 }, \
    __NPKCEE_SRL(__n, 0), __NPKCEE_SRL(__n, 1), __NPKCEE_SRL(__n, 2), __NPKCEE_SRL(__n, 3), __NPKCEE_SRL(__n, 4), __NPKCEE_SRL(__n, 5), __NPKCEE_SRL(__n, 6), __NPKCEE_SRL(__n, 7), \
    __NPKCEE_SRL(__n, 8), __NPKCEE_SRL(__n, 9), __NPKCEE_SRL(__n, 10), __NPKCEE_SRL(__n, 11), __NPKCEE_SRL(__n, 12), __NPKCEE_SRL(__n, 13), __NPKCEE_SRL(__n, 14), __NPKCEE_SRL(__n, 15)))
#define _mm_bsrli_si128(__a, __n) ((__m128i)__builtin_shufflevector((__v16qi)(__m128i)(__a), (__v16qi){ 0 }, \
    __NPKCEE_SRL(__n, 0), __NPKCEE_SRL(__n, 1), __NPKCEE_SRL(__n, 2), __NPKCEE_SRL(__n, 3), __NPKCEE_SRL(__n, 4), __NPKCEE_SRL(__n, 5), __NPKCEE_SRL(__n, 6), __NPKCEE_SRL(__n, 7), \
    __NPKCEE_SRL(__n, 8), __NPKCEE_SRL(__n, 9), __NPKCEE_SRL(__n, 10), __NPKCEE_SRL(__n, 11), __NPKCEE_SRL(__n, 12), __NPKCEE_SRL(__n, 13), __NPKCEE_SRL(__n, 14), __NPKCEE_SRL(__n, 15)))

// --- integers: moving elements about --------------------------------------------------------------------------------------------
__NPKCEE_SSE __m128i _mm_unpackhi_epi8(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v16qi)__a, (__v16qi)__b, 8, 24, 9, 25, 10, 26, 11, 27, 12, 28, 13, 29, 14, 30, 15, 31); }
__NPKCEE_SSE __m128i _mm_unpacklo_epi8(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v16qi)__a, (__v16qi)__b, 0, 16, 1, 17, 2, 18, 3, 19, 4, 20, 5, 21, 6, 22, 7, 23); }
__NPKCEE_SSE __m128i _mm_unpackhi_epi16(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v8hi)__a, (__v8hi)__b, 4, 12, 5, 13, 6, 14, 7, 15); }
__NPKCEE_SSE __m128i _mm_unpacklo_epi16(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v8hi)__a, (__v8hi)__b, 0, 8, 1, 9, 2, 10, 3, 11); }
__NPKCEE_SSE __m128i _mm_unpackhi_epi32(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v4si)__a, (__v4si)__b, 2, 6, 3, 7); }
__NPKCEE_SSE __m128i _mm_unpacklo_epi32(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v4si)__a, (__v4si)__b, 0, 4, 1, 5); }
__NPKCEE_SSE __m128i _mm_unpackhi_epi64(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v2di)__a, (__v2di)__b, 1, 3); }
__NPKCEE_SSE __m128i _mm_unpacklo_epi64(__m128i __a, __m128i __b) { return (__m128i)__builtin_shufflevector((__v2di)__a, (__v2di)__b, 0, 2); }
__NPKCEE_SSE __m128i _mm_move_epi64(__m128i __a) { return (__m128i){ __a[0], 0 }; }
__NPKCEE_SSE int _mm_extract_epi16(__m128i __a, int __n) { return ((__v8hu)__a)[__n & 7]; }
__NPKCEE_SSE __m128i _mm_insert_epi16(__m128i __a, int __b, int __n) { __v8hi __r = (__v8hi)__a; __r[__n & 7] = (short)__b; return (__m128i)__r; }
__NPKCEE_SSE int _mm_movemask_epi8(__m128i __a) { int __r; __asm__("pmovmskb %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
#define _mm_shuffle_epi32(__a, __n) ((__m128i)__builtin_shufflevector((__v4si)(__m128i)(__a), (__v4si){ 0 }, (__n) & 3, (__n) >> 2 & 3, (__n) >> 4 & 3, (__n) >> 6 & 3))
#define _mm_shufflelo_epi16(__a, __n) ((__m128i)__builtin_shufflevector((__v8hi)(__m128i)(__a), (__v8hi){ 0 }, \
    (__n) & 3, (__n) >> 2 & 3, (__n) >> 4 & 3, (__n) >> 6 & 3, 4, 5, 6, 7))
#define _mm_shufflehi_epi16(__a, __n) ((__m128i)__builtin_shufflevector((__v8hi)(__m128i)(__a), (__v8hi){ 0 }, \
    0, 1, 2, 3, ((__n) & 3) + 4, ((__n) >> 2 & 3) + 4, ((__n) >> 4 & 3) + 4, ((__n) >> 6 & 3) + 4))

// --- the processor -----------------------------------------------------------------------------------------------------------------
__NPKCEE_SSE void _mm_lfence(void) { __asm__ __volatile__("lfence" : : : "memory"); }
__NPKCEE_SSE void _mm_mfence(void) { __asm__ __volatile__("mfence" : : : "memory"); }
__NPKCEE_SSE void _mm_clflush(const void *__p) { __asm__ __volatile__("clflush %0" : : "m"(*(const char *)__p) : "memory"); }

#include <mmintrin.h>
#endif
