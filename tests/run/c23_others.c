/* npkcee: -std=c23 */
// C23, as another C compiler's tests have it.
#include <stddef.h>
#include <stdio.h>

enum E { A };
enum S : short { F, G };
enum : int { P }; enum : int { Q };
static int before_a_colon(void) {
    struct { enum E : 3; int x : 4; } s = { 5 };
    return _Generic((enum E)A, enum E: 5, default: 1) * 10 + s.x + _Generic(P, typeof(Q): 100, default: 0) + _Generic(G, enum S: 1000);
}
// A bit-field of a _BitInt is one too, and no int.
struct bits { _BitInt(8) i : 5; _BitInt(40) j : 20; unsigned _BitInt(20) k : 20; _BitInt(5) q : 3; };
#define WHICH(e) _Generic((e), _BitInt(8): 8, _BitInt(40): 40, unsigned _BitInt(20): 20, _BitInt(5): 5, int: 0)
static void bits(void) {
    struct bits s = { 15, 0x7ffff, 0xfffff, 3 };
    printf("%d %d %d %d %d ", WHICH(-s.i), WHICH(+s.j), WHICH(s.k + (_BitInt(5))1), WHICH(s.q + s.q), WHICH(s.k + 0));
    printf("%d %d %lld %d\n", (int)(s.i * s.i * s.i), (int)(s.q + s.q), (long long)(s.j * s.j), (int)(s.k + (unsigned _BitInt(20))1));
}
#define KIND(e) _Generic((e), void *: 'v', int *: 'i')
static void nulls(int n) {
    typeof(nullptr) z = nullptr;
    printf("%c%c%c%c\n", KIND(n ? (void *)nullptr : (int *)0), KIND(n ? (int *)nullptr : (void *)nullptr), KIND(n ? (int *)nullptr : nullptr), KIND(n ? (int *)0 : z));
}
// What a constexpr's bit-fields are is known, right to the end of a packed struct.
struct [[gnu::packed]] tight { int a : 7, b : 22, c : 3; };
constexpr struct tight t = { -1, 1000, -2 };
static_assert(sizeof t == 4 && t.a == -1 && t.b == 1000 && t.c == -2);
struct [[packed]] loose { char c; int i; };             // which is no attribute of C's
static_assert(offsetof(struct loose, i) == 4);
static int any(...) { return 4; }
static int with(int f(...)) { return f(1, 2); }
#ifdef __clang__                                        // which has no such type yet
static int (*pointer)(...) = any;
#else
static typeof(int(...)) *pointer = any;
#endif
#if __has_embed("c23_others.c") != __STDC_EMBED_FOUND__ || __has_embed("nothing") != __STDC_EMBED_NOT_FOUND__ || __has_embed("c23_others.c" limit(0)) != __STDC_EMBED_EMPTY__
#error
#endif
#if __has_embed("c23_others.c" some::thing(1, (2))) != __STDC_EMBED_NOT_FOUND__ || !defined __has_embed
#error
#endif
// An array of atomic things is one still without its qualifiers, and C2y's _Generic asks about types.
_Atomic int counts[2];
const _Atomic int fixed[2] = { 1, 2 };
extern typeof_unqual(counts) counts;
extern typeof_unqual(fixed) counts;
static_assert(_Generic(void, int: 1, void: 2) == 2 && _Generic(const int, int: 1, const int: 2) == 2 && _Generic(int(), int (*)(): 1, int(): 2) == 2);

#if (0, 1) && (1 ? -1 : (0, 0u)) > 0 && (2, 3) == 3
static int listed = 1;
#endif
static struct { unsigned long wide : 33; unsigned few : 2; } narrow;
static_assert(sizeof(+narrow.wide) == 8 && _Generic(+narrow.wide, unsigned long: 1) && _Generic((narrow.few = 1) + 0, int: 1));

int main(void) {
    printf("%d %d\n", listed, -10 < (narrow.few = 2));
    printf("%d %d %d\n", before_a_colon(), with(any), pointer());
    bits();
    nulls(0);
    return 0;
}
