/* npkcee: -w */
// Designators that go into what has a value already: a string keeps the rest of itself (DR 253).
#include <stdio.h>
#include <wchar.h>
typedef __CHAR16_TYPE__ c16;
struct A { int B; short C[2]; };
struct A g[] = { 0, 1, 2, [2].C[1] = 12, 13, 14 };
struct A f[] = { 0, 1, 2, [2].C = 11, 12, 13 };
union D { int E; double F; struct A G; } j[] = { [4] = 1, [4].F = 1.0, [1].G.C[1] = 4 };
struct H { char I[6]; int J; } k[] = { { { "foo" }, 1 }, [0].I[0] = 'b' };
struct H n[] = { { { "foo" }, 1 }, [0].I = { "a" }, [0].J = 2 };
struct H k2[] = { { "foo", 1 }, [0].I[0] = 'b' };
struct K { wchar_t L[6]; int M; } l[] = { { { L"foo" }, 1 }, [0].L[2] = L'x', [0].L[4] = L'y' };
struct { c16 s[2]; } a[] = { u"ff", [0].s[0] = u'x', [1] = u"\u1234\u4567", [1].s[0] = u'\u89ab' };
struct { c16 s[2]; } a2[] = { [1] = {u"\u1234\u4567"} };
#define P(x) { printf(#x ":"); for (int i=0;i<sizeof x;i++) printf(" %02x", ((unsigned char*)&x)[i]); puts(""); }
struct { char t[12]; } s1[] = {{"abcdef"}, [0].t[3]=33, [0].t[8]=34}, s2[] = {{"abcdef"}, [0].t[1 ... 3]=33}, s3[] = {{"abcdef"}, [0].t[1]=33,33}, s5[]={{"abc"},{"def"},[0 ... 1].t[0]=33}, s4[]={{"abcdef"}, [0].t[8]=34, [0].t[2]=1};
int main(void)
{
    P(s1) P(s2) P(s3) P(s4) P(s5)
    P(g) P(f) P(j) P(k) P(n) P(k2) P(l) P(a) P(a2)
 struct H k3[] = { { { "foo" }, 1 }, [0].I[0] = 'b' }; P(k3) char big[]="hello world, this is long"; (void)big; struct { char t[30]; } v[] = {{"hello world, this is long"}, [0].t[3]=33, [0].t[28]=34, [0].t[4 ... 6] = 46}; P(v) }
