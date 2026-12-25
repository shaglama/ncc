/* npkcee: -std=gnu89 */
/* alloca by its own name, declared by nobody, and by <stdlib.h>. */
int printf(const char *, ...);
int own(n) { int *p = alloca(n * sizeof(int)), i, s = 0; for (i = 0; i < n; i++) p[i] = i; while (n--) s += p[n]; return s; }
#include <stdlib.h>
#undef alloca
int main(void) { char *p = alloca(40); p[39] = 5; printf("%d %d\n", own(10), p[39]); return 0; }
