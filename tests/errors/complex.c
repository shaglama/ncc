_Complex double z, w;
_Complex _Bool wrong_one;                       //~ error SYN-011
_Complex void wrong_two;                        //~ error SYN-011
double _Imaginary wrong_three;                  //~ error SYN-013
struct s { int a; } s;
int array[3];
int f(int *p)
{
    int n = z < w;                              //~ error TYP-020
    z = z % 2;                                  //~ error TYP-020
    z = z & w;                                  //~ error TYP-020
    z <<= 1;                                    //~ error TYP-020
    p = z;                                      //~ error TYP-002
    p = (int *)z;                               //~ error TYP-031
    z = (_Complex double)p;                     //~ error TYP-031
    s = z;                                      //~ error TYP-002
    n = array[z];                               //~ error TYP-*
    n = __real__ s;                             //~ error TYP-014
    __real__ (z + w) = 1;                       //~ error TYP-025
    n = __real__ p;                             //~ error TYP-014
    switch (z) { default: ; }                   //~ error TYP-*
    z = __builtin_complex(1, 2.0);              //~ error TYP-167
    p = p + z;                                  //~ error TYP-020
    return n ? z : p;                           //~ error TYP-024
}
_Complex double from_a_call = 1.0 + f(0);       //~ error CEV-003
