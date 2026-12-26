struct S { unsigned long : 64; unsigned long x; };
int check(struct S s, unsigned long tail);
int main(void) {
    return check((struct S){7}, 19);
}
