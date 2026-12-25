/* 200 pictures through qoi.h and back. Prints a hash of everything it wrote. */
#define QOI_IMPLEMENTATION
#include "qoi.h"
#include <stdio.h>

int main(void) {
    unsigned hash = 2166136261u, seed = 1;
    for (int t = 0; t < 200; t++) {
        int width = 1 + t * 7 % 97, height = 1 + t * 13 % 61, channels = 3 + t % 2;
        int size = width * height * channels, len, i;
        unsigned char *picture = malloc(size);
        for (i = 0; i < size; i++) {
            seed = seed * 1103515245 + 12345;
            picture[i] = (seed >> 16) % 5 ? (i > channels ? picture[i - channels] : 0) : seed >> 20;
        }
        qoi_desc desc = { width, height, channels, 0 }, read;
        unsigned char *file = qoi_encode(picture, &desc, &len);
        for (i = 0; i < len; i++) hash = (hash ^ file[i]) * 16777619;
        unsigned char *back = qoi_decode(file, len, &read, channels);
        if (memcmp(picture, back, size) || read.width != desc.width) { printf("picture %d came back wrong\n", t); return 1; }
        free(picture); free(file); free(back);
    }
    printf("%08x\n", hash);
    return 0;
}
