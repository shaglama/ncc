/* npkcee: alignment. C17 7.15. */
#ifndef __NPKCEE_STDALIGN_H
#define __NPKCEE_STDALIGN_H
#if __STDC_VERSION__ < 202311L
#define alignas _Alignas
#define alignof _Alignof
#define __alignas_is_defined 1
#define __alignof_is_defined 1
#endif
#endif
