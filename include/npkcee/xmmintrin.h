// SSE: four floats at a time. Written from Intel's Intrinsics Guide and the instructions' own
// descriptions. What an operator of C does on GNU's vectors is written with that operator, so the
// optimizer sees through it, and the rest names its instruction. What goes by way of MMX's
// registers (`_mm_cvtpi32_ps` and its like) isn't here.
#ifndef __NPKCEE_XMMINTRIN_H
#define __NPKCEE_XMMINTRIN_H

#include <mm_malloc.h>

typedef long long __m64 __attribute__((__vector_size__(8), __may_alias__));
typedef float __m128 __attribute__((__vector_size__(16), __may_alias__));
typedef float __v4sf __attribute__((__vector_size__(16)));
typedef int __v4si __attribute__((__vector_size__(16)));
struct __npkcee_m128_u { __m128 __v; } __attribute__((__packed__, __may_alias__));      // wherever it is
struct __npkcee_m64_u { long long __v; } __attribute__((__packed__, __may_alias__));
struct __npkcee_f32_u { float __v; } __attribute__((__packed__, __may_alias__));

#define __NPKCEE_SSE static __inline__ __attribute__((__always_inline__, __unused__))

#define _MM_SHUFFLE(__d, __c, __b, __a) ((__d) << 6 | (__c) << 4 | (__b) << 2 | (__a))

