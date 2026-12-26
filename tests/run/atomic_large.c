/* npkcee: -latomic -lpthread */
// _Atomic for what no instruction reads at once: libatomic's functions take a lock.
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <complex.h>
struct three { char c[3]; };
struct five { char c[5]; };
struct big { long a, b, c; };
struct eight { int x, y; };
union wide { char c[40]; double d; };
_Atomic struct big shared = { 1, 2, 3 };
_Atomic union wide u;
_Atomic struct three t = { { 1, 2, 3 } };
_Atomic double _Complex z = 1 + 2 * I;
_Atomic float _Complex zf;
_Atomic long double _Complex zl;
static _Atomic struct five fives[3];
struct holds { char before; _Atomic struct big in; _Atomic struct three small; } h;
static struct big make(long v) { return (struct big){ v, v * 2, v * 3 }; }
static struct big same(struct big b) { return b; }
static void *add(void *p)
{
    for (int i = 0; i < 20000; i++) {
        struct big was = shared, new;
        do new = make(was.a + 1); while (!atomic_compare_exchange_weak(&shared, &was, new));
        struct big now = atomic_load(&shared);
        if (now.b != now.a * 2 || now.c != now.a * 3) *(int *)p = 1;
    }
    return 0;
}
int main(void)
{
    printf("%zu %zu %zu %zu\n", sizeof shared, _Alignof(_Atomic struct big), sizeof t, sizeof(struct holds));
    printf("%zu %zu %zu %zu %zu\n", sizeof z, _Alignof(_Atomic double _Complex), _Alignof(_Atomic float _Complex), sizeof zl, _Alignof(_Atomic struct eight));
    struct big l = shared; printf("%ld %ld %ld\n", l.a, l.b, l.c);
    shared = make(7); l = (shared = make(8)); printf("%ld %ld\n", l.c, same(shared).b);
    l = atomic_exchange(&shared, make(9)); printf("%ld %ld\n", l.a, atomic_load(&shared).a);
    struct big want = make(1); _Bool did = atomic_compare_exchange_strong(&shared, &want, make(2)); printf("%d %ld\n", did, want.a);
    did = atomic_compare_exchange_strong_explicit(&shared, &want, make(2), memory_order_acq_rel, memory_order_relaxed); printf("%d %ld\n", did, atomic_load_explicit(&shared, memory_order_acquire).a);
    union wide w; memset(&w, 0, sizeof w); strcpy(w.c, "a union of forty bytes"); u = w; memset(&w, 0, sizeof w); w = u; puts(w.c);
    struct three s3 = t; s3.c[1] += 5; atomic_store(&t, s3); s3 = atomic_load(&t); printf("%d %d %d\n", s3.c[0], s3.c[1], s3.c[2]);
    for (int i = 0; i < 3; i++) fives[i] = (struct five){ { i, i + 1, i + 2, i + 3, i + 4 } };
    struct five f = fives[1], g = fives[2]; printf("%d %d %d\n", f.c[0], f.c[4], g.c[4]);
    double _Complex c = z; z = c * 2; c = z; printf("%g %g\n", creal(c), cimag(c)); zf = 3 - 4 * I; printf("%g\n", cabsf(zf)); zl = z; printf("%Lg\n", cimagl(zl));
    h.in = shared; h.small = t; l = h.in; s3 = h.small; printf("%ld %d\n", l.a, s3.c[1]);
    _Atomic struct big *p = &h.in; *p = make(100); l = *p; printf("%ld\n", l.c); volatile _Atomic struct big v = make(5); l = v; printf("%ld\n", l.a);
    struct big raw = make(3), out; __atomic_load(&raw, &out, __ATOMIC_SEQ_CST); __atomic_store(&raw, &want, __ATOMIC_RELEASE); printf("%ld %ld %d\n", out.a, raw.a, atomic_is_lock_free(&shared));
    pthread_t a, b; int bad = 0; shared = make(0); pthread_create(&a, 0, add, &bad); pthread_create(&b, 0, add, &bad); pthread_join(a, 0); pthread_join(b, 0);
    printf("%ld %d\n", atomic_load(&shared).a, bad);
    return 0;
}
