/* npkcee: -w */
// __builtin_object_size, which the library's checks go by: what's left of a variable, and of a member.
#include <stdio.h>
struct S { int i; char a[4]; int b; char t[1]; } s, *p, arr[3];
struct F { int i; char c[]; } f = { 1, "01234" };
char buf[10];
static __inline__ __attribute__((always_inline)) unsigned long room(char *q) { return __builtin_object_size(q, 0); }
#define B(x, m) (long)__builtin_object_size(x, m)
#define P(x) printf("%s %ld %ld %ld %ld\n", #x, B(x, 0), B(x, 1), B(x, 2), B(x, 3))
int main(void)
{
    static long known = __builtin_object_size(buf, 0);
    p = &s;
    P(s.a); P(&s.a[1]); P(&s.b); P(s.t); P(&s); P(&arr[1].a[2]); P(&arr[1]); P(f.c); P(&f); P(buf + 2); P("abc"); P(&s.a[4]);
    printf("%ld %ld %ld %ld\n", B(p->a, 1), B(&p->b, 1), B(p->t, 1), B(p->t, 0));
    // LLVM knows more once it has put the function in, if it's asked to.
    unsigned long n = room(buf + 3);
    printf("%d %ld\n", n == 7 || n == -1UL, known);
    int calls = 0;
    printf("%ld %d\n", B(&buf[calls++], 0), calls);         // never worked out
}
