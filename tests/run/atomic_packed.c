// _Atomic members that aren't where they'd like to be. This needs no libatomic, as with GCC.
#include <stdatomic.h>
#include <stdio.h>
struct __attribute__((packed)) P { char c; _Atomic int a; _Atomic long l; char d; _Atomic short s; };
struct __attribute__((packed)) Q { char c; int a; long l; };
struct Q q; struct P p;
int f(int *e, int o1, int o2) { return __atomic_compare_exchange_n(&q.a, e, 9, 0, o1, o2); }
int main(void) {
  p.a = 3; p.a += 4; p.l = 5; p.l--; p.s |= 6; int r = p.a++;
  __atomic_fetch_add(&q.a, 7, __ATOMIC_RELAXED); __sync_fetch_and_sub(&q.l, 2);
  int e = 7; int ok = f(&e, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE); int ok2 = f(&e, 0, 0);
  printf("%d %ld %d %d %d %ld %d %d %d\n", p.a, p.l, p.s, r, q.a, q.l, ok, ok2, e); return 0; }
