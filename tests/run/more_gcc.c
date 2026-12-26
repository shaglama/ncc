/* npkcee: -std=gnu17 */
// What GCC's other collections of tests ask for.
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>

// A built-in function's name without its first part is free, right where it's called.
static int same_names(int a, int b) {
    int toascii = __builtin_toascii(a), isascii = __builtin_isascii(toascii) != 0;
    { int isascii = __builtin_isascii(b) != 0; toascii += isascii; }
    return toascii + isascii;
}

// What's between ( and ) runs once, whatever type it's worked out to point at.
static int count;
static int once(void) { count++; return 0; }
static void variable(int s) {
    int grid[s][s], other[s][s];
    int (*_Atomic p)[s] = &grid[0];
    int (*_Atomic *q)[s] = &p;
    int (*b)[s] = kill_dependency(++p);
    int (*expected)[s] = &other[0];
    printf("%d", (int)(b - grid));
    atomic_store(q + once(), &grid[2]);
    printf(" %d", (int)(atomic_load(q + once()) - grid));
    printf(" %d", (int)(atomic_exchange_explicit(q + once(), &grid[1], memory_order_seq_cst) - grid));
    printf(" %d", atomic_compare_exchange_strong(q + once(), &expected, &grid[0]));
    printf(" %d", (int)(expected - grid));
    printf(" %d", atomic_compare_exchange_weak_explicit(q + once(), &expected, &grid[3], memory_order_seq_cst, memory_order_relaxed) || 1);
    printf(" %d\n", count);
}

// An operand with a + is counted twice, and the second one is after all the others.
static unsigned numbered(unsigned a, unsigned b) {
    __asm__("addl %1, %0\n\tleal 1(%q2), %k3" : "+r"(a), "+r"(b));
    __asm__("addl %1, %k3" : "+r"(a) : "r"(b), "r"(b));
    return a ^ b;
}
static int by_name(int a, int b) {
    int x, y;
    __asm__("incl %k[one]\n\tdecl %k[two]" : [one] "=r,r"(x), [two] "=r,m"(y) : "[one],[one]"(a), "[two],[two]"(b));
    return x * y;
}

// All of it is assembly.
__attribute__((naked)) long sum_of(long a, long b) { __asm__("leaq (%rdi,%rsi), %rax\n\tret"); }
struct big { long v[4]; };
__attribute__((naked, used)) struct big fill(int a, struct big b) { __asm__("movq %rdi, %rax\n\tmovl $7, (%rdi)\n\tret"); }

typedef union { } nothing __attribute__((transparent_union));
static int takes_nothing(nothing n, int a) { return a + (int)sizeof n; }

// What's known of text before the program starts.
_Static_assert(__builtin_strlen("abc") == 3 && __builtin_strcmp("abc", "abd") < 0 && !__builtin_memcmp("ab", "ab", 3), "text");
_Static_assert(__builtin_classify_type(1.0f + 1i) == 9, "a complex number");
static char as_long[__builtin_strlen("four")];

// Nobody can say of a pointer that it's constant, whatever the optimizer finds.
static inline __attribute__((always_inline)) int is_known(char *p) { return __builtin_constant_p(p); }

// `packed` twice over, in two ways.
#pragma pack(push, 2)
struct __attribute__((packed)) twice { char a; int b : 4; int c : 32; };
struct once { char a; int __attribute__((packed)) b : 4; };
#pragma pack(pop)

static const char *where(void) { return __builtin_FILE(); }
static int line = __builtin_LINE();

int main(void) {
    printf("%d\n", same_names(300, 200));
    variable(4);
    printf("%u %d\n", numbered(3, 4), by_name(10, 21));
    struct big b = { { 1, 2, 3, 4 } };
    printf("%ld %d\n", sum_of(40, 2), (int)fill(1, b).v[0]);
    printf("%d\n", takes_nothing((nothing){ }, 5));
    printf("%s %d %s %d\n", strrchr(where(), '/') ? strrchr(where(), '/') + 1 : where(), line, __builtin_FUNCTION(), __builtin_LINE());
    __builtin_cpu_init();
    printf("%d %d\n", __builtin_cpu_supports("sse2") != 0, __builtin_cpu_supports("cmov") && !__builtin_cpu_supports("xop"));
    printf("%d %d %d %d %d\n", (int)sizeof as_long, is_known(0), is_known("abc"), (int)_Alignof(struct twice), (int)sizeof(struct once));
#if 0 ? 3, 4 : 2
    puts("a comma");
#endif
#ifdef defined
    puts("no");
#endif
#define HAS(x) __has_include(x)
#define STDIO <stdio.h>
#if !HAS(<stdio.h>) || !HAS("stdio.h") || HAS(<no/such.h>) || !HAS(STDIO) || !__has_include(STDIO) || HAS(<stdio.h>) + 1 != 2
    puts("no");
#endif
#define UNUSED unused
#if !__has_attribute(UNUSED)
    puts("no");
#endif
    return 0;
}
