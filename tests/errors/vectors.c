// Vectors: what doesn't go together.
typedef int v4si __attribute__((vector_size(16))); typedef float v4sf __attribute__((vector_size(16))); typedef int v2si __attribute__((vector_size(8))); typedef signed char v16qi __attribute__((vector_size(16)));
typedef double v2df __attribute__((vector_size(16))); typedef long v2di __attribute__((vector_size(16))); typedef unsigned v4ui __attribute__((vector_size(16)));
struct s { int x; };
typedef int b1 __attribute__((vector_size(12)));        //~ error TYP-169
typedef int b2 __attribute__((vector_size(2)));         //~ error TYP-169
typedef int b3 __attribute__((vector_size(0)));         //~ error TYP-169
typedef int b4 __attribute__((vector_size(1 << 20)));   //~ error TYP-169
typedef struct s b5 __attribute__((vector_size(16)));   //~ error TYP-168
typedef _Bool b6 __attribute__((vector_size(16)));      //~ error TYP-168
typedef long double b7 __attribute__((vector_size(32))); //~ error TYP-168
_Atomic v4si b8;                //~ error SYN-016
_Atomic _Complex double b9; void f9(void) { b9 += 1; }   //~ error SYN-016
_Atomic int b10 __attribute__((vector_size(16)));       //~ error TYP-168
v4si g1 = 1;                    //~ error TYP-002
v4si g2 = { 1, 2, 3, 4, 5 };    //~ warning TYP-121
v4si g3 = { [2] = 1 };          //~ error SYN-041
v4si g4 = (v4si){ 1 } + (v4si){ 2 };                    //~ error CEV-003
int f(v4si a, v4sf f, v2si h, v16qi c, v2di l, int i, long n, double d, float r, struct s s, int *p)
{
    a = a + f;                  //~ warning TYP-170
    a = f;                      //~ warning TYP-170
    a = a + h;                  //~ error TYP-171
    a = h;                      //~ error TYP-002
    a = a << l;                 //~ error TYP-171
    a = a << n;
    f = f * 0.1;                //~ error TYP-172
    f = f * 0.5;
    f = f * d;                  //~ error TYP-172
    f = f * i;                  //~ error TYP-172
    c = c + 200;
    c = c + 300;                //~ error TYP-172
    c = c + i;                  //~ error TYP-172
    a = a + n;                  //~ error TYP-172
    a = a + r;                  //~ error TYP-172
    a = a + 1.0;                //~ error TYP-172
    a = a + s;                  //~ error TYP-172
    a = p + a;                  //~ error TYP-172
    f = f << 1;                 //~ error TYP-020
    f = f % f;                  //~ error TYP-020
    f &= f;                     //~ error TYP-020
    f = ~f;                     //~ error TYP-014
    a += h;                     //~ error TYP-171
    a = !a;                     //~ error TYP-015
    a = a && a;                 //~ error TYP-015 error TYP-015
    if (a) return 1;            //~ error TYP-015
    a = i ? a : 1;              //~ error TYP-024
    a = i ? a : h;              //~ error TYP-024
    a = (v4si)1;                //~ error TYP-031
    h = (v2si)d;                //~ error TYP-031
    d = (double)h;              //~ error TYP-031
    n = (long)h;
    (a + a)[1] = 2;             //~ error TYP-025
    i = i[a];                   //~ error TYP-016
    i = a[r];                   //~ error TYP-173
    a = __builtin_shuffle(a, l);                        //~ error TYP-174
    a = __builtin_shuffle(a, f);                        //~ error TYP-174
    a = __builtin_shuffle(a, f, a);                     //~ error TYP-174
    a = __builtin_shuffle(i, a);                        //~ error TYP-174
    a = __builtin_shuffle(a);   //~ error TYP-160
    a = __builtin_shufflevector(a, a, 0, 1, 2, 8);      //~ error TYP-174
    a = __builtin_shufflevector(a, a, 0, 1, 2, i);      //~ error TYP-174
    a = __builtin_shufflevector(a, f, 0, 1, 2, 3);      //~ error TYP-174
    a = __builtin_shufflevector(a, a, 0, 1, 2);         //~ error TYP-174
    l = __builtin_convertvector(a, v2di);               //~ error TYP-175
    l = __builtin_convertvector(i, v2di);               //~ error TYP-175
    l = __builtin_convertvector(l, int);                //~ error TYP-175
    return 0;
}
