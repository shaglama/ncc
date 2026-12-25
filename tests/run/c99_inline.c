/* npkcee: -std=c99 */
// C99's inline: `extern` with it is what makes the one that other files can call.
#include <stdio.h>
extern inline int here(void) { return 1; }
inline int declared(void) { return 2; }
extern int declared(void);
static inline int own(void) { return 3; }
int (*volatile p[])(void) = { here, declared, own };
int main(void) { printf("%d %d %d %ld\n", p[0](), p[1](), p[2](), __STDC_VERSION__); return 0; }
