// Functions with "...", va_arg of every kind, and calls with more arguments than there are registers.
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
struct s1 { char c; }; struct s2 { long a, b; }; struct s3 { long a, b, c; }; struct s4 { double x; float y; }; struct s5 { long a; double b; }; struct s6 { float x, y, z; }; struct s7 { long double e; int i; }; struct s8 { __int128 v; };
static void all(const char *kinds, ...)
{
    va_list ap; va_start(ap, kinds);
    for (; *kinds; kinds++) switch (*kinds) {
        case 'i': printf("%d ", va_arg(ap, int)); break; case 'l': printf("%ld ", va_arg(ap, long)); break; case 'd': printf("%g ", va_arg(ap, double)); break; case 'e': printf("%Lg ", va_arg(ap, long double)); break;
        case 'p': printf("%s ", va_arg(ap, char *)); break; case 'q': { __int128 v = va_arg(ap, __int128); printf("%ld:%ld ", (long)(v >> 64), (long)v); break; }
        case '1': printf("%d ", va_arg(ap, struct s1).c); break; case '2': { struct s2 s = va_arg(ap, struct s2); printf("%ld,%ld ", s.a, s.b); break; } case '3': { struct s3 s = va_arg(ap, struct s3); printf("%ld,%ld,%ld ", s.a, s.b, s.c); break; }
        case '4': { struct s4 s = va_arg(ap, struct s4); printf("%g,%g ", s.x, s.y); break; } case '5': { struct s5 s = va_arg(ap, struct s5); printf("%ld,%g ", s.a, s.b); break; } case '6': { struct s6 s = va_arg(ap, struct s6); printf("%g,%g,%g ", s.x, s.y, s.z); break; }
        case '7': { struct s7 s = va_arg(ap, struct s7); printf("%Lg,%d ", s.e, s.i); break; } case '8': { struct s8 s = va_arg(ap, struct s8); printf("%ld ", (long)s.v); break; }
    }
    va_end(ap); puts("");
}
static int vsum(int n, va_list ap) { int s = 0; while (n--) s += va_arg(ap, int); return s; }
static int twice(int n, ...) { va_list a, b; va_start(a, n); va_copy(b, a); int s = vsum(n, a) * 100; s += vsum(n, b); va_end(a); va_end(b); return s; }
static int half(int n, ...) { va_list a; va_start(a, n); vsum(n / 2, a); int s = va_arg(a, int); va_end(a); return s; }
static void format(char *to, const char *how, ...) { va_list a; va_start(a, how); vsprintf(to, how, a); va_end(a); }
static long many(int a, long b, char c, short d, unsigned char e, int f, int g, char h, long i, struct s2 j, int k) { return a + b * 2 + c * 3 + d * 4 + e * 5 + f * 6 + g * 7 + h * 8 + i * 9 + j.a * 10 + j.b * 11 + k * 12; }
static double floats(float a, double b, float c, double d, float e, double f, float g, double h, float i, double j, long double k, int l) { return a + b * 2 + c * 3 + d * 4 + e * 5 + f * 6 + g * 7 + h * 8 + i * 9 + j * 10 + (double)k * 11 + l; }
static struct s3 back(struct s3 a, int n) { a.b += n; return a; } static struct s5 mixed(struct s5 a, struct s4 b, struct s6 c) { return (struct s5){ a.a + (long)b.x, a.b + b.y + c.z }; }
int main(void)
{
    struct s1 a = { 1 }; struct s2 b = { 2, 3 }; struct s3 c = { 4, 5, 6 }; struct s4 d = { 7.5, 8.5f }; struct s5 e = { 9, 10.5 }; struct s6 f = { 1.5f, 2.5f, 3.5f }; struct s7 g = { 4.25L, 11 }; struct s8 h = { 12 };
    all("ildpe", 1, 2L, 3.5, "four", 5.5L); all("iiiiiiiiii", 1, 2, 3, 4, 5, 6, 7, 8, 9, 10); all("dddddddddd", 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0); all("12345678", a, b, c, d, e, f, g, h);
    all("iiii2i2i", 1, 2, 3, 4, b, 5, b, 6); all("ddddddd4d4d", 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, d, 8.0, d, 9.0); all("iiiii5di5", 1, 2, 3, 4, 5, e, 1.5, 6, e); all("iiiiqiq", 1, 2, 3, 4, (__int128)5 << 64 | 6, 7, (__int128)8); all("i8i7e1", 1, h, 2, g, 1.25L, a); all("id", 'c', 1.5f); all("li", (long)(short)-1, (signed char)-2); all("");
    printf("%d %d\n", twice(3, 1, 2, 3), half(6, 1, 2, 3, 4, 5, 6)); char t[50]; format(t, "%5d|%-5s|%05.1f|%c", 42, "ab", 2.25, 'x'); puts(t); printf("%ld\n", many(1, 2, 3, 4, 5, 6, 7, 8, 9, b, 11)); printf("%g\n", floats(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12));
    c = back(c, 10); printf("%ld %ld\n", c.a, c.b); e = mixed(e, d, f); printf("%ld %g\n", e.a, e.b); int (*p)(int, ...) = twice; printf("%d\n", p(2, 5, 6)); printf("%.3Lf %hhd %lld %zu %%\n", 1.5L, 300, 1LL << 50, sizeof t);
}
