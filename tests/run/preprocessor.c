// Macros and directives.
#include <stdio.h>
#define STR(x) #x
#define XSTR(x) STR(x)
#define CAT(a, b) a ## b
#define XCAT(a, b) CAT(a, b)
#define EMPTY
#define F(x) x + f
#define f(x) F(x)
#define OBJ (1 + 2)
#define LPAREN (
#define SHOW(...) puts(#__VA_ARGS__)
#define LOG(fmt, ...) printf(fmt "\n", ## __VA_ARGS__)
#define NAMED(args...) printf(args)
#define COUNT(...) COUNT_(__VA_ARGS__, 5, 4, 3, 2, 1, 0)
#define COUNT_(a, b, c, d, e, n, ...) n
#define hash_hash # ## #
#define mkstr(a) # a
#define in_between(a) mkstr(a)
#define join(c, d) in_between(c hash_hash d)
#define t(x,y,z) x ## y ## z
#define x 3
#define g(y) y * x
#define EVAL(z) z
#define DEFER(m) m EMPTY
#define self self + 1
#define a_b_c 7
int main(void)
{
    puts(STR(a  +   b)); puts(STR("a\n" 'b' \ )); puts(STR( spaced  out )); puts(XSTR(OBJ)); puts(STR(OBJ)); puts(XSTR(f(1)(2))); puts(XSTR(f(f(1)))); puts(STR()); puts(XSTR(CAT(OB, J))); printf("%d\n", XCAT(a_, b_c));
    puts(XSTR(g(g(2)))); puts(XSTR(self)); puts(XSTR(EVAL(DEFER(g)(1)))); puts(join(x, y)); int CAT(va, lue) = 5; printf("%d %d\n", value, t(1,2,3)); puts(XSTR((t(,4,) t(5,,) t(,,))));
    SHOW(a, b , c); SHOW(); LOG("none"); LOG("%d %d", 1, 2); NAMED("%s\n", "named"); printf("%d %d %d\n", COUNT(a), COUNT(a, b, c), COUNT((a, b), c)); puts(XSTR(EVAL(
        lines
        joined #here)));
#if defined x && x == 3 && !defined(y) && (1 ? 2 : 1 / 0) == 2 && -1 > 0u && 'a' == 97 && (2 || 1 / 0) && 0x10 >> 2 == 4 && ~0 == -1 && 10 % 4 == 2
    puts("the condition holds");
#elif 1 / 0
#error never looked at
#else
    puts("no");
#endif
#if 0
#if 1
#else
#endif
#nonsense 'unclosed
    it's not read
#elif 1
    puts("elif");
#ifndef x
#elif defined(NOPE) || !nope
    puts("nested");
#endif
#else
#endif
#undef x
#ifdef x
    puts("no");
#endif
#define x(a) [a]
    puts(XSTR(x x(1) x (2) x)); puts(XSTR(x(x(x)))); puts(XSTR(x()));
    printf("%d\n", __LINE__); printf("%s\n", __func__); puts(__FILE__ + (sizeof __FILE__ > 15 ? sizeof __FILE__ - 15 : 0));
#line 100 "other.c"
    printf("%d %s\n", __LINE__, __FILE__); printf("%d\n", __LINE__ +
        __LINE__);
#define L __LINE__
    printf("%d\n",
        L);
    puts("tri??/graph"); puts("joi\
ned"); /* a // b */ puts("after"); // /* not \
    puts("no");
    puts("//"); printf("%d\n", 6 /* two */ / 2); int i = 1; i+++i; printf("%d %d\n", i, __COUNTER__ + __COUNTER__); printf("%d %d\n", __STDC__, __STDC_HOSTED__);
#pragma push_macro("x")
#undef x
#define x 9
    printf("%d\n", x);
#pragma pop_macro("x")
    puts(XSTR(x(1)));
#include "included.h"
#include "included.h"
#define NAME "included.h"
#undef INCLUDED_H
#include NAME
    printf("%d\n", included); 
#if 0
/* before it */ #else
    puts("after a comment");
#endif
#if 0
0 #else
    puts("not this");
#endif
#ident "which one it is"
#if __has_include("included.h") && !__has_include(<no/such.h>)
    puts("there");
#endif
    _Pragma("GCC diagnostic push") puts("done"); return 0;
}
