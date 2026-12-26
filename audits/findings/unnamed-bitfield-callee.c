struct S { unsigned long : 64; unsigned long x; };
int check(struct S s, unsigned long tail) {
    return !(s.x == 7 && tail == 19);
}
