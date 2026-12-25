/* npkcee: -std=c23 */
// #embed: the bytes of a file, as numbers in a list.
#include <stdio.h>
#include <string.h>
#define F "bytes.bin"
static const unsigned char all[] = {
#embed F
};
static char some[300] = { 1, [20] =
#embed F limit(100) prefix(7,) suffix(, 8, 9)
, 5 };
static int wide[] = {
#embed F limit(40)
};
static struct { short n; signed char d[30]; int after[3]; } rec = {
#embed F limit(33) prefix(-2,)
};
static unsigned char none[] = {
#embed F limit(0) if_empty(1, 2, 3)
};
static int nothing[] = { 4
#embed F limit(0) prefix(, 9) suffix(, 9)
}, only[] = {
#embed F limit(1) if_empty(3, 4)
};
static char two[2][20] = {
#embed F limit(35)
};
static int sum(int a, int b, int c) { return a * 10000 + b * 100 + c; }
int main(void) {
    unsigned char here[] = {
#embed F limit(200)
    , 0 };
    unsigned h = 0;
    for (size_t i = 0; i < sizeof all; i++) h = h * 31 + all[i];
    printf("%zu %u\n", sizeof all, h);
    h = 0; for (size_t i = 0; i < sizeof some; i++) h = h * 31 + (unsigned char)some[i]; printf("%u %d %d %d %d\n", h, some[0], some[20], some[21], some[122]);
    h = 0; for (size_t i = 0; i < sizeof here; i++) h = h * 31 + here[i]; printf("%zu %u\n", sizeof here, h);
    printf("%zu %d %d\n", sizeof wide, wide[0], wide[39]);
    printf("%d %d %d %d %d %d\n", rec.n, rec.d[0], rec.d[29], rec.after[0], rec.after[1], rec.after[2]);
    printf("%zu %d; %d %d %d\n", sizeof none, none[2], two[0][19], two[1][0], two[1][14]);
    printf("%d %d\n", sum(
#embed F limit(3)
    ),
#embed F limit(1)
    );
    printf("%zu %zu %d\n", sizeof nothing, sizeof only, only[0]);
    return 0;
}
