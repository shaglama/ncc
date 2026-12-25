/* Correct C that Clang 20.1.8 gets wrong at -O2: it should print 1631502336 and 0. See FINDINGS.md. */
#include <stdio.h>
typedef int two __attribute__((vector_size(8)));
static two a = { 372219470, 0 }, b = { (int)2935722001u, (int)2399729023u }, c = { 13, (int)2147483648u };
int main(void)
{
    two x = (b * c) & c;
    b = x;
    x = a * (b << (c & 31));
    for (int i = 0; i < 2; i++) printf(" %ld", (long)x[i]);
    puts("");
    return 0;
}
