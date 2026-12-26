int main(void) {
    int n = 0;
    int x = &(int){++n} ? 3 : 4;
    return !(x == 3 && n == 1);
}
