int main(void) {
    _Alignas(16) char x[16];
    int n = 0;
    void *p = __builtin_assume_aligned(x + 1, 16, ++n);
    return n != 1 || p != x + 1;
}
