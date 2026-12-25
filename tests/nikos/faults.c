// Five faults for NIKOS to find.
#include <stdlib.h>

struct Buffer {
    int len;
    int data[8];
};

int out;

static int divided(int by) {
    return 100 / by;            //~ by nothing
}

static int last(const struct Buffer *b, int n) {
    int found = 0;
    for (int i = 0; i < n; i++)
        found = b->data[i];     //~ past the end
    return found;
}

int main(int argc, char **argv) {
    struct Buffer b = { 8, { 1, 2, 3 } };
    int unset;
    int *gone = malloc(sizeof *gone);
    if (!gone)
        return 1;
    *gone = 4;
    free(gone);
    if (argc > 11)
        out = last(&b, 9);
    if (argc > 9)
        out = unset;            //~ never given a value
    if (argc > 7)
        out = *gone;            //~ given back already
    if (argc > 4)
        out = 1u << (argc | 32);    //~ too far
    return divided(b.data[0] - 1);
}
