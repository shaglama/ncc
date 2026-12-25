/* Correct C that Clang 20.1.8 gets wrong at -O1 and above: it should print 42. See FINDINGS.md. */
#include <stdarg.h>
#include <stdio.h>
static int first(int n, ...)
{
    va_list v, w;
    va_start(v, n);
    va_copy(w, v);
    va_end(v);
    int r = va_arg(w, int);
    va_end(w);
    return r;
}
int main(int argc, char **argv) { (void)argv; printf("%d\n", first(argc, 42)); return 0; }
