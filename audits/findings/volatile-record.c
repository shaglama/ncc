struct S { int x; };
volatile struct S source = {7};
int main(void) {
    struct S copy = source;
    (void)copy;
    return 0;
}
