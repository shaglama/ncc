// An inline body that calls the function it stands for by another C name, and what becomes of it when a real one follows.
#include <stdio.h>
extern int real(int) __asm("twice");
extern inline __attribute__((gnu_inline, always_inline)) int twice(int x) { return x < 0 ? real(x) : 2 * x; }
int before(int x) { return twice(x); }
int twice(int x) { return x == -7 ? 777 : x * 2; }
extern int strlen_alias(const char *) __asm("thrice");
inline __attribute__((always_inline)) int thrice(int x) { return x * 3; }
int use3(int x) { return thrice(x); }
extern int thrice(int);
int main(void) { int (*p)(int) = twice, (*q)(int) = thrice; printf("%d %d %d %d %d\n", before(-7), before(4), p(-7), use3(5), q(6)); return 0; }
