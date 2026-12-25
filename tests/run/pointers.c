// Pointers, arrays, strings, and what goes between them.
#include <stdio.h>
#include <string.h>
#include <stddef.h>
static int a[5] = { 1, 2, 3, 4, 5 }, m[2][3] = { { 1, 2, 3 }, { 4, 5, 6 } }, *pa = a + 2, (*pm)[3] = m, *ends[] = { a, a + 5, &m[1][2] };
static const char *words[] = { "zero", "one", [4] = "four", "five" }, text[] = "hello", padded[8] = "hi", exact[2] = "no", *shared = "shared" + 2;
static char multi[][4] = { "abc", "de", { 'f' } };
static int add(int x, int y) { return x + y; } static int sub(int x, int y) { return x - y; }
static int (*ops[2])(int, int) = { add, &sub }; static int (*pick(int n))(int, int) { return ops[n]; }
static int apply(int f(int, int), int x) { return f(x, 1) + (*f)(x, 1) + (**f)(x, 1); }
static int sum(int n, int v[static 3]) { int s = 0; while (n--) s += *v++; return s; } static int rows(int v[][3], int n) { return v[n][1] + sizeof v[0]; }
static void swap(int *x, int *y) { int t = *x; *x = *y; *y = t; }
struct node { struct node *next; int v; } n3 = { 0, 3 }, n2 = { &n3, 2 }, n1 = { &n2, 1 };
int main(void)
{
    int *p = a, **pp = &p; printf("%d %d %d %d %d %d\n", *p, p[1], *(p + 2), 3[p], **pp, (*pp)[4]);
    printf("%d ", *p++); printf("%d ", *++p); printf("%d ", ++*p); printf("%d ", (*p)++); printf("%d ", *p--); printf("%d %td\n", *p, p - a);
    printf("%td %td %td %d %d\n", &a[4] - &a[1], pa - a, ends[1] - ends[0], *pa, pa[-1]); p = a + 5; p -= 2; p += 1; printf("%d %d %d\n", *p, p > a, p == &a[4]);
    printf("%d %d %d %d %d\n", m[1][2], *(*(m + 1) + 1), pm[1][0], (*pm)[2], **m); printf("%zu %zu %zu %zu %zu\n", sizeof a, sizeof m[0], sizeof *pm, sizeof words / sizeof *words, sizeof multi);
    printf("%td %td\n", (char *)(m + 1) - (char *)m, (char *)&m + 1 - (char *)m); printf("%s %s %d %s\n", words[1], words[5], words[2] == NULL, shared);
    printf("%zu %zu %zu %d %d %c%c\n", sizeof text, sizeof padded, sizeof exact, padded[2], padded[7], exact[0], exact[1]); printf("%s %s %c %d\n", multi[0], multi[1], multi[2][0], multi[2][1]);
    printf("%c %c %zu %s\n", "abc"[1], *"xyz", sizeof "four", "a" "b" "c"); printf("%d\n", (int)strlen("nul\0inside")); printf("%d %d\n", (int)sizeof("nul\0inside"), "\x41""1"[1]);
    printf("%d %d %d %d\n", ops[0](5, 3), pick(1)(5, 3), apply(add, 10), (&add)(1, 2)); printf("%d %d %d\n", sum(5, a), sum(3, m[1]), rows(m, 1));
    swap(&a[0], a + 4); printf("%d %d\n", a[0], a[4]); void *v = a; int *back = v; printf("%d %d\n", *back, *(int *)v); v = (char *)v + 4; printf("%d\n", *(int *)v); printf("%d\n", (int)((char *)(v + 1) - (char *)v));
    int s = 0; for (struct node *n = &n1; n; n = n->next) s = s * 10 + n->v; printf("%d %d\n", s, n1.next->next->v); p = 0; if (!p) puts("null"); if (p == 0 && NULL == p) puts("null again");
    const int *cp = a; int *const pc = a; printf("%d %d\n", *cp, *pc); *pc = 9; printf("%d\n", *cp); long addr = (long)&a[1]; printf("%d %d\n", *(int *)addr, (int)(addr - (long)a)); printf("%d\n", (int)(size_t)&((struct node *)0)->v);
    int local[3] = { 7 }, *lp = local + 3; printf("%d %d %d %td\n", local[0], local[1], local[2], lp - local); int (*whole)[3] = &local; printf("%d %d\n", (*whole)[0], (int)(whole + 1 - &local)); char *q = "abc"; while (*q) putchar(*q++ + 1); putchar('\n');
    unsigned char *bytes = (unsigned char *)&(int){ 0x01020304 }; printf("%d %d %d %d\n", bytes[0], bytes[1], bytes[2], bytes[3]); int *restrict r = a; r[1] = 5; printf("%d %d\n", a[1], (p = a, p[1])); i: printf("%d\n", &&i != 0);
}
