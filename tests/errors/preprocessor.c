// What's wrong with the directives and macros on these lines, and nothing else is.
#define A 1
#define A 2                     //~ warning PP-008
#undef A B                      //~ warning PP-001
#define defined 1               //~ error PP-007
#define 3                       //~ error PP-006
#undef "x"                      //~ error PP-006
#line x                         //~ error PP-009
#define TWO(a, b) a b
int a1[TWO(1)];                 //~ error PP-013 TYP-101
int a2[] = { TWO(1, , 2) };     //~ error PP-013
int a3[] = { TWO(1,) };
#define SAME(a, a) a            //~ error PP-020
#define BAD(a b) a              //~ error PP-021
#define FIRST(a) ## a           //~ error PP-022
#define LAST(a) a ##            //~ error PP-027
#define STRING(a) # b           //~ error PP-026
#define FIXED(a) __VA_ARGS__    //~ warning PP-025
#define GLUE(a, b) a ## b
int GLUE(+, /);                 //~ error PP-018 SYN-*
#define OPT(...) __VA_OPT__(__VA_OPT__(a)) //~ error PP-023
#define OPT2(...) __VA_OPT__ a  //~ error PP-024
#define OPT3(...) __VA_OPT__(a  //~ error PP-028
#nonsense                       //~ error PP-029
#warning be careful             //~ warning PP-019
#error this is wrong            //~ error PP-017
#include                        //~ error PP-003
#else                           //~ error PP-011
#endif                          //~ error PP-011
#if 1
#else
#else                           //~ error PP-010
#elif 1                         //~ error PP-010
#endif
#if 1 +                         //~ error PP-047
#endif
#if (1                          //~ error PP-041
#endif
#if 1 2                         //~ error PP-050
#endif
#if 1 / 0                       //~ error PP-048
#endif
#if 0 && 1 / 0
#endif
#if 1 ? 2                       //~ error PP-049
#endif
#if 1.5                         //~ error PP-045
#endif
#if 99999999999999999999999     //~ error PP-046
#endif
#if defined 3                   //~ error PP-040
#endif
#if defined(A                   //~ error PP-041
#endif
#if __has_include               //~ error PP-042
#endif
#if __has_include(3)            //~ error PP-043
#endif
#ifdef                          //~ error PP-006
#endif
#pragma pack(3)                 //~ warning PP-032
#pragma pack(pop)               //~ warning PP-033
#pragma pack 1                  //~ warning PP-031
#pragma push_macro(A)           //~ warning PP-030
_Pragma(3)                      //~ error PP-016
#ifdef A it's a lone quote      //~ warning PP-001
#endif it's                     //~ warning PP-001
#embed 3                        //~ error PP-062
#embed <stdio.h> what(3)        //~ error PP-060
int fine;
