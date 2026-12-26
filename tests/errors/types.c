/* npkcee: -std=c23 */ // Declarations that say something impossible.
#include <stddef.h>
struct later;
typedef void nothing;
extern struct later e1;
struct later v1;                //~ error TYP-142
struct s1 { int a; int a; };    //~ error TYP-068
struct s2 { struct later x; };  //~ error TYP-062
struct s3 { int f(void); };     //~ error TYP-060
struct s4 { int n[]; int a; };  //~ error TYP-069
struct s5 { int a : 33; };      //~ error TYP-064
struct s6 { int a : 0; };       //~ error TYP-065
struct s7 { double a : 3; };    //~ error TYP-063
struct s8 { int; };             //~ warning TYP-067
struct s9 { int a; struct { int a; }; }; //~ error TYP-066
struct s10 { int a : -1; };     //~ error TYP-064
struct s1 { int b; };           //~ error TYP-071
union s1 *u1;                   //~ error TYP-070
enum e2 { X, Y };
enum e2 { Z };                  //~ error TYP-071
enum { X };                     //~ error TYP-041
enum e3 { P = 99999999999 };
enum e4 : char { Q = 300 };     //~ error TYP-073
enum e5 : double { R };         //~ error TYP-072
int a1[-1];                     //~ error TYP-081
int a2[2.5];                    //~ error TYP-080
int a3[fine_n];                 //~ error TYP-101
void a4[3];                     //~ error TYP-085
int a5(void)[3];                //~ error TYP-087
int a6(void)(void);             //~ error TYP-087
int a7[3](void);                //~ error TYP-085
struct later a8[2];             //~ error TYP-086
int a9[0x7fffffffffffffff];     //~ error TYP-082
int a10[];                      //~ warning TYP-160
int a11[][];                    //~ error TYP-086 warning TYP-160
void v2;                        //~ error TYP-141
nothing v3;                     //~ error TYP-141
int p1(void, int);              //~ error TYP-083
int p2(int, void);              //~ error TYP-083
int p3(static int x);           //~ error SYN-020
int p4(int x, int x);           //~ error TYP-041
int x1;
double x1;                      //~ error TYP-043
int x2 = 1;
int x2 = 2;                     //~ error TYP-148
int x3(void);
double x3(void);                //~ error TYP-043
typedef int x3;                 //~ error TYP-041
int x4(void);
static int x4(void);            //~ error TYP-044
extern int x5;
static int x5;                  //~ error TYP-044
extern _Thread_local int x6;
extern int x6;                  //~ error TYP-046
long short x7;                  //~ error SYN-011
unsigned double x8;             //~ error SYN-011
int char x9;                    //~ error SYN-011
static extern int x10;          //~ error SYN-010
inline int x11;                 //~ error SYN-063
_BitInt(100) x12;               //~ error SYN-012
_Alignas(3) int x13;            //~ error TYP-050
_Alignas(1 << 30) int x14;      //~ error TYP-050
x15;                            //~ error SYN-015
int x16(...);
int x17 __attribute__((mode(ABC))); //~ error TYP-051
int x18 __attribute__((no_such_thing)); //~ warning TYP-052
int x19 __attribute__((vector_size(16)));
_Static_assert(1 == 2, "one isn't two"); //~ error CEV-002
_Static_assert(1 == 1, "one is one");
_Static_assert(x1, "not known"); //~ error CEV-001
int x20 = x1;                   //~ error CEV-003
int *x21 = &x2 + x2;            //~ error CEV-003
constexpr int x22 = 3;
constexpr int x23;              //~ error CEV-004
extern int x24 __attribute__((alias("no_such"))); //~ error TYP-161
size_t offsets = offsetof(struct later, a); //~ error TYP-001
signed float x25;               //~ error SYN-011
unsigned _Bool x26;             //~ error SYN-011
extern int x27[3];
extern int x27[0];              //~ error TYP-043
int fine;

// Of 128 bits, and what an enum can be stored as.
enum wide1 : __int128 { w1 = (__int128)(((unsigned __int128)1 << 127) - 1), w2 };      //~ error TYP-073
enum wide2 : __int128 { w3 = ~(unsigned __int128)0 };                       //~ error TYP-073
enum wide3 : unsigned __int128 { w4 = -1 };                                 //~ error TYP-073
enum wide4 { w5 = (unsigned __int128)1 << 64 };                             //~ error TYP-073
enum wide5 { w6 = 0xFFFFFFFFFFFFFFFF, w7 };                                 //~ error TYP-073
enum wide6 : _BitInt(16) { w8 };                                            //~ error TYP-072
void words(int a[const 3], int b[static 2]);
int words1[const 3];                                                        //~ error SYN-025
void words2(int (*b)[static 2]);                                            //~ error SYN-025
int words3 = sizeof(int[restrict 2]);                                       //~ error SYN-025
void asked(int n) { (void)_Generic(1, int[n]: 1, default: 2); }             //~ error TYP-115
