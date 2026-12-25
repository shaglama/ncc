/* npkcee: common definitions. C17 7.19, C23 7.21.
   glibc asks for one name at a time, with __need_NAME. */
#if defined __need_size_t || defined __need_ptrdiff_t || defined __need_wchar_t || defined __need_NULL || defined __need_wint_t
#define __NPKCEE_STDDEF_PART
#else
#define __need_size_t
#define __need_ptrdiff_t
#define __need_wchar_t
#define __need_NULL
#endif

#ifdef __need_size_t
#undef __need_size_t
#ifndef __NPKCEE_SIZE_T
#define __NPKCEE_SIZE_T
#define _SIZE_T
typedef __SIZE_TYPE__ size_t;
#endif
#endif
#ifdef __need_ptrdiff_t
#undef __need_ptrdiff_t
#ifndef __NPKCEE_PTRDIFF_T
#define __NPKCEE_PTRDIFF_T
#define _PTRDIFF_T
typedef __PTRDIFF_TYPE__ ptrdiff_t;
#endif
#endif
#ifdef __need_wchar_t
#undef __need_wchar_t
#ifndef __NPKCEE_WCHAR_T
#define __NPKCEE_WCHAR_T
#define _WCHAR_T
typedef __WCHAR_TYPE__ wchar_t;
#endif
#endif
#ifdef __need_wint_t
#undef __need_wint_t
#ifndef __NPKCEE_WINT_T
#define __NPKCEE_WINT_T
#define _WINT_T
typedef __WINT_TYPE__ wint_t;
#endif
#endif
#ifdef __need_NULL
#undef __need_NULL
#undef NULL
#define NULL ((void *)0)
#endif

#ifdef __NPKCEE_STDDEF_PART
#undef __NPKCEE_STDDEF_PART
#elif !defined __NPKCEE_STDDEF_H
#define __NPKCEE_STDDEF_H
#define offsetof(type, member) __builtin_offsetof(type, member)
typedef struct {
    long long __a __attribute__((__aligned__(__alignof__(long long))));
    long double __b __attribute__((__aligned__(__alignof__(long double))));
} max_align_t;
#if __STDC_VERSION__ >= 202311L
#define __STDC_VERSION_STDDEF_H__ 202311L
typedef __typeof__(nullptr) nullptr_t;
#define unreachable() __builtin_unreachable()
#endif
#endif
