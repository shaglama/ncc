int main(void) {
    int n = 0;
    int a[2];
    int yes = (a + ++n) && 1;
    return !(yes && n == 1);
}
