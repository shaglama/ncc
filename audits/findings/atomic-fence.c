#include <stdatomic.h>

int main(void) {
    int evaluated = 0;
    atomic_thread_fence((++evaluated, memory_order_relaxed));
    return evaluated != 1;
}
