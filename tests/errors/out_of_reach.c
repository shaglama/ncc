// What a jump can't go into, and what only a variable that lasts can start with.
struct tail { int n; int all[]; };
struct around { struct tail t; };
struct tail fine = { 2, { 1, 2 } }, empty = { 1, {} };
struct around none = { { 1, {} } };
struct around nested = { { 1, { 2 } } };        //~ error TYP-127
struct tail many[] = { { 1, { 2 } }, { 2 } };   //~ error TYP-127
struct { struct tail t; int after; } before = { .t.all[1] = 3 };        //~ error TYP-127
int restrict no_pointer;                        //~ error TYP-053
int *restrict pointer;
struct bits { int few : 3; } bits;
typeof(bits.few) as_few;                        //~ error TYP-113
int jumps(int n)
{
    goto in;                                    //~ error SYN-055
    int row[n];
in: row[0] = 1;
    goto in;
    if (n > 3) goto out;
    {
        typedef int (*rows)[n];
again:  n++;
        if (n < 9) goto again;
    }
    goto again;                                 //~ error SYN-055
out:
    switch (n) {
    case 1:;
        int kept[3];
    case 2:;
        int more[n];
    case 3:                                     //~ error SYN-055
        more[0] = 0;
        break;
    default:                                    //~ error SYN-055
        kept[0] = 0;
    }
    n = ({ inner: n--; if (n > 100) goto inner; if (n > 50) goto out; n; });
    goto inner;                                 //~ error SYN-055
    struct tail own = { 1, { 2, 3 } };          //~ error TYP-128
    static struct tail kept_one = { 1, { 2, 3 } };
    struct tail *p = &(struct tail){ 1, { 2 } };        //~ error TYP-128
    return own.n + kept_one.n + p->n;
}
_Alignas(1) int less;                           //~ error TYP-054
struct { _Alignas(2) long less; _Alignas(16) long more; } aligned;      //~ error TYP-054
_Alignas(1) _Alignas(8) int enough;
typedef struct { char c[5]; } odd __attribute__((aligned(4)));
odd one, in_a_row[2];                           //~ error TYP-088
int promised(int, int);
int promised(a) int a; { return a; }            //~ error TYP-043
const int fixed_one = 1;
void written(void) { __asm__("" : "=m"(fixed_one)); }   //~ error SYN-051
void modified(int n) { typedef int row[n]; extern row *gives(void); }   //~ error TYP-087
enum small : unsigned char { TOO_MUCH = 256 };  //~ error TYP-073
