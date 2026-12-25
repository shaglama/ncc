#!/usr/bin/env python3
"""DOOM, built by npkcee and by Clang: do both draw the same pictures?

    tests/doom.py [FRAMES] [--other COMPILER] [--keep FOLDER]

It's doomgeneric with Freedoom's data, which scripts/suites.sh fetches, and with
tests/doom/headless.c for a screen, a clock and a keyboard. The title and its three
recorded games are played, and then some levels with keys that a small generator
presses. Every picture has to be the same, and there are FRAMES of each (3,000 if
not said). --keep puts every 100th picture of npkcee's in a folder, as .ppm.

Where one picture melts into the next, what this DOOM draws depends on where its memory
is, whoever compiled it: two runs of the same program by Clang aren't the same there. So
the programs run with the addresses held still (setarch -R).
"""
import argparse, concurrent.futures, glob, os, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = ROOT + "/build/suites/doomgeneric/doomgeneric"
WAD = ROOT + "/build/suites/freedoom/freedoom1.wad"
FLAGS = "-O2 -fwrapv -w -DNORMALUNIX -DLINUX -DSNDSERV -D_DEFAULT_SOURCE".split()
# What's played: the command's words, and whether keys are pressed.
GAMES = {"the title and its games": ("", 0), "level 1-1": ("-warp 1 1 -skill 3", 1), "level 2-2": ("-warp 2 2 -skill 4", 1),
         "level 3-6": ("-warp 3 6 -skill 5", 1), "level 4-1, fast": ("-warp 4 1 -skill 4 -fast", 1)}


def build(tmp, name, compiler):
    os.mkdir(f"{tmp}/{name}")
    # Each system's own file is called doomgeneric_….c, and two more want libraries for sound.
    files = [f for f in glob.glob(SRC + "/*.c") if not re.search(r"/(doomgeneric_\w+|i_allegro\w*|i_sdl\w*|mus2mid|gusconf)\.c$", f)] + [ROOT + "/tests/doom/headless.c"]

    def one(f):
        o = f"{tmp}/{name}/{os.path.basename(f)[:-2]}.o"
        r = subprocess.run([compiler, *FLAGS, "-I" + SRC, "-c", f, "-o", o], capture_output=True, text=True, timeout=120)
        return o if r.returncode == 0 else sys.exit(f"{name} can't compile {f}:\n{r.stderr[:2000]}")
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        objects = list(pool.map(one, files))
    r = subprocess.run(["clang-20", *objects, "-lm", "-o", f"{tmp}/{name}/doom"], capture_output=True, text=True, timeout=60)
    if r.returncode:
        sys.exit(f"{name}'s doesn't link:\n{r.stderr[:2000]}")
    return len(files)


def play(tmp, name, game, frames, keep):
    words, keys = GAMES[game]
    where = tempfile.mkdtemp(dir=tmp)          # it writes its settings where it stands
    env = dict(os.environ, HEADLESS_FRAMES=str(frames), HEADLESS_KEYS=str(keys))
    if keep:
        env["HEADLESS_SAVE"] = os.path.join(keep, re.sub(r"\W+", "-", game))
        os.makedirs(env["HEADLESS_SAVE"], exist_ok=True)
    start = time.time()
    r = subprocess.run(["setarch", "-R", f"{tmp}/{name}/doom", "-iwad", WAD, *words.split()], cwd=where, env=env, capture_output=True, text=True, timeout=300)
    return r.returncode, [line for line in r.stdout.split("\n") if line.startswith("frame ")], time.time() - start


def main():
    p = argparse.ArgumentParser()
    p.add_argument("frames", type=int, nargs="?", default=3000)
    p.add_argument("--other", default="clang-20")
    p.add_argument("--keep")
    a = p.parse_args()
    if not os.path.exists(WAD) or not os.path.isdir(SRC):
        print("no DOOM here: scripts/suites.sh fetches it")
        return 0
    tmp, bad = tempfile.mkdtemp(prefix="npkcee-doom-"), 0
    try:
        count = build(tmp, "npkcee", ROOT + "/build/npkcee")
        build(tmp, "other", a.other)
        for game in GAMES:
            code, ours, took = play(tmp, "npkcee", game, a.frames, os.path.abspath(a.keep) if a.keep else None)
            code2, theirs, took2 = play(tmp, "other", game, a.frames, None)
            differ = [i for i, (x, y) in enumerate(zip(ours, theirs)) if x != y]
            fine = code == code2 == 0 and len(ours) == len(theirs) == a.frames and not differ
            bad += not fine
            print(f"{game}: {len(ours)} pictures, {len(set(x.split()[2] for x in ours))} of them different from each other; "
                  + ("the same as the other's" if fine else f"status {code} and {code2}, {len(theirs)} of the other's, {len(differ)} differ, the first {differ[:1]}") + f" ({took:.1f} s and {took2:.1f} s)")
    finally:
        shutil.rmtree(tmp)
    print(f"DOOM, {count} files by npkcee and by {a.other}: {len(GAMES)} games, {bad} wrong")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