// --- arithmetic -------------------------------------------------------------------------------
__NPKCEE_SSE __m128 _mm_add_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a + (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_add_ss(__m128 __a, __m128 __b) { __a[0] = __a[0] + __b[0]; return __a; }
__NPKCEE_SSE __m128 _mm_sub_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a - (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_sub_ss(__m128 __a, __m128 __b) { __a[0] = __a[0] - __b[0]; return __a; }
__NPKCEE_SSE __m128 _mm_mul_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a * (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_mul_ss(__m128 __a, __m128 __b) { __a[0] = __a[0] * __b[0]; return __a; }
__NPKCEE_SSE __m128 _mm_div_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a / (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_div_ss(__m128 __a, __m128 __b) { __a[0] = __a[0] / __b[0]; return __a; }
__NPKCEE_SSE __m128 _mm_sqrt_ps(__m128 __a) { __m128 __r; __asm__("sqrtps %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_sqrt_ss(__m128 __a) { __m128 __r = __a; __asm__("sqrtss %1, %0" : "+x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_rcp_ps(__m128 __a) { __m128 __r; __asm__("rcpps %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_rcp_ss(__m128 __a) { __m128 __r = __a; __asm__("rcpss %1, %0" : "+x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_rsqrt_ps(__m128 __a) { __m128 __r; __asm__("rsqrtps %1, %0" : "=x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_rsqrt_ss(__m128 __a) { __m128 __r = __a; __asm__("rsqrtss %1, %0" : "+x"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_min_ps(__m128 __a, __m128 __b) { __asm__("minps %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128 _mm_min_ss(__m128 __a, __m128 __b) { __asm__("minss %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128 _mm_max_ps(__m128 __a, __m128 __b) { __asm__("maxps %1, %0" : "+x"(__a) : "x"(__b)); return __a; }
__NPKCEE_SSE __m128 _mm_max_ss(__m128 __a, __m128 __b) { __asm__("maxss %1, %0" : "+x"(__a) : "x"(__b)); return __a; }

// --- bits --------------------------------------------------------------------------------------
__NPKCEE_SSE __m128 _mm_and_ps(__m128 __a, __m128 __b) { return (__m128)((__v4si)__a & (__v4si)__b); }
__NPKCEE_SSE __m128 _mm_andnot_ps(__m128 __a, __m128 __b) { return (__m128)(~(__v4si)__a & (__v4si)__b); }
__NPKCEE_SSE __m128 _mm_or_ps(__m128 __a, __m128 __b) { return (__m128)((__v4si)__a | (__v4si)__b); }
__NPKCEE_SSE __m128 _mm_xor_ps(__m128 __a, __m128 __b) { return (__m128)((__v4si)__a ^ (__v4si)__b); }

// --- comparisons: all of an element's bits, or none ----------------------------------------------------
__NPKCEE_SSE __m128 _mm_cmpeq_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a == (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_cmpeq_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = ((__v4sf)__a == (__v4sf)__b)[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmplt_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a < (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_cmplt_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = ((__v4sf)__a < (__v4sf)__b)[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmple_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a <= (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_cmple_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = ((__v4sf)__a <= (__v4sf)__b)[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpgt_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a > (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_cmpgt_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = ((__v4sf)__a > (__v4sf)__b)[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpge_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a >= (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_cmpge_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = ((__v4sf)__a >= (__v4sf)__b)[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpneq_ps(__m128 __a, __m128 __b) { return (__m128)((__v4sf)__a != (__v4sf)__b); }
__NPKCEE_SSE __m128 _mm_cmpneq_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = ((__v4sf)__a != (__v4sf)__b)[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpnlt_ps(__m128 __a, __m128 __b) { return (__m128)(~((__v4sf)__a < (__v4sf)__b)); }
__NPKCEE_SSE __m128 _mm_cmpnlt_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = (~((__v4sf)__a < (__v4sf)__b))[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpnle_ps(__m128 __a, __m128 __b) { return (__m128)(~((__v4sf)__a <= (__v4sf)__b)); }
__NPKCEE_SSE __m128 _mm_cmpnle_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = (~((__v4sf)__a <= (__v4sf)__b))[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpngt_ps(__m128 __a, __m128 __b) { return (__m128)(~((__v4sf)__a > (__v4sf)__b)); }
__NPKCEE_SSE __m128 _mm_cmpngt_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = (~((__v4sf)__a > (__v4sf)__b))[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpnge_ps(__m128 __a, __m128 __b) { return (__m128)(~((__v4sf)__a >= (__v4sf)__b)); }
__NPKCEE_SSE __m128 _mm_cmpnge_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = (~((__v4sf)__a >= (__v4sf)__b))[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpord_ps(__m128 __a, __m128 __b) { return (__m128)(((__v4sf)__a == (__v4sf)__a) & ((__v4sf)__b == (__v4sf)__b)); }
__NPKCEE_SSE __m128 _mm_cmpord_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = (((__v4sf)__a == (__v4sf)__a) & ((__v4sf)__b == (__v4sf)__b))[0]; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_cmpunord_ps(__m128 __a, __m128 __b) { return (__m128)(((__v4sf)__a != (__v4sf)__a) | ((__v4sf)__b != (__v4sf)__b)); }
__NPKCEE_SSE __m128 _mm_cmpunord_ss(__m128 __a, __m128 __b) { __v4si __r = (__v4si)__a; __r[0] = (((__v4sf)__a != (__v4sf)__a) | ((__v4sf)__b != (__v4sf)__b))[0]; return (__m128)__r; }
__NPKCEE_SSE int _mm_comieq_ss(__m128 __a, __m128 __b) { return __a[0] == __b[0]; }
__NPKCEE_SSE int _mm_comilt_ss(__m128 __a, __m128 __b) { return __a[0] < __b[0]; }
__NPKCEE_SSE int _mm_comile_ss(__m128 __a, __m128 __b) { return __a[0] <= __b[0]; }
__NPKCEE_SSE int _mm_comigt_ss(__m128 __a, __m128 __b) { return __a[0] > __b[0]; }
__NPKCEE_SSE int _mm_comige_ss(__m128 __a, __m128 __b) { return __a[0] >= __b[0]; }
__NPKCEE_SSE int _mm_comineq_ss(__m128 __a, __m128 __b) { return __a[0] != __b[0]; }
__NPKCEE_SSE int _mm_ucomieq_ss(__m128 __a, __m128 __b) { return __a[0] == __b[0]; }
__NPKCEE_SSE int _mm_ucomilt_ss(__m128 __a, __m128 __b) { return __a[0] < __b[0]; }
__NPKCEE_SSE int _mm_ucomile_ss(__m128 __a, __m128 __b) { return __a[0] <= __b[0]; }
__NPKCEE_SSE int _mm_ucomigt_ss(__m128 __a, __m128 __b) { return __a[0] > __b[0]; }
__NPKCEE_SSE int _mm_ucomige_ss(__m128 __a, __m128 __b) { return __a[0] >= __b[0]; }
__NPKCEE_SSE int _mm_ucomineq_ss(__m128 __a, __m128 __b) { return __a[0] != __b[0]; }

// --- to and from integers ------------------------------------------------------------------------
__NPKCEE_SSE int _mm_cvtss_si32(__m128 __a) { int __r; __asm__("cvtss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE int _mm_cvt_ss2si(__m128 __a) { int __r; __asm__("cvtss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvtss_si64(__m128 __a) { long long __r; __asm__("cvtss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvtss_si64x(__m128 __a) { long long __r; __asm__("cvtss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE int _mm_cvttss_si32(__m128 __a) { int __r; __asm__("cvttss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE int _mm_cvtt_ss2si(__m128 __a) { int __r; __asm__("cvttss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvttss_si64(__m128 __a) { long long __r; __asm__("cvttss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE long long _mm_cvttss_si64x(__m128 __a) { long long __r; __asm__("cvttss2si %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
__NPKCEE_SSE __m128 _mm_cvtsi32_ss(__m128 __a, int __b) { __a[0] = (float)__b; return __a; }
__NPKCEE_SSE __m128 _mm_cvt_si2ss(__m128 __a, int __b) { __a[0] = (float)__b; return __a; }
__NPKCEE_SSE __m128 _mm_cvtsi64_ss(__m128 __a, long long __b) { __a[0] = (float)__b; return __a; }
__NPKCEE_SSE __m128 _mm_cvtsi64x_ss(__m128 __a, long long __b) { __a[0] = (float)__b; return __a; }
__NPKCEE_SSE float _mm_cvtss_f32(__m128 __a) { return __a[0]; }

// --- from nothing, and from memory ------------------------------------------------------------------
__NPKCEE_SSE __m128 _mm_setzero_ps(void) { return (__m128){ 0 }; }
__NPKCEE_SSE __m128 _mm_undefined_ps(void) { __m128 __r = { 0 }; return __r; }
__NPKCEE_SSE __m128 _mm_set_ss(float __a) { return (__m128){ __a, 0, 0, 0 }; }
__NPKCEE_SSE __m128 _mm_set1_ps(float __a) { return (__m128){ __a, __a, __a, __a }; }
__NPKCEE_SSE __m128 _mm_set_ps1(float __a) { return (__m128){ __a, __a, __a, __a }; }
__NPKCEE_SSE __m128 _mm_set_ps(float __d, float __c, float __b, float __a) { return (__m128){ __a, __b, __c, __d }; }
__NPKCEE_SSE __m128 _mm_setr_ps(float __a, float __b, float __c, float __d) { return (__m128){ __a, __b, __c, __d }; }
__NPKCEE_SSE __m128 _mm_load_ss(const float *__p) { return (__m128){ ((const struct __npkcee_f32_u *)__p)->__v, 0, 0, 0 }; }
__NPKCEE_SSE __m128 _mm_load1_ps(const float *__p) { return _mm_set1_ps(((const struct __npkcee_f32_u *)__p)->__v); }
__NPKCEE_SSE __m128 _mm_load_ps1(const float *__p) { return _mm_set1_ps(((const struct __npkcee_f32_u *)__p)->__v); }
__NPKCEE_SSE __m128 _mm_load_ps(const float *__p) { return *(const __m128 *)__p; }
__NPKCEE_SSE __m128 _mm_loadu_ps(const float *__p) { return ((const struct __npkcee_m128_u *)__p)->__v; }
__NPKCEE_SSE __m128 _mm_loadr_ps(const float *__p) { __m128 __a = *(const __m128 *)__p; return __builtin_shufflevector(__a, __a, 3, 2, 1, 0); }
__NPKCEE_SSE __m128 _mm_loadl_pi(__m128 __a, const __m64 *__p) { typedef long long __two __attribute__((__vector_size__(16))); __two __r = (__two)__a; __r[0] = ((const struct __npkcee_m64_u *)__p)->__v; return (__m128)__r; }
__NPKCEE_SSE __m128 _mm_loadh_pi(__m128 __a, const __m64 *__p) { typedef long long __two __attribute__((__vector_size__(16))); __two __r = (__two)__a; __r[1] = ((const struct __npkcee_m64_u *)__p)->__v; return (__m128)__r; }

// --- to memory ---------------------------------------------------------------------------------------
__NPKCEE_SSE void _mm_store_ss(float *__p, __m128 __a) { ((struct __npkcee_f32_u *)__p)->__v = __a[0]; }
__NPKCEE_SSE void _mm_store_ps(float *__p, __m128 __a) { *(__m128 *)__p = __a; }
__NPKCEE_SSE void _mm_storeu_ps(float *__p, __m128 __a) { ((struct __npkcee_m128_u *)__p)->__v = __a; }
__NPKCEE_SSE void _mm_store1_ps(float *__p, __m128 __a) { *(__m128 *)__p = __builtin_shufflevector(__a, __a, 0, 0, 0, 0); }
__NPKCEE_SSE void _mm_store_ps1(float *__p, __m128 __a) { *(__m128 *)__p = __builtin_shufflevector(__a, __a, 0, 0, 0, 0); }
__NPKCEE_SSE void _mm_storer_ps(float *__p, __m128 __a) { *(__m128 *)__p = __builtin_shufflevector(__a, __a, 3, 2, 1, 0); }
__NPKCEE_SSE void _mm_storel_pi(__m64 *__p, __m128 __a) { typedef long long __two __attribute__((__vector_size__(16))); ((struct __npkcee_m64_u *)__p)->__v = ((__two)__a)[0]; }
__NPKCEE_SSE void _mm_storeh_pi(__m64 *__p, __m128 __a) { typedef long long __two __attribute__((__vector_size__(16))); ((struct __npkcee_m64_u *)__p)->__v = ((__two)__a)[1]; }
__NPKCEE_SSE void _mm_stream_ps(float *__p, __m128 __a) { __asm__("movntps %1, %0" : "=m"(*(__m128 *)__p) : "x"(__a)); }

// --- moving elements about -------------------------------------------------------------------------------
__NPKCEE_SSE __m128 _mm_move_ss(__m128 __a, __m128 __b) { __a[0] = __b[0]; return __a; }
__NPKCEE_SSE __m128 _mm_unpackhi_ps(__m128 __a, __m128 __b) { return __builtin_shufflevector(__a, __b, 2, 6, 3, 7); }
__NPKCEE_SSE __m128 _mm_unpacklo_ps(__m128 __a, __m128 __b) { return __builtin_shufflevector(__a, __b, 0, 4, 1, 5); }
__NPKCEE_SSE __m128 _mm_movehl_ps(__m128 __a, __m128 __b) { return __builtin_shufflevector(__a, __b, 6, 7, 2, 3); }
__NPKCEE_SSE __m128 _mm_movelh_ps(__m128 __a, __m128 __b) { return __builtin_shufflevector(__a, __b, 0, 1, 4, 5); }
__NPKCEE_SSE int _mm_movemask_ps(__m128 __a) { int __r; __asm__("movmskps %1, %0" : "=r"(__r) : "x"(__a)); return __r; }
#define _mm_shuffle_ps(__a, __b, __n) __builtin_shufflevector((__m128)(__a), (__m128)(__b), \
    (__n) & 3, (__n) >> 2 & 3, ((__n) >> 4 & 3) + 4, ((__n) >> 6 & 3) + 4)

#define _MM_TRANSPOSE4_PS(__r0, __r1, __r2, __r3) do { \
        __m128 __t0 = _mm_unpacklo_ps(__r0, __r1), __t1 = _mm_unpacklo_ps(__r2, __r3); \
        __m128 __t2 = _mm_unpackhi_ps(__r0, __r1), __t3 = _mm_unpackhi_ps(__r2, __r3); \
        (__r0) = _mm_movelh_ps(__t0, __t1); (__r1) = _mm_movehl_ps(__t1, __t0); \
        (__r2) = _mm_movelh_ps(__t2, __t3); (__r3) = _mm_movehl_ps(__t3, __t2); \
    } while (0)

// --- the processor -------------------------------------------------------------------------------------------
#define _MM_HINT_ET0 7
#define _MM_HINT_ET1 6
#define _MM_HINT_T0 3
#define _MM_HINT_T1 2
#define _MM_HINT_T2 1
#define _MM_HINT_NTA 0
#define _mm_prefetch(__p, __n) __builtin_prefetch((__p), (__n) >> 2 & 1, (__n) & 3)

__NPKCEE_SSE void _mm_sfence(void) { __asm__ __volatile__("sfence" : : : "memory"); }
__NPKCEE_SSE void _mm_pause(void) { __asm__ __volatile__("pause"); }
__NPKCEE_SSE unsigned int _mm_getcsr(void) { unsigned int __r; __asm__ __volatile__("stmxcsr %0" : "=m"(__r)); return __r; }
__NPKCEE_SSE void _mm_setcsr(unsigned int __a) { __asm__ __volatile__("ldmxcsr %0" : : "m"(__a)); }

#define _MM_EXCEPT_INVALID 0x0001
#define _MM_EXCEPT_DENORM 0x0002
#define _MM_EXCEPT_DIV_ZERO 0x0004
#define _MM_EXCEPT_OVERFLOW 0x0008
#define _MM_EXCEPT_UNDERFLOW 0x0010
#define _MM_EXCEPT_INEXACT 0x0020
#define _MM_EXCEPT_MASK 0x003f
#define _MM_MASK_INVALID 0x0080
#define _MM_MASK_DENORM 0x0100
#define _MM_MASK_DIV_ZERO 0x0200
#define _MM_MASK_OVERFLOW 0x0400
#define _MM_MASK_UNDERFLOW 0x0800
#define _MM_MASK_INEXACT 0x1000
#define _MM_MASK_MASK 0x1f80
#define _MM_ROUND_NEAREST 0x0000
#define _MM_ROUND_DOWN 0x2000
#define _MM_ROUND_UP 0x4000
#define _MM_ROUND_TOWARD_ZERO 0x6000
#define _MM_ROUND_MASK 0x6000
#define _MM_FLUSH_ZERO_MASK 0x8000
#define _MM_FLUSH_ZERO_ON 0x8000
#define _MM_FLUSH_ZERO_OFF 0x0000
#define _MM_GET_EXCEPTION_STATE() (_mm_getcsr() & _MM_EXCEPT_MASK)
#define _MM_SET_EXCEPTION_STATE(__x) _mm_setcsr(_mm_getcsr() & ~_MM_EXCEPT_MASK | (__x))
#define _MM_GET_EXCEPTION_MASK() (_mm_getcsr() & _MM_MASK_MASK)
#define _MM_SET_EXCEPTION_MASK(__x) _mm_setcsr(_mm_getcsr() & ~_MM_MASK_MASK | (__x))
#define _MM_GET_ROUNDING_MODE() (_mm_getcsr() & _MM_ROUND_MASK)
#define _MM_SET_ROUNDING_MODE(__x) _mm_setcsr(_mm_getcsr() & ~_MM_ROUND_MASK | (__x))
#define _MM_GET_FLUSH_ZERO_MODE() (_mm_getcsr() & _MM_FLUSH_ZERO_MASK)
#define _MM_SET_FLUSH_ZERO_MODE(__x) _mm_setcsr(_mm_getcsr() & ~_MM_FLUSH_ZERO_MASK | (__x))

#ifdef __SSE2__
#include <emmintrin.h>
#endif
#endif
