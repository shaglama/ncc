/* npkcee: -std=gnu17 */
// What C99 and C11 added, and what GNU has besides.
#include <stdio.h>
#include <stdlib.h>
#include <stdalign.h>
#include <stdbool.h>
#include <stdnoreturn.h>
#include <string.h>
#include <threads.h>
#define NAME(x) _Generic((x), char *: "char *", const char *: "const char *", int: "int", int *: "int *", double: "double", default: "other")
_Static_assert(sizeof(long) == 8, "long has 8 bytes"); static alignas(64) char wide[3]; static _Thread_local int each = 5; extern inline int doubled(int n) { return n * 2; } static noreturn void stop(void) { puts("stopped"); exit(0); }
static int vla(int n, int a[n][n + 1]) { int s = 0; for (int i = 0; i < n; i++) for (int j = 0; j <= n; j++) s += a[i][j]; return s + (int)sizeof a[0]; }
static int nested_vla(int n) { int total = 0; for (int i = 1; i <= n; i++) { char v[i][3], *p = v[i - 1]; memset(v, i, sizeof v); total += p[2] + sizeof v; } return total; }
static __attribute__((noinline, pure)) int noted(int x) { return x; } static void __attribute__((constructor)) before(void) { each++; puts("before main"); } static void __attribute__((destructor)) after(void) { puts("after main"); }
static void cleaned(int *p) { printf("cleaned %d\n", *p); } static int scoped(int n) { __attribute__((cleanup(cleaned))) int a = n; { __attribute__((cleanup(cleaned))) int b = n + 1; if (n > 5) return b; } for (int i = 0; i < 2; i++) { __attribute__((cleanup(cleaned))) int c = i; if (i) break; } return a; }
static int worker(void *p) { each = *(int *)p; return each * 2; } int renamed(void) __asm__("another_name"); int another_name(void) { return 31; } static int weak_one(void) __attribute__((weakref("nobody_has_this")));
int main(void)
{
    char *s = "x"; const char *cs = s; int i = 3; printf("%s %s %s %s %s\n", NAME(s), NAME(cs), NAME(&i), NAME(1.0), NAME('a')); printf("%s %s\n", NAME(1.0f), _Generic(i, int: _Generic(s, char *: "both", default: "one"), default: "none"));
    printf("%zu %d %d\n", alignof(double), (int)((unsigned long)wide % 64), (int)alignof(wide)); int a[3][4] = { { 1, 2, 3, 4 }, { 5 }, { 6 } }; printf("%d %d\n", vla(3, a), nested_vla(4)); int n = 5; int v[n]; n = 9; for (int k = 0; k < 5; k++) v[k] = k; printf("%zu %zu %d\n", sizeof v, sizeof(int[n]), v[4]); typedef int row[n]; n = 2; row r; printf("%zu %zu\n", sizeof r, sizeof(char[n++])); printf("%d\n", n); int (*pv)[n] = malloc(sizeof(int[4][n])); pv[3][2] = 8; printf("%d %td\n", pv[3][2], &pv[1][0] - &pv[0][0]); free(pv);
    bool b = 5; printf("%d %d\n", b, true + true); printf("%d\n", ({ int t = i * 2; t + 1; })); typeof(i) j = 4; __typeof__(&j) pj = &j; printf("%d\n", *pj); printf("%d\n", doubled(21)); printf("%d\n", scoped(1)); printf("%d\n", scoped(9)); printf("%d\n", noted(3) ?: 4); { __label__ out; if (i) goto out; puts("no"); out: ; } thrd_t t; int res; i = 8; thrd_create(&t, worker, &i); thrd_join(t, &res); printf("%d %d\n", res, each); printf("%d %d\n", renamed(), weak_one == 0);
    void *here = alloca(16); memset(here, 1, 16); printf("%d\n", ((char *)here)[15]); printf("%d\n", (int){ 5 } + (struct { int a; }){ 6 }.a); printf("%s %d\n", __FUNCTION__, __extension__ 1); int case_range = 0; switch (i) { case 5 ... 10: case_range = 1; } printf("%d\n", case_range); void f(int, ...); extern int main(void); printf("%d\n", main != 0); printf("%s\n", u8"utf-8 é"); for (int x = 0, y = 5; x < y; x++, y--) printf("%d%d ", x, y); puts(""); stop();
}
