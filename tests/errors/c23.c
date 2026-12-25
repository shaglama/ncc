/* npkcee: -std=c23 */ // Mistakes that only C23 has room for.
int f(void) { constexpr int x; return 0; } //~ error CEV-004
int g(void) { constexpr int x = f(); return 0; } //~ error CEV-004
#embed "c23.c" limit(3          //~ error PP-041
int one = {
#embed "c23.c" prefix(1, (2)    //~ error PP-061
};
#embed "c23.c" suffix([1        //~ error PP-061
#embed "c23.c" limit(-1)        //~ error PP-063
[[123]] int oddly;             //~ error SYN-003
