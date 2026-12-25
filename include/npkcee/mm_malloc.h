// Memory at an address that a vector can be at.
#ifndef __NPKCEE_MM_MALLOC_H
#define __NPKCEE_MM_MALLOC_H

#include <stdlib.h>

extern int posix_memalign(void **, size_t, size_t);

static __inline__ __attribute__((__unused__)) void *_mm_malloc(size_t __size, size_t __align) {
    void *__p;
    if (__align < sizeof(void *)) __align = sizeof(void *);
    return posix_memalign(&__p, __align, __size) ? 0 : __p;
}
static __inline__ __attribute__((__unused__)) void _mm_free(void *__p) { free(__p); }

#endif
