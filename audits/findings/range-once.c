int main(void) {
    int x = 4;
    int a[2] = {[0 ... 1] = x++};
    return !(x == 5 && a[0] == 4 && a[1] == 4);
}
