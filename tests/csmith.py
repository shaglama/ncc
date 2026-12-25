#!/usr/bin/env python3
"""Programs by Csmith, which was made to find mistakes in C compilers, built by npkcee and others.

    tests/csmith.py [COUNT] [SEED] [-j N] [--keep DIR]

Clang at -O0 and GCC at -O0 have to agree first, within 5 seconds: a program on which they
don't, or that takes longer, is left out and counted. Then npkcee's at -O0 and at -O2 have to
say the same. Needs Csmith (the `csmith` package).
"""
import argparse, concurrent.futures, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPKCEE = ROOT + "/build/npkcee"
GCC = shutil.which("gcc-12") or "gcc"


def run(command, folder, seconds):
    try:
        r = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=seconds)
        return r.returncode, r.stdout, r.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return "timeout", b"", ""


def one(seed):
    folder = tempfile.mkdtemp(prefix="npkcee-csmith-")
    try:
        # Volatiles, packed records and bit-fields are left on for every other one.
        way = ["--no-volatiles"] if seed % 2 else []
        code, text, _ = run(["csmith", "--seed", str(seed)] + way, folder, 30)
        if code != 0:
            return seed, "left out", None, b""
        open(folder + "/p.c", "wb").write(text)
        answers = []
        for command in (["clang-20", "-O0"], [GCC, "-O0"], [NPKCEE, "-O0"], [NPKCEE, "-O2"]):
            code, _, err = run(command + ["-w", "-I/usr/include/csmith", "p.c", "-o", "p"], folder, 60)
            if code != 0:
                if len(answers) < 2:
                    return seed, "left out", None, b""
                return seed, "wrong", " ".join(command[1:]) + " doesn't compile it: " + err[:300], text
            answers.append(run(["./p"], folder, 5 if len(answers) < 2 else 20)[:2])
            if len(answers) <= 2 and (answers[0][0] != 0 or answers[-1] != answers[0]):
                return seed, "left out", None, b""
            if answers[-1] != answers[0]:
                return seed, "wrong", "at %s: %s" % (command[1], answers[-1]), text
        return seed, "right", None, b""
    finally:
        shutil.rmtree(folder)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", nargs="?", type=int, default=200)
    p.add_argument("seed", nargs="?", type=int, default=1)
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--keep")
    a = p.parse_args()
    counts = {"right": 0, "left out": 0, "wrong": 0}
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for seed, verdict, why, text in pool.map(one, range(a.seed, a.seed + a.count)):
            counts[verdict] += 1
            if why:
                print("seed %d: %s" % (seed, why), flush=True)
                if a.keep:
                    os.makedirs(a.keep, exist_ok=True)
                    open("%s/%d.c" % (a.keep, seed), "wb").write(text)
    print("%d programs by Csmith: %s" % (a.count, ", ".join("%d %s" % (n, v) for v, n in counts.items())))
    sys.exit(1 if counts["wrong"] else 0)


main()
