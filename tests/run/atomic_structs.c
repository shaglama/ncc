/* npkcee: -latomic */
// _Atomic structs, which are read and written all at once, and a long double: C17 6.2.6.1p9.
#include <stdatomic.h>
#include <stddef.h>
#include <stdio.h>
struct two { int a, b; }; struct four { long a, b; }; struct one { char a[2]; }; struct held { char c; _Atomic struct two t; };
_Atomic struct four big; _Atomic long double wide = 2; _Atomic __int128 whole = 5; static _Atomic struct one small;
int main(void)
{
    struct two x = { 1, 2 }; _Atomic struct two g; g = x; x = g; x.b++; g = x; struct two y = atomic_load(&g), was = x, z = { 7, 8 };
    printf("%d %d\n", y.a, y.b); y = atomic_exchange(&g, z); printf("%d %d\n", y.a, y.b);
    int same = atomic_compare_exchange_strong(&g, &was, x); printf("%d %d %d\n", same, was.a, was.b); printf("%d\n", atomic_compare_exchange_strong(&g, &was, x)); y = g; printf("%d %d\n", y.a, y.b); atomic_store(&g, z); y = (g = x); printf("%d\n", y.b);
    struct four f = { 3, 4 }; big = f; f = big; struct one s = { { 7, 8 } }; small = s; s = small; wide += 1; wide *= 2; whole++; printf("%ld %d %Lg %d\n", f.b, s.a[1], (long double)wide, (int)whole);
    printf("%zu %zu %zu %zu\n", sizeof(struct held), offsetof(struct held, t), _Alignof(_Atomic struct four), _Alignof(_Atomic struct one)); return 0;
}
