/* Correct C that Clang 20.1.8 gets wrong at -O2: it should print -0x0p+0 twice. See FINDINGS.md. */
#include <fenv.h>
#include <stdio.h>
#pragma STDC FENV_ACCESS ON
int main(void) { fesetround(FE_DOWNWARD); double a = 3.0; printf("%a\n", a - a); double b = 3.0, c = 3.0; printf("%a\n", b - c); }
