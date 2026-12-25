/* An operand of an asm goes where its letter says: a constant that's too large for the letter goes in a register. */
#include <stdio.h>
#include <string.h>
struct large { char a[24]; };
int main(void)
{
    int x;
    unsigned v = 0x12345678;
    unsigned char h;
    struct large s = { "in memory" }, t;
    char *p = s.a;
    __asm__("movl %1, %0" : "=r"(x) : "rI"(77)); printf("%d ", x);
    __asm__("movl %1, %0" : "=r"(x) : "rI"(7)); printf("%d ", x);
    __asm__("nop" : : "a"(1), "Nd"(0x3f8));
    __asm__("movb %h1, %0" : "=Q"(h) : "Q"(v)); printf("%x ", h);
    __asm__("jmp a%=\n nop\na%=: movl $5, %0" : "=R"(x)); printf("%d\n", x);
    __asm__("movb $'I', %0" : "+m"(s)); puts(p);
    __asm__("movups %1, %%xmm0; movups %%xmm0, %0; movq 16+%1, %%rax; movq %%rax, 16+%0" : "=m"(t) : "g"(s) : "xmm0", "rax");
    printf("%d\n", memcmp(&s, &t, sizeof t));
    return 0;
}
