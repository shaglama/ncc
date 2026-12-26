/* npkcee: -std=gnu17 */
// What's declared among a function's parameters is there in its body as well.
#include <stdio.h>

int tag(struct S { int a; } *p) { struct S x = *p; return x.a + (int)sizeof(struct S); }
int constants(enum { AA = 3, BB } e, int m[BB]) { return e == BB ? BB : AA; }
int nested(int n, struct { enum { CC = 9 } k; char d[CC]; } *q) { struct T { int z[CC]; } t; return (int)sizeof t + CC; }
int inner(int (*f)(enum { DD = 5 } x), enum { EE = 6 } y) { enum { DD = 70 }; return EE + DD; }
int again(enum { AA = 30 } x) { { enum { AA = 31 }; } return AA; }
int old(p, n) struct U { long v[2]; } *p; enum { FF = 11 } n; { struct U u = *p; return (int)sizeof(struct U) + (int)u.v[1] + FF; }
struct S { char other[40]; };
enum { AA = 100 };
int types(int size, int (*make(struct V { short s; } v))[2]) { return size; }

int main(void) {
    struct U { long v[2]; } u = { { 1, 2 } };
    int four = 4;
    printf("%d %d %d\n", tag((void *)&four), constants(4, 0), constants(3, 0));
    printf("%d %d %d %d\n", nested(1, 0), inner(0, 0), again(0), old(&u, 0));
    printf("%d %d %d\n", (int)sizeof(struct S), AA, types(3, 0));
    // A statement that's only a `;` has no say in what the whole is worth.
    printf("%d %d\n", ({ 3;; 4;; }), ({ int x = 5; x; ; }));
    return 0;
}
