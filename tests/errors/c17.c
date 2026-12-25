/* ncc: -std=c17 */ // What C17 doesn't have, and C23 does.
int f(...);                     //~ error SYN-044
int g() { return 0; }
int h(void) { return g(1, 2); }
constexpr int a = 1;            //~ warning SYN-015 error SYN-001
