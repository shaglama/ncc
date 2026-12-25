/* npkcee: -std=gnu17 */
// How numbers are written, and what type each has.
#include <stdio.h>
#define T(x) _Generic((x), int: "int", unsigned: "unsigned", long: "long", unsigned long: "unsigned long", long long: "long long", \
    unsigned long long: "unsigned long long", float: "float", double: "double", long double: "long double", char: "char", default: "?")
#define SAY(x) printf("%-28s %s %llu\n", #x, T(x), (unsigned long long)(x))
#define SAYF(x) printf("%-28s %s %.17Lg\n", #x, T(x), (long double)(x))
int main(void)
{
    SAY(0); SAY(42); SAY(0x2a); SAY(052); SAY(0b101010); SAY(2147483647); SAY(2147483648); SAY(0x7fffffff); SAY(0x80000000);
    SAY(0xffffffff); SAY(0x100000000); SAY(4294967296); SAY(017777777777); SAY(020000000000); SAY(9223372036854775807);
    SAY(0x7fffffffffffffff); SAY(0x8000000000000000); SAY(0xffffffffffffffff); SAY(1u); SAY(1U); SAY(4294967296u); SAY(1l);
    SAY(1L); SAY(1ul); SAY(1LU); SAY(1ll); SAY(1LL); SAY(1ull); SAY(1llu); SAY(0xffffffffL); SAY(18446744073709551615u);
    SAY('a'); SAY('\n'); SAY('\0'); SAY('\''); SAY('"'); SAY('\\'); SAY('\101'); SAY('\x41'); SAY('\377'); SAY('\xff'); SAY('ab'); SAY('abcd');
    SAY(L'a'); SAY(L'\x1F600'); SAY(u'\u00e9'); SAY(U'\U0001F600'); SAY(L'é');
    SAYF(1.0); SAYF(1.f); SAYF(1.F); SAYF(1.0l); SAYF(1.0L); SAYF(.5); SAYF(5.); SAYF(1e3); SAYF(1E-3); SAYF(1e+3f); SAYF(0x1p4); SAYF(0x1.8p1);
    SAYF(0x.8p1f); SAYF(0xAp-2L); SAYF(3.14159265358979323846); SAYF(3.14159265358979323846f); SAYF(3.14159265358979323846L);
    SAYF(1e-400); SAYF(4.9406564584124654e-324); SAYF(2.2250738585072011e-308); SAYF(1.7976931348623157e308); SAYF(0.1f); SAYF(0.1); SAYF(0.1L);
    SAYF(123456789012345678901234567890.0); SAYF(9007199254740993.0); SAYF(9007199254740992.5); SAYF(16777217.0f);
}
