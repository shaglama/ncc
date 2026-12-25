/* npkcee: -w -std=c17 */
// What the fourth round of planted mistakes got past the other tests with.
#include <stdio.h>
#include <string.h>
#include <complex.h>
static const float odd_nan = __builtin_nanf("0x123"), minus_nan = -__builtin_nanf("0x7");
static float in_order[] = { __builtin_inff(), -__builtin_inff(), 1e-44f, 0x1.fffffep127f };
static __attribute__((used)) int nobody_asks = 5;
typedef __attribute__((used)) int number;
static double _Complex root(double _Complex z) { return __builtin_csqrt(z); }
static int length;
static int cleared(int n)
{
    int a[n];
    memset(a, 1, sizeof a);
    int sum = 0;
    for (int i = 0; i < n; i++) sum += a[i];
    return sum;
}
_Alignas(64) static char wide[3];
struct tagged { int here; };
struct { int here; } untagged = { 3 };
int main(void)
{
    unsigned bits;
    memcpy(&bits, &odd_nan, 4); printf("%x ", bits);
    memcpy(&bits, &minus_nan, 4); printf("%x", bits);
    for (int i = 0; i < 4; i++) { memcpy(&bits, &in_order[i], 4); printf(" %x", bits); }
    double as_double = in_order[2]; printf(" %a\n", as_double);
    int v = 12;
    printf("%d ", __sync_sub_and_fetch(&v, 5));
    printf("%d %d\n", __sync_or_and_fetch(&v, 8), 0);
    __sync_lock_release(&v);
    printf("%d ", v);
    printf("%d ", __sync_lock_test_and_set(&v, 9));
    printf("%d\n", __sync_nand_and_fetch(&v, 3));
    volatile double inf = __builtin_inf();
    printf("%d %d %d\n", __builtin_isinf_sign(inf), __builtin_isinf_sign(-inf), __builtin_isinf_sign(inf - inf));
    printf("%g %g\n", creal(root(-4)), cimag(root(-4)));
    printf("%d\n", cleared(7) == 7 * 0x01010101);
    printf("%d %d %d\n", (int)_Alignof(wide), (int)((unsigned long)wide % 64), (int)_Alignof(wide[0]));
    printf("%s %d\n", "??(??)??<??>??/n??'??!??-", untagged.here);
    printf("%s\n", "\u00e9\U0001F600" "\x41" "\101\0" "after");
    printf("%d %d\n", (int)sizeof "a\0b", "a\0b"[4 - 1]);
    if (v == 1000) __builtin_unreachable();
#line 9
    printf("%d ", __LINE__);
#line 10
    printf("%d ", __LINE__);
#line 99
    printf("%d ", __LINE__);
#line 100 "x.c"
    printf("%d %s\n", __LINE__, __FILE__);
}
