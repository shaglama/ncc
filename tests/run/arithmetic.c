// Integers of every size: what they're promoted to, how they go round, and what the operators do.
#include <stdio.h>
#include <limits.h>
static signed char sc = -100; static unsigned char uc = 200; static short sh = -30000; static unsigned short us = 60000;
static int i = -2000000000; static unsigned u = 4000000000u; static long l = -9000000000000000000; static unsigned long ul = 18000000000000000000u;
static __int128 big = (__int128)1 << 100; static unsigned __int128 ubig = ~(unsigned __int128)0; static _Bool b = 1;
static void p(const char *what, __int128 v)
{
    char t[50]; int n = 49; unsigned __int128 a = v < 0 ? -(unsigned __int128)v : v;
    t[49] = 0;
    do t[--n] = '0' + (int)(a % 10); while (a /= 10);
    printf("%-18s %s%s\n", what, v < 0 ? "-" : "", t + n);
}
#define P(x) p(#x, (x))
int main(void)
{
    P(sc + uc); P(uc + uc); P(uc * us); P(sh - us); P(-uc); P(~uc); P(~us); P(!uc); P((signed char)(sc - 100)); P((unsigned char)(uc + 100));
    P((short)us); P((unsigned short)sh); P((unsigned)i); P((int)u); P((long)u); P((long)i); P((unsigned long)i); P((int)l); P((unsigned)ul); P(u + i);
    P(u + 1000000000); P(l + ul); P(i / 7); P(i % 7); P(i / -7); P(i % -7); P(u / 7); P(u % 7); P(l / 1000); P(l % 1000); P(ul / 10); P(ul % 10);
    P(sc >> 2); P(uc >> 2); P(i >> 3); P(u >> 3); P(l >> 40); P(ul >> 40); P(uc << 4); P(u << 4); P(1L << 62); P(ul << 3); P(sh >> 15);
    P(i & u); P(i | 1); P(i ^ u); P(sc & 0xff); P(uc ^ sc); P(-1 < 0u); P(-1L < 0u); P(sc < uc); P(sh < us); P(l < ul); P(i == (int)u);
    P(big); P(big + 1); P(-big); P(big * 3 / 7); P(big % 1000007); P(big >> 90); P(big >> 64); P((long)big); P((unsigned char)(big >> 97)); P((big | 5) & 15);
    P(ubig >> 1); P(ubig / 3 >> 1); P(ubig % 1000); P(ubig > (unsigned __int128)big); P(-big >> 3); P(-big / 3); P(-big % 1000);
    P(b + b); b += 5; P(b); b = 0.25; P(b); b = 0; P(b); b--; P(b); b ^= 1; P(b); P((_Bool)256); P((_Bool)0.0); P((_Bool)&b);
    sc = 127; sc++; P(sc); uc = 255; uc++; P(uc); uc--; P(uc); sh = -32768; sh--; P(sh); sc = 100; sc += 100; P(sc); uc = 3; uc *= 100; P(uc); uc = 7; uc <<= 6; P(uc);
    u = 5; u -= 6; P(u); u /= 2; P(u); u %= 1000; P(u); i = 17; i /= -5; P(i); i = -17; i %= 5; P(i); i = -17; i >>= 2; P(i); i = 10; i *= 2.55; P(i); uc = 10; uc /= 0.3; P(uc);
    i = 5; P(i++ + 10); P(i); P(++i); P(i--); P(--i); P(-i - -i); P(+uc); P(- -i); P((i, i + 1)); P(sizeof(uc + uc)); P(sizeof(char)); P(sizeof 'a'); P(sizeof(1 ? uc : 1L));
    P(INT_MAX); P(INT_MIN); P(LONG_MIN); P(CHAR_MIN); P(UCHAR_MAX); P(ULONG_MAX); P(1 ? -1 : 1u); P(5 > 3 > 1); P(1 + 2 * 3 - 4 / 2 % 3 << 1 & 0xff ^ 3 | 8);
}
