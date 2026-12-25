// Statements where they can't be.
struct pair { int a, b; } pair;
int f(int n, int *p)
{
    break;                      //~ error SYN-052
    continue;                   //~ error SYN-052
    switch (n) { continue; }    //~ error SYN-052
    goto nowhere;               //~ error SYN-064
twice:
    n++;
twice:                          //~ error SYN-053
    switch (n) {
    case 1:
    case 1:                     //~ error TYP-132
    case 5 ... 3:               //~ warning TYP-131
    case 0x100000001:           //~ warning TYP-130 error TYP-132
    default:
    default:                    //~ error TYP-132
    case 2 ... 9:
    case 7:                     //~ error TYP-132
    case 2.5:                   //~ error CEV-001
        break;
    }
    switch (2.5) { default:; }  //~ error TYP-133
    if (pair) n++;              //~ error TYP-015
    while (pair) n++;           //~ error TYP-015
    for (; pair;) n++;          //~ error TYP-015
    case 3:;                    //~ error SYN-*
    asm("" : "=r"(3));          //~ error SYN-051
    asm goto("" : : : : twice); //~ error SYN-092
    int g(void) { return 1; }   //~ error SYN-*
    return n;
}
