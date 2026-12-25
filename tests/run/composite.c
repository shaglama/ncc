/* npkcee: -std=gnu17 */
// Things declared twice, each time with a part of what there's to know; and what few programs have.
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <uchar.h>
extern int list[]; extern int list[3]; extern int list[];
extern int (*to_list)[]; extern int (*to_list)[4]; extern int (*to_list)[];
extern int (*takes)(int (*)[], char (*)[6]); extern int (*takes)(int (*)[5], char (*)[]);
extern long (*older)(); extern long (*older)(double, long); extern long (*older)();
extern int (*deep[])(int (*)[]); extern int (*deep[2])(int (*)[7]);
int list[3] = { 1, 2, 3 }, (*to_list)[4], (*takes)(int (*)[], char (*)[]), (*deep[2])(int (*)[]);
static long halves(double d, long n) { return (long)(d * 2) + n; }
long (*older)() = halves;
static int sized(int (*p)[5], char (*q)[6]) { return (*p)[4] + (*q)[5]; }
enum { SMALL = 2147483647, MIDDLE = 4000000000, LARGE = 5000000000 };
enum { LOW = 1, HIGH = 4000000000 }; enum { INNER = 7000000000, HOLDS = sizeof(enum { ONE = 1, FOUR = 4 }) };
enum { UNDER = -1, OVER = 4000000000 };
struct __attribute__((packed)) last { char c; unsigned a : 3, b : 13; };
struct __attribute__((packed)) lone { char c[2]; int a : 8; };
typedef union { const int *i; const char *c; struct lone *l; } any __attribute__((transparent_union));
static long whatever(any a, int k) { return a.i == 0 ? -1 : k == 0 ? *a.i : k == 1 ? *a.c : a.l->c[1]; }
int main(void) {
    int five[5] = { 0, 0, 0, 0, 40 }; char six[6] = "abcde\2";
    takes = sized;
    // An int goes to a double, as only the second declaration tells.
    printf("%zu %zu %ld %d\n", sizeof list, sizeof *to_list, older(4, 1), takes(&five, &six));
    printf("%zu %d\n", sizeof deep, __builtin_types_compatible_p(__typeof__(*deep), int (*)(int (*)[7])));
    printf("%zu %zu %zu %d %d %d\n", sizeof SMALL, sizeof MIDDLE, sizeof LARGE, MIDDLE > 0, UNDER < 0, OVER > 0);
    printf("%d %d\n", _Generic(LOW, unsigned: 1, int: 2, long: 3), (int)sizeof(FOUR));
    printf("%s %s\n", "\U0001F600\U0010FFFF\u20ac\u00e9", u8"\U00012345");
    printf("%s %zu %zu\n", __func__, sizeof __func__, strlen(__func__));
    volatile double inf = INFINITY, one = 1, none = NAN; volatile long double wide = INFINITY; volatile float narrow = -INFINITY;
    printf("%d%d%d %d%d %d%d%d\n", !!isfinite(inf), !!isfinite(one), !!isfinite(none), !!isfinite(wide), !!isfinite(narrow), !!isnormal(inf), !!isnormal(one), !!isnormal(none));
    static int known[] = { !__builtin_isfinite(__builtin_inf()), !__builtin_isfinite(__builtin_nan("")), !!__builtin_isfinite(0.0), !!__builtin_isfinite(-2.5) };
    printf("%d%d%d%d\n", known[0], known[1], known[2], known[3]);
    char low = -3; short less = -300; _Bool yes = 1; float half = 0.5f;
    printf("%d %d %d %g %ld\n", low, less, yes, half, older(half, less));
    struct lone at = { "xy", 1 }; void *hidden = &less; any direct = { .c = "w" };
    printf("%ld %ld %ld %ld %ld %ld\n", whatever(&five[4], 0), whatever("quick", 1), whatever(&at, 2), whatever(0, 0), whatever(hidden, 1), whatever(direct, 1));
    const char16_t *u = u"\U0001F600z\U0010FFFF"; const char32_t *w = U"\U0001F600";
    printf("%x %x %x %x %x %d %x\n", u[0], u[1], u[2], u[3], u[4], u[5], (unsigned)w[0]);
    // At the very end of what can be read: a bit-field is read with no byte more than it has.
    char *page = mmap(0, 8192, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (page == MAP_FAILED || munmap(page + 4096, 4096)) return 1;
    struct last *p = (struct last *)(page + 4096 - sizeof(struct last)); struct lone *q = (struct lone *)(page + 4096 - 16 - sizeof(struct lone));
    p->a = 5; p->b = 4097; q->a = -7;
    printf("%d %d %d %zu\n", p->a, p->b, q->a, sizeof *p);
    q = (struct lone *)(page + 4096 - sizeof(struct lone)); q->a = 100;
    printf("%d\n", q->a);
    return 0;
}
