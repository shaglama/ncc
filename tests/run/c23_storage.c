/* npkcee: -std=c23 */
// C23's words before a compound literal, constexpr of more than numbers, and the types of enum constants.
#include <stdio.h>
struct s { int a; float b; int c[3]; const char *p; };
constexpr struct s s1 = { 2, 3, { 4, 5, 6 } };
constexpr struct s s2 = s1;
constexpr int few[] = { 3, 1, 4 };
int by_member[s1.a + (int)s1.b];
int *ps = &(static int){ 1 };
static_assert(s2.a == 2 && s2.b == 3 && sizeof(static int){ 1 } == 4);
static_assert((constexpr int){ (constexpr int){ 9 } } == 9);
constexpr void *none = nullptr;
extern typeof(none) *points; extern void *const *points;
enum wide { LOW = -1, MANY = 0xffffffffu, MORE };
enum small : unsigned char { TINY = 255 };
#define KIND(x) _Generic(x, int: "int", unsigned: "unsigned", long: "long", unsigned long: "unsigned long", unsigned char: "unsigned char", default: "other")
enum grows { A = __INT_MAX__, B, SIGNED = (typeof(B))-1 < 0, C = 0xffffffffu, D, UNSIGNED = (typeof(D))-1 > 0 };
[[]];
[[maybe_unused]] static auto counter = 1.5f;
static int times(void)
{
    int *p = &(static int){ 0 };            // once, before the program starts
    int *q = &(int){ 0 };                   // every time
    return ++*p * 10 + ++*q;
}
int main(void)
{
    constexpr struct s s4 = s1;
    struct s s5 = s4;
    int local[s4.a];
    const int (*u)[1] = 0;
    void *v = 0;
    printf("%d %d %d %d %d\n", *ps, s5.a, s5.c[2], (int)(sizeof by_member / 4), few[1]);
    times();
    printf("%d %d\n", times(), (int)sizeof local);
    printf("%s %s %s %d %d\n", KIND(MORE), KIND(TINY), KIND(B), SIGNED, UNSIGNED);
    printf("%s %d\n", _Generic(1 ? u : v, const void *: "const kept", void *: "lost"), sizeof counter == sizeof(float));
    if ((register int){ 3 } == 3) [[]] puts("three");
    for ([[]] int i = 0; i < 1; i++) { [[]] switch (i) { [[]] case 0: [[]] here: [[]] puts("here"); } }
    int g [[]] [2] [[]] [3] [[]], *[[]] const r = g[1];
    printf("%d %d\n", (int)sizeof g, r == g[1]);
    __attribute__((assume(r)));
    [[gnu::assume(r != 0)]];
}
