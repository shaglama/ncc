// Numbers that don't fit where they're converted to: C leaves it open, and this is what Clang and GCC give.
int printf(const char*,...);
int t=4.5e15; unsigned u=-1.5; char c=300.7; long l=1e30; unsigned char k=-3.0; _Bool b=1e30; long n=-1e30; int na=0.0/0.0; short s=-40000.5;
int main(void){ printf("%d %u %d %ld %d %d %ld %d %d\n",t,u,c,l,k,b,n,na,s); }
