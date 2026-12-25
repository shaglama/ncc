// Expressions that don't mean anything.
struct s { int a; int b : 3; const int c; } s, *sp;
struct t { int a; } t;
struct later *lp;
const int k = 1;
int f(int);
int none(void);
int more(int, ...);
void nothing(void);
int a[3];
void *vp;
char *cp;
int *ip;
double d;
void tests(int n, register int r)
{
    n = missing;                //~ error TYP-101
    n = missing2(1);            //~ warning TYP-100
    n = 1 / 0;                  //~ warning TYP-010
    n = 1 % 0;                  //~ warning TYP-010
    n = n << 40;                //~ warning TYP-011
    n = n >> -1;                //~ warning TYP-011
    n = s + 1;                  //~ error TYP-020
    n = -s;                     //~ error TYP-014
    n = ~d;                     //~ error TYP-014
    n = !s;                     //~ error TYP-015
    n = d % 2;                  //~ error TYP-020
    n = cp * 2;                 //~ error TYP-020
    n = *n;                     //~ error TYP-016
    n = *vp;                    //~ error TYP-*
    n = n[n];                   //~ error TYP-*
    ip = &3;                    //~ error TYP-017
    ip = &n++;                  //~ error TYP-017
    ip = &s.b;                  //~ error TYP-018
    ip = (int *)sizeof s.b;     //~ error TYP-111
    ip = (int *)_Alignof(s.b);  //~ error TYP-111
    ip = (int *)__builtin_offsetof(__typeof__(s), b); //~ error TYP-018
    ip = &r;                    //~ error TYP-019
    n = ip == cp;               //~ warning TYP-021
    n = ip == 5;                //~ warning TYP-022
    n = ip < 5;                 //~ warning TYP-022
    vp = n ? ip : cp;           //~ warning TYP-021
    n = n ? s : t;              //~ error TYP-024
    ip = n ? ip : 5;            //~ warning TYP-023
    3 = n;                      //~ error TYP-025
    n + 1 = 2;                  //~ error TYP-025
    f(1) = 2;                   //~ error TYP-025
    a = ip;                     //~ error TYP-026
    k = 2;                      //~ error TYP-027
    s.c = 2;                    //~ error TYP-027
    s = s;                      //~ error TYP-027
    k++;                        //~ error TYP-027
    3++;                        //~ error TYP-025
    n = s->a;                   //~ error TYP-028
    n = sp.a;                   //~ error TYP-029
    n = n.a;                    //~ error TYP-029
    n = s.z;                    //~ error TYP-030
    n = lp->a;                  //~ error TYP-001
    n = (int)s;                 //~ error TYP-031
    t = (struct t)n;            //~ error TYP-031
    ip = (int *)d;              //~ error TYP-031
    n = s;                      //~ error TYP-002
    t = s;                      //~ error TYP-002
    ip = &k;                    //~ warning TYP-003
    ip = cp;                    //~ warning TYP-004
    ip = 5;                     //~ warning TYP-005
    n = ip;                     //~ warning TYP-006
    ip = 0;
    ip = vp;
    n = nothing();              //~ error TYP-002
    n = f();                    //~ error TYP-108
    n = f(1, 2);                //~ error TYP-108
    n = none(1);                //~ error TYP-108
    n = more();                 //~ error TYP-108
    n = f(nothing());           //~ error TYP-*
    n = more(1, nothing());     //~ error TYP-109
    n = n(1);                   //~ error TYP-107
    n = sizeof(struct later);   //~ error TYP-112
    n = sizeof s.b;             //~ error TYP-111
    lp++;                       //~ error TYP-013
    n = lp + 1;                 //~ error TYP-013
    n = _Generic(n, char: 1);   //~ error TYP-105
    n = _Generic(n, int: 1, int: 2); //~ error TYP-104
    n = _Generic(n, default: 1, default: 2); //~ error TYP-103
    n = ({ int x = 1; x; }) + (struct t){ 1 }; //~ error TYP-020
    n = 2147483647 + 1;         //~ warning TYP-012
    __auto_type z = missing3;   //~ error TYP-101
    n = __builtin_va_arg(n, int); //~ error TYP-161
    __builtin_va_list ap;
    __builtin_va_start(ap, n);  //~ error TYP-166
    n = __builtin_isnan(n);     //~ error TYP-162
    n = __builtin_add_overflow(1, 2, 3); //~ error TYP-163
    n = __atomic_load_n(n, 0);  //~ error TYP-164
    __atomic_store_n(sp, s, 0); //~ error TYP-165
    { long other; __atomic_compare_exchange_n(&n, &other, 1, 0, 0, 0); } //~ warning TYP-*
}
int file = ({ 3; });            //~ error SYN-031
int fine;
