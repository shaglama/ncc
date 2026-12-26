/* npkcee: -std=gnu17 */
// What nothing else here asks for.
#define TEXT(x) #x
const char *s = TEXT(\);          //~ warning PP-034
#embed "seldom.c" prefix(1, 2     //~ error PP-061
enum numbers { FIRST, 2 };        //~ error SYN-002
enum fine { SECOND };
struct unknown;
struct unknown gives(void);
int size = sizeof(int static);   //~ error SYN-017
int called = sizeof(int name);   //~ error SYN-022
int not_a_type = sizeof(static int);        //~ error SYN-017
int nothing = +;                          //~ error SYN-032
auto int automatic(void);         //~ error SYN-*
register int registered(void);    //~ error SYN-060
register int outside;             //~ error SYN-062
typedef int number;
typedef long number;              //~ error TYP-040
int thing;
int thing(void);                  //~ error TYP-042
static int inside;
int inside;                       //~ error TYP-045
int uses(int n, ...)
{
    __builtin_va_list l;
    __builtin_va_start(l, n);
    __builtin_va_arg(l, struct unknown);    //~ error TYP-106
    gives();                                //~ error TYP-110
    (void)(void){ 0 };                      //~ error TYP-126
    (struct unknown){ 0 };                  //~ error TYP-126
    __builtin_va_end(l);
    return SECOND;
}
static __attribute__((weak)) int mine;      //~ error TYP-178
int far(int) __attribute__((ms_abi));       //~ error TYP-052
struct __attribute__((ms_struct)) laid { char a; long b : 3; };      //~ error TYP-052
struct __attribute__((scalar_storage_order("big-endian"))) other_way { int a; };         //~ error TYP-052
struct __attribute__((scalar_storage_order("little-endian"))) same_way { int a; };
__attribute__((naked)) void nothing_on(void) { __asm__("ret"); }     //~ error TYP-052
struct no_type { a; };                      //~ error SYN-015
int in_brackets((void));                    //~ error SYN-015
int with_linkage;
int beside(int n) {
    extern int with_linkage;
    int with_linkage = 1;                   //~ error TYP-041
    int beside_too(void);
    int beside_too = 1;                     //~ error TYP-041
    { extern int with_linkage; { int with_linkage = 2; n += with_linkage; } }
    for (int in_a_loop(void); n < 1; ) return 0;       //~ error SYN-056
    { __label__ here, unused; goto here; here: n++; }
    { __label__ nowhere; goto nowhere; }    //~ error SYN-064
    { __label__ gone; goto gone; gone: n++; }
    if (n) goto gone;                       //~ error SYN-064
    return with_linkage + n;
}
