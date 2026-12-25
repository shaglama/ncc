#define X4(x) x x x x
#define X64(x) X4(X4(X4(x)))
#define X4096(x) X64(X64(x))
int a = X4096(X4096(1 +)) 1;    //~ error PP-035
