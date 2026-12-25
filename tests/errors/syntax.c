// Text that isn't C, one mistake to a function: what comes after is still understood.
int f1(void) { return 1 }       //~ error SYN-*
int f2(void) { return (1; }     //~ error SYN-*
int f3(void) { if 1 return 2; } //~ error SYN-*
int f4(void) { int 3x; }        //~ error SYN-*
int f5(void) { do ; while (1) } //~ error SYN-*
int f6(void) { a[1; }           //~ error SYN-* error TYP-*
int f7(void) { return 1 +; }    //~ error SYN-*
int f8(void) { return @; }      //~ error SYN-*
int f9(int a b);                //~ error SYN-*
int f10(void) { for (;;; ) ; }  //~ error SYN-* SYN-*
struct { int a } s1;            //~ warning SYN-001
enum { A, , B } s2;             //~ error SYN-*
int f11(void) { else ; }        //~ error SYN-*
int = 3;                        //~ error SYN-*
int f12(void) { return sizeof(int) 3; } //~ error SYN-*
int fine(void) { return missing; } //~ error TYP-101
