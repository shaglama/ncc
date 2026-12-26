/* npkcee: -std=gnu17 -latomic */
// What is known without working it out still has to be worked out, when that does something. From the audit of 26 December 2026.
#include <stdio.h>
#include <stdatomic.h>
#include <string.h>
struct S { int x, y; long z[4]; };
int calls; int f(void) { return ++calls; }
#define T(...) TT((__VA_ARGS__), #__VA_ARGS__)
#define TT(e, t) do { int n = 0; int a[4] = {0}; struct S s = {0}, *p = &s; char *c = "ab"; (void)a; (void)s; (void)p; (void)c; int r = !!e; printf("%d %d %s\n", r, n, t); } while (0)

// The order of atomic work, and the rest of what's said beside it.
#define O(...) do { int n = 0; __VA_ARGS__; printf("%d %s\n", n, #__VA_ARGS__); } while (0)
struct large { long a[5]; };
static void orders(void) {
    atomic_int x = 3; int y = 3, z = 4, r; int *p = &y;
    static struct large l, m, k; char flag = 0; atomic_flag af = ATOMIC_FLAG_INIT;
    O(atomic_thread_fence((++n, memory_order_relaxed))); O(atomic_signal_fence((++n, memory_order_relaxed))); O(__atomic_thread_fence(n++));
    O(atomic_load_explicit(&x, (++n, memory_order_relaxed))); O(atomic_store_explicit(&x, 1, (++n, memory_order_relaxed)));
    O(atomic_exchange_explicit(&x, 1, (++n, memory_order_relaxed))); O(atomic_fetch_add_explicit(&x, 1, (++n, memory_order_relaxed)));
    O(atomic_fetch_or_explicit(&x, 1, (++n, memory_order_acquire))); O(r = 9; atomic_compare_exchange_strong_explicit(&x, &r, 1, (++n, memory_order_relaxed), memory_order_relaxed));
    O(r = 9; atomic_compare_exchange_weak_explicit(&x, &r, 1, memory_order_relaxed, (++n, memory_order_relaxed)));
    O(__atomic_load_n(p, (n++, 0))); O(__atomic_load(p, &r, (n++, 0))); O(__atomic_store_n(p, 1, (n++, 0))); O(__atomic_store(p, &z, (n++, 0))); O(__atomic_exchange(p, &z, &r, (n++, 0)));
    O(__atomic_compare_exchange_n(p, &z, 1, n++, 0, 0)); O(__atomic_compare_exchange(p, &z, &r, (n++, 1), (n++, 0), (n++, 0))); O(__atomic_add_fetch(p, 1, (n++, 0))); O(__atomic_fetch_nand(p, 1, (n++, 0)));
    O(__atomic_test_and_set(&flag, (n++, 0))); O(__atomic_clear(&flag, (n++, 0))); O(atomic_flag_test_and_set_explicit(&af, (n++, memory_order_relaxed))); O(atomic_flag_clear_explicit(&af, (n++, memory_order_relaxed)));
    O(__atomic_load(&l, &m, (n++, 0))); O(__atomic_store(&l, &m, (n++, 0))); O(__atomic_exchange(&l, &m, &k, (n++, 0))); O(__atomic_compare_exchange(&l, &m, &k, n++, (n++, 0), (n++, 0)));
    O(__sync_fetch_and_add(p, n++)); O(__sync_synchronize());
}

int main(void) {
    T(&(int){++n} ? 3 : 4); T(!&(int){++n}); T(&(int){++n} && 1); T(&(int){++n} || 0); T(1 && &(int){++n}); T((_Bool)&(int){++n}); T((_Bool)&a[++n]); T(&a[++n] ? 1 : 0); T(!(a + ++n));
    T((a + ++n) || 0); T(0 || (a + ++n)); T((int[]){++n} ? 1 : 2); T((int[2]){++n, 2} && 1); T(!(int[]){++n}); T((_Bool)(int[]){++n});
    T(&(struct S){++n}.y ? 1 : 0); T(&((struct S[2]){{++n}})[1] != 0); T(&(int){++n} == 0); T(&(int){++n} != (void *)0); T(0 == &(int){++n}); T(&a[++n] != 0); T((++n, a) ? 1 : 0); T((++n, a) != 0); T(!(++n, a));
    T(&a[f()] ? 1 : 0); T((++n, f) ? 1 : 0); T(!(++n, f)); T((n++, "x") ? 1 : 0); T((n++, "x") != 0); T(&"abc"[++n] ? 1 : 0); T(&p[++n] ? 1 : 0); T(&s.z[++n] ? 1 : 0); T(&s.z[++n] != 0);
    T((n++, 0) && 1); T((n++, 1) || 0); T((n++, 1) ? 1 : 0); T(0 * n++); T(0 & n++); T(1 | n++); T(n++ * 0 ? 1 : 2); T((n++, 0) ? 1 : 0); T(sizeof(n++)); T(_Alignof(int)); T(({ n++; 1; }) && 1); T(({ n++; 0; }) || 0); T(!({ n++; 1; })); T(({ n++; a; }) ? 1 : 0); T(!({ n++; a; }));
    T(__builtin_constant_p(n++)); T(__builtin_expect(n++, 0)); T(__builtin_choose_expr(1, 1, n++)); T(__builtin_types_compatible_p(int, int));
    T((void *)0 == (n++, (void *)0)); T(&*&a[n++] ? 1 : 0); T(&(&s)[n++].y ? 1 : 0); T((long)&a[n++] ? 1 : 0); T(-(n++, 1)); T(~(n++, 1)); T((char)(n++, 256)); T((n++, 2.0) && 1); T(!(n++, 2.0)); T((n++, 1.0) ? 1 : 0); T((float)(n++, 0.0));
    T(__builtin_object_size(&a[n++], 0));   T(__builtin_isnan(n++ + 0.0)); T(__builtin_signbit((n++, 1.0)));
    orders();
    return 0;
}
