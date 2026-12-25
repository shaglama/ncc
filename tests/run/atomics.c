/* npkcee: -std=gnu17 -pthread */
// _Atomic and <stdatomic.h>, alone and with four threads at once.
#include <stdatomic.h>
#include <stdio.h>
#include <pthread.h>
static atomic_int count; static _Atomic long total; static _Atomic(unsigned char) small = 250; static atomic_flag lock = ATOMIC_FLAG_INIT; static int plain; static _Atomic double sum; struct two { int a, b; }; static _Atomic struct two pair; static int *_Atomic where;
static void *work(void *p) { for (int i = 0; i < 20000; i++) { count++; total += i; atomic_fetch_or(&small, 1); while (atomic_flag_test_and_set_explicit(&lock, memory_order_acquire)) ; plain++; atomic_flag_clear_explicit(&lock, memory_order_release); sum += 0.5; } return p; }
int main(void)
{
    pthread_t t[4]; for (int i = 0; i < 4; i++) pthread_create(&t[i], 0, work, 0); for (int i = 0; i < 4; i++) pthread_join(t[i], 0); printf("%d %ld %d %d %g\n", count, total, small, plain, sum); small += 10; printf("%d\n", small); small--; printf("%d\n", --small); int old = 5; atomic_store(&count, 6); printf("%d ", atomic_compare_exchange_strong(&count, &old, 7)); printf("%d ", old); printf("%d ", atomic_compare_exchange_strong(&count, &old, 7)); printf("%d\n", atomic_load(&count));
    pair = (struct two){ 3, 4 }; struct two got = pair; printf("%d %d\n", got.a, got.b); int v[3] = { 1, 2, 3 }; where = v; where++; printf("%d\n", *where); atomic_init(&count, 1); printf("%d %d\n", atomic_exchange(&count, 9), atomic_is_lock_free(&count)); count *= 3; count >>= 1; printf("%d\n", count); atomic_thread_fence(memory_order_seq_cst); printf("%d\n", count = 4); _Atomic int local = 2; local ^= 7; printf("%d %d\n", local, (int)sizeof(local));
}
