// Constraints that npkcee doesn't know, which are looked at last.
int f(int n)
{
    asm("" : "=!"(n));          //~ error SYN-091
    asm("" : "=r"(n) : "?"(n)); //~ error SYN-091
    asm("" : "=r"(n));
    asm("" : "=@ccz"(n));
    asm("" : "=@ccq"(n));       //~ error SYN-091
    { float f; asm("" : "=@ccz"(f)); }      //~ error SYN-093
    asm("" : "=i"(n));          //~ error SYN-091
    asm("" : : "i"(n));         //~ error SYN-093
    asm("%1" : "=r"(n));        //~ error SYN-094
    asm("%[m]" : [n] "=r"(n));  //~ error SYN-094
    asm goto("%l3 %l0" : : : : out); //~ error SYN-094
out:;
    asm("%[n]" : [n] "=r"(n));
    struct { char a[3]; } odd;
    asm("" : "=r"(odd));        //~ error SYN-093
    asm("" : : "r"(odd));       //~ error SYN-093
    asm("" : : "N"(300));       //~ error SYN-093
    asm("" : : "Nr"(300), "g"(odd));
    return n;
}
