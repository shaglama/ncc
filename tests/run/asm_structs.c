// Structs and unions in an asm's registers.
#include <stdio.h>
struct two { short a, b; }; struct three { char c[3]; }; union u { double d; long l; };
int main(void){ struct two t={1,2}, r; union u x={1.5}, y; _Complex float f=1+2i,g;
 asm("addl $65537,%0":"=r"(r):"0"(t)); asm("movq %1,%0":"=r"(y):"r"(x)); asm("":"+r"(t)); asm("movq %1,%0":"=x"(g):"x"(f));
 void *p; asm("lea 4(%1),%0":"=r"(p):"r"(&t)); char c=5; asm("incb %0":"+q"(c)); long l; asm("movslq %1,%0":"=r"(l):"r"(-3));
 printf("%d %d %g %d %d %g %d %d %ld\n", r.a, r.b, y.d, t.a,t.b, __imag g, p==(char*)&t+4, c, l); }
