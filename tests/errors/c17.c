/* npkcee: -std=c17 */ // What C17 doesn't have, and C23 does.
int f(...);                     //~ error SYN-044
int g() { return 0; }
int h(void) { return g(1, 2); }
extern int k1(int (*)[]); extern int k1(int (*)[0]);
extern int k1(int (*)[4]);      //~ error TYP-043
extern int k2(); extern int k2(int, ...);       //~ error TYP-043
extern int k3(int, ...); extern int k3();       //~ error TYP-043
extern int k4(); extern int k4(char);           //~ error TYP-043
extern int k5(); extern int k5(float (*)(short), int, double *);
__float128 wide;                //~ error SYN-014
constexpr int a = 1;            //~ warning SYN-015 error SYN-001
