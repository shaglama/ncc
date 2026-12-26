#include <stdatomic.h>

int main(void) {
    atomic_int x = ATOMIC_VAR_INIT(3);
    int evaluated = 0;
    int value = atomic_load_explicit(&x, (++evaluated, memory_order_relaxed));
    return !(value == 3 && evaluated == 1);
}
