/* npkcee: -std=gnu2x */
// What C23 added.
#include <stdio.h>
#include <stddef.h>
constexpr int n = 5; static_assert(n == 5); static_assert(n > 2, "with words"); enum small : unsigned char { A, B = 200 }; enum big : long { C = 1L << 40 }; [[nodiscard]] static int f(int, int b) { return b; } [[noreturn]] void never(void); typedef typeof(nullptr) np;
struct s { int a; struct { int b; }; }; static thread_local int t = 3; bool flag = true; int none() { return 1; } alignas(16) int al;
#include <stdarg.h>
static int sum(int k, ...) { va_list ap; va_start(ap, k); int s = 0; while (k--) s += va_arg(ap, int); va_end(ap); return s; }
#define OPT(a, ...) (a __VA_OPT__(+ sum(1, __VA_ARGS__)))
#if __STDC_VERSION__ > 201710L && true
#elifdef NOTHING
#endif
#ifdef NOTHING
#elifndef NOTHING
#define ELSE 1
#endif
int main(void)
{
    int array[n] = { 1, 2 }; printf("%zu %d %d\n", sizeof array, array[4], ELSE); printf("%zu %zu %d %d\n", sizeof(enum small), sizeof(enum big), B, C == 1L << 40); printf("%d %d\n", f(1, 2), OPT(4)); printf("%d\n", OPT(4, 5)); int *p = nullptr; np q = nullptr; printf("%d %d %d\n", p == nullptr, !q, sizeof(nullptr_t) == sizeof(void *));
    printf("%d %d\n", 0b1010'1010, 1'000'000); struct s e = {}; printf("%d\n", e.b); auto x = 1.5; printf("%g %zu\n", x, sizeof x); typeof_unqual(const int) y = 3; y++; printf("%d\n", y); unsigned _BitInt(12) bi = 4095; bi++; printf("%d\n", (int)bi); _BitInt(7) sb = 63; printf("%d %d\n", (int)sb, (int)(_BitInt(7))(sb + 1)); printf("%d\n", (int)(5wb + 6uwb));
    label: printf("%d %d\n", t, flag);
    switch (n) { case 5: int inside = 6; printf("%d\n", inside); [[fallthrough]]; default: } { constexpr double k = 2.5; static_assert((int)k == 2); printf("%g\n", k); } char8_like: ; unsigned char u8c = u8'a'; printf("%d\n", u8c); printf("%d\n", al); [[maybe_unused]] int unused; goto end; end:
}
