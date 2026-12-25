/* ncc: -std=c23 */ // Mistakes that only C23 has room for.
int f(void) { constexpr int x; return 0; } //~ error CEV-004
int g(void) { constexpr int x = f(); return 0; } //~ error CEV-004
