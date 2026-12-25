// Mistakes that npkcee took without a word, until GCC's larger collection of tests asked about them.
float a_float;
int an_int;
int numbers[4];
_Atomic int guarded[4];
enum not_yet;
extern enum not_yet unknown;
void takes(int n);
enum plain;
enum plain : int;                       //~ error TYP-074
enum stored : long;
enum stored { FIRST };                  //~ error TYP-074
enum none { };                          //~ error SYN-002
int square[2][2] = { [0][0] 1 };        //~ error SYN-001
struct one { int a; } named = { .a 1 }; //~ error SYN-001
int row[2] = { [0] 1 };
void (*pointer)(void);
void promised(int n);
void promised(n) long n; { }            //~ error TYP-043
void passed(double d);
void passed(d) float d; { }
int stranger(void) __attribute__((weakref("other")));   //~ error TYP-137
static int friend(void) __attribute__((weakref("other")));

long uses(int i, int n)
{
    const int fixed = 0;
    __asm__("" : : "m"(numbers[1]), "rm"(i + 1));
    __asm__("" : : "m"(i + 1));         //~ error SYN-051
    __asm__("" : : "m"(&i));            //~ error SYN-051
    __asm__ volatile volatile("");      //~ error SYN-054
    __asm__ volatile inline("");
    __atomic_load_n((enum not_yet *)0, 0);      //~ error TYP-165
    takes(unknown);                     //~ error TYP-001
    pointer[0];                         //~ error TYP-114
    0[pointer];                         //~ error TYP-114
    goto *n;                            //~ error TYP-136
    __builtin_add_overflow(i, n, &fixed);       //~ error TYP-163
    i = sizeof(enum not_yet);           //~ error TYP-112
    n = &guarded[1] - &numbers[0];      //~ error TYP-032
    return &a_float - &an_int;          //~ error TYP-032
}

// What nobody is to use any more.
void gone(void) __attribute__((unavailable("since version 2")));
int gone_too __attribute__((__unavailable__));
__attribute__((unavailable)) void also_gone(void) { gone(); }
void late(double d, long x)
{
    gone();                     //~ error TYP-179
    gone_too++;                 //~ error TYP-179
    __builtin_expect_with_probability(x, 1, d);     //~ error TYP-180
    __builtin_expect_with_probability(x, 1, 0.5);
}
