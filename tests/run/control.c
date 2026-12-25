// Every way that a function has to go somewhere else.
#include <stdio.h>
static int duff(char *to, const char *from, int count)
{
    int n = (count + 7) / 8, turns = 0;
    switch (count % 8) {
    case 0: do { *to++ = *from++;
    case 7:      *to++ = *from++;
    case 6:      *to++ = *from++;
    case 5:      *to++ = *from++;
    case 4:      *to++ = *from++;
    case 3:      *to++ = *from++;
    case 2:      *to++ = *from++;
    case 1:      *to++ = *from++;
                 turns++;
            } while (--n > 0);
    }
    return turns;
}
static const char *which(long n)
{
    switch (n) {
    case -5: return "minus five";
    case 0: return "zero";
    case 1: case 2: return "one or two";
    case 10 ... 19: return "ten to nineteen";
    case 'a': return "a";
    case 1L << 40: return "large";
    default: return "other";
    }
}
static int falls(int n)
{
    int r = 0;
    switch (n) { case 1: r += 1; case 2: r += 10; break; default: r += 100; case 3: r += 1000; }
    return r;
}
static int unsigned_switch(unsigned char c) { switch (c) { case 200: return 1; case 255: return 2; } return 3; }
static int jumps(int n)
{
    static void *table[] = { &&add, &&twice, &&stop };
    int v = 1, at = 0;
    const char *code = "ATATTAS";
next:
    goto *table[code[at++] == 'A' ? 0 : code[at - 1] == 'T' ? 1 : 2];
add: v += n; goto next;
twice: v *= 2; goto next;
stop: return v;
}
static int back(void) { int i = 0; again: if (++i < 10) goto again; { goto in; } while (i < 0) { in: i += 100; } return i; }
static int fact(int n) { return n < 2 ? 1 : n * fact(n - 1); }
static int even(int); static int odd(int n) { return n == 0 ? 0 : even(n - 1); } static int even(int n) { return n == 0 ? 1 : odd(n - 1); }
static int nothing_after(int n) { for (;;) { if (n > 5) return n; n++; } }
int main(void)
{
    char to[30] = ""; int t = duff(to, "abcdefghijklmnopqrstuvwxyz", 19);
    printf("%d %s\n", t, to);
    for (long n = -5; n < 22; n += 3) printf("%s, ", which(n)); printf("%s %s\n", which(97), which(1099511627776));
    for (int i = 0; i < 5; i++) printf("%d ", falls(i)); puts("");
    printf("%d %d %d\n", unsigned_switch(200), unsigned_switch(-1), unsigned_switch(0));
    printf("%d %d %d %d%d %d\n", jumps(3), back(), fact(10), even(10), odd(7), nothing_after(0));
    int i, j, n = 0;
    for (i = 0, j = 10; i < j; i++, j--) { if (i == 2) continue; if (i == 4) break; n += i * j; } printf("%d %d %d\n", i, j, n);
    while (1) { while (1) { if (n-- < 0) break; } break; } printf("%d\n", n);
    do { n++; if (n == 3) continue; if (n > 7) break; } while (n < 100); printf("%d\n", n);
    do n = 5; while (0); if (n) if (n == 4) puts("four"); else puts("else goes with the inner if");
    for (int n = 0; n < 2; n++) { int n = 7; printf("%d ", n); } printf("%d\n", n);
    for (;;) { break; } ; ; {} { int n = 1; { int n = 2; { extern int main(void); } printf("%d", n); } printf("%d\n", n); }
    switch (3) { int k; case 3: k = 4; printf("%d\n", k); } switch (1) default: puts("default only"); switch (1) { } switch (2) case 1: puts("no");
    int s = 0; for (int a = 0; a < 3; a++) for (int b = 0; b < 3; b++) { if (b == a) goto next; s += 10 * a + b; next:; } printf("%d\n", s);
    int k = 0; k = k++ < 5 && k++ < 1 || k++ > 1; printf("%d\n", k); k = 0; (k = 1) || (k = 2); 0 && (k = 3); printf("%d ", k); printf("%d\n", (k = 4, k + 1));
    printf("%d %d\n", 1 ? 2 ? 3 : 4 : 5, 0 ?: 7); printf("%s\n", (const char *[]){ "a", "b" }[1]);
}
