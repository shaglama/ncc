/* A screen, a clock and a keyboard for doomgeneric that are none: every picture goes into a
 * sum, the clock goes on by itself, and the keys are pressed by a script that's always the
 * same. So two builds of the same source have to give the same sums.
 *
 *     HEADLESS_FRAMES   how many pictures to stop after
 *     HEADLESS_KEYS     1: play, with keys that a small generator picks
 *     HEADLESS_SAVE     a folder; every HEADLESS_EVERY-th picture is put there, as .ppm
 */
#include "doomkeys.h"
#include "doomgeneric.h"
#include <stdio.h>
#include <stdlib.h>

static uint32_t now;
static long frame, frames, every;
static int playing;
static const char *folder;
static uint32_t dice = 1;

static uint32_t roll(void) { dice ^= dice << 13; dice ^= dice >> 17; dice ^= dice << 5; return dice; }

static long number(const char *name, long otherwise) {
    const char *text = getenv(name);
    return text ? atol(text) : otherwise;
}

void DG_Init(void) {
    frames = number("HEADLESS_FRAMES", 100);
    every = number("HEADLESS_EVERY", 100);
    playing = (int)number("HEADLESS_KEYS", 0);
    folder = getenv("HEADLESS_SAVE");
}

void DG_DrawFrame(void) {
    uint64_t sum = 14695981039346656037u;
    for (long i = 0; i < (long)DOOMGENERIC_RESX * DOOMGENERIC_RESY; i++)
        sum = (sum ^ (DG_ScreenBuffer[i] & 0xFFFFFF)) * 1099511628211u;
    printf("frame %ld %016llx\n", frame, (unsigned long long)sum);
    if (folder && frame % every == 0) {
        char name[512];
        snprintf(name, sizeof name, "%s/%05ld.ppm", folder, frame);
        FILE *f = fopen(name, "wb");
        if (!f) { perror(name); exit(3); }
        fprintf(f, "P6 %d %d 255\n", DOOMGENERIC_RESX, DOOMGENERIC_RESY);
        for (long i = 0; i < (long)DOOMGENERIC_RESX * DOOMGENERIC_RESY; i++) {
            uint32_t p = DG_ScreenBuffer[i];
            unsigned char rgb[3] = { p >> 16, p >> 8, p };
            fwrite(rgb, 1, 3, f);
        }
        fclose(f);
    }
    if (++frame >= frames) { fflush(stdout); _Exit(0); }
}

void DG_SleepMs(uint32_t ms) { now += ms; }

// A little later each time that it's asked, so nothing waits for ever.
uint32_t DG_GetTicksMs(void) { return now += 3; }

// One key at a time: it goes down, stays there for some pictures, and comes up.
int DG_GetKey(int *pressed, unsigned char *key) {
    static const unsigned char keys[] = {
        KEY_UPARROW, KEY_UPARROW, KEY_UPARROW, KEY_UPARROW, KEY_LEFTARROW, KEY_RIGHTARROW, KEY_FIRE, KEY_FIRE, KEY_USE, KEY_DOWNARROW, KEY_TAB, '2', '1' };
    static unsigned char held;
    static long until;
    if (!playing || frame < until) return 0;
    *pressed = !held;
    if (!held) held = keys[roll() % sizeof keys];
    *key = held;
    if (!*pressed) held = 0;
    until = frame + 1 + roll() % (*pressed ? 24 : 3);
    return 1;
}

void DG_SetWindowTitle(const char *title) { (void)title; }

int main(int argc, char **argv) {
    doomgeneric_Create(argc, argv);
    for (;;) doomgeneric_Tick();
}
