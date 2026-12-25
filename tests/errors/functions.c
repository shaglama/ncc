// Functions whose bodies, parameters or returns aren't right.
struct later;
struct later f1(void) { }       //~ error TYP-151
int f2(struct later x) { return 0; } //~ error TYP-142
int f3(void) { return 0; }
int f3(void) { return 0; }      //~ error TYP-150
int f4(int) { return 0; }
int f5(a, b) int a; int c; { return a; } //~ error TYP-149
void f6(void) { return 1; }     //~ warning TYP-134
int f7(void) { return; }        //~ warning TYP-135
int f8(int n) { static int a[n]; return a[0]; } //~ error TYP-144
int f9(int n) { int a[n] = { 1 }; return a[0]; } //~ error TYP-147
int f10(void) { extern int x = 1; return x; } //~ error TYP-143
int f11(void) { static int g(void); return g(); } //~ error TYP-140
int f12(void) { int a; int a; return a; } //~ error TYP-041
int f13(int a) { int a = 1; return a; } //~ error TYP-041
int f14(void) { void v; return 0; } //~ error TYP-141
int f15(void) { struct later v; return 0; } //~ error TYP-142
int f16(void) { int a[]; return 0; } //~ error TYP-142
int n;
int f17[n];                     //~ error TYP-084
int f18(void) { int x __attribute__((cleanup(none))); return 0; } //~ error TYP-146
int f19(void) { int x __attribute__((section("here"))); return 0; } //~ warning TYP-145
const char *outside = __func__; //~ warning TYP-102
struct vla { int a; } f20(int k) { struct { int a[k]; } s; return (struct vla){ 0 }; } //~ error TYP-061
typedef union { int *i; char *c; } any __attribute__((transparent_union)); int f21(any);
int f22(double *d) { return f21(d); } //~ error TYP-002
int f23(int i) { return f21(i); } //~ error TYP-002
int fine(void) { return f4(3); }
