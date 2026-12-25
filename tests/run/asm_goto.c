// asm goto: labels by number and by name, results on every way out, scopes that are left.
// What's expected is GCC's answer, but for one thing: GCC forgets the cleanup of a scope that
// an asm goto jumps out of, and Clang doesn't take the program. npkcee does what a goto does.
#include <stdio.h>

static void gone(int *p) { printf("[%d gone]", *p); }

static const char *sign(int x)
{
    __asm__ goto("testl %0, %0; js %l1; jz %l[none]; jmp %l2" : : "r"(x) : "cc" : below, none);
    __builtin_unreachable();
below:
    return "below";
none:
    return "none";
}
static int compared(long a, long b)
{
    asm goto("cmpq %1, %0\n\tjl %l[less]\n\tjg %l[more]" : : "r"(a), "r"(b) : "cc" : less, more);
    return 0;
less:
    return -1;
more:
    return 1;
}
// GCC counts `+` twice, so the first label is number 4 here.
static int doubled(int x, int *half)
{
    int left;
    asm goto("movl %1, %0; andl $1, %0; sarl $1, %1; testl %0, %0; jnz %l4" : "=&r"(left), "+r"(x) : "i"(5) : "cc" : odd);
    *half = x;
    return left;
odd:
    *half = -x;
    return left + 10;
}
static int leaves(int n)
{
    int total = 0;
    for (int i = 0; i < n; i++) {
        __attribute__((cleanup(gone))) int kept = i;
        int room[i + 1];
        room[i] = i * 3;
        if (i == 1) continue;
        asm goto("cmpl $9, %0; je %l[out]; cmpl $3, %0; je %l[again]" : : "m"(room[i]) : "cc", "memory" : out, again);
        total += room[i];
again:
        total += 100;
    }
    return total;
out:
    return -total;
}
static int on_top(int x)
{
    return ({ int r = 1; asm goto("cmpl $7, %0; jne %l[no]" : : "r"(x) : : no); r = 2; no: r * 10; });
}
// As a kernel keeps a list of places that it can patch.
__asm__(".pushsection places, \"aw\"; .globl places_from; places_from: .popsection");
extern const struct place { int at, to; } places_from[];
static int patched(int x)
{
    asm goto("1: nop; .pushsection places, \"aw\"; .balign 4; .long 1b - ., %l[never] - .; .popsection" : : : : never);
    return x;
never:
    return -x;
}
static int in_memory(int x, int *at)
{
    asm goto("addl $1, %0; cmpl $4, %0; ja %l[large]" : "+m"(*at) : "r"(x) : "cc", "memory" : large);
    return 1;
large:
    return 2;
}
int main(void)
{
    int half, at = 2;
    printf("%s %s\n", sign(-4), sign(0));
    printf("%d %d %d\n", compared(1, 2), compared(2, 2), compared(3, 2));
    int d = doubled(20, &half); printf("%d %d\n", d, half);
    d = doubled(21, &half); printf("%d %d\n", d, half);
    for (int i = 0; i < 6; i++) printf(" = %d\n", leaves(i));
    printf("%d %d\n", on_top(7), on_top(8));
    printf("%d %d\n", patched(5), places_from[0].at != 0 && places_from[0].to > places_from[0].at - 4);
    for (int i = 0; i < 4; i++) printf("%d ", in_memory(i, &at));
    printf("%d\n", at);
    return 0;
}
