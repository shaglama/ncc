// Nothing to find here, and NIKOS has to be sure of that.
struct Node {
    int next;
    short weight;
    union {
        int whole;
        unsigned char part[4];
    } u;
};

static const struct Node pool[3] = { { 1, 10, { 5 } }, { 2, 20 }, { -1, 30, { .part = { 1, 2 } } } };
static const int table[2][3] = { { 1, 2, 3 }, { 4, 5, 6 } };
static int (*const choose[2])(int, int);
static struct { char tag; double amount; long count; } totals;

static int at(int row, int column) {
    if (row < 0 || row > 1 || column < 0 || column > 2)
        return 0;
    return table[row][column];
}

static int length(const char *t, int most) {
    int n = 0;
    while (n < most && t[n])
        n++;
    return n;
}

int main(void) {
    int sum = 0, i = 0, steps = 0;
    while (i >= 0 && i < 3 && steps < 10) {
        sum = pool[i].weight;
        i = pool[i].next;
        steps++;
    }
    char word[8] = "seven";
    totals.count = length(word, 7);
    totals.amount = totals.count / 2.0;
    return at(1, 2) + 12 / (sum > 0 ? sum : 1) + pool[2].u.part[1] + (choose[0] != 0);
}
