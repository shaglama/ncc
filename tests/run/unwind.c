// A program that walks up its own stack.
#include <stdio.h>
#include <unwind.h>
struct seen { int frames; void *in[64]; };
static _Unwind_Reason_Code note(struct _Unwind_Context *c, void *p) {
    struct seen *s = p;
    if (s->frames < 64) s->in[s->frames++] = _Unwind_FindEnclosingFunction((void *)(_Unwind_GetIP(c) - 1));
    return _URC_NO_REASON;
}
static __attribute__((noinline)) int last(struct seen *s) { int r = _Unwind_Backtrace(note, s); __asm__(""); return r; }
static __attribute__((noinline)) int deep(struct seen *s, int n) { int r = n ? deep(s, n - 1) : last(s); __asm__ volatile("" : "+r"(r)); return r + 1; }
int main(void) {
    struct seen s = { 0 };
    int r = deep(&s, 5);
    int deeps = 0, at = -1;
    for (int i = 0; i < s.frames; i++) {
        if (s.in[i] == (void *)deep) deeps++;
        if (s.in[i] == (void *)main) at = i;
    }
    printf("%d %d %d %d %d\n", r, s.in[0] == (void *)last, deeps, at, (int)(sizeof(struct _Unwind_Exception) + _Alignof(struct _Unwind_Exception)));
    return 0;
}
