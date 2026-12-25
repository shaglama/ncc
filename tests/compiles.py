#!/usr/bin/env python3
"""The programs that GCC's own tests only compile, which scripts/suites.sh fetches.

    tests/compiles.py [-j N] [PART]                      PART k/n: only every n-th test, from the k-th

npkcee has to take each one, at -O0 with -g and at -O2, but for those in tests/compiles_known.txt,
which has the reasons. One of those that it does take is a mistake in the list.
"""
import argparse, concurrent.futures, glob, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = ROOT + "/build/suites/gcc-tests/gcc/testsuite/gcc.c-torture/compile"


def one(path):
    for words in (["-O0", "-g"], ["-O2"]):
        try:
            r = subprocess.run([ROOT + "/build/npkcee", "-w", "-std=gnu17", "-c", path, "-o", "/dev/null"] + words, capture_output=True, text=True, errors="replace", timeout=300)
        except subprocess.TimeoutExpired:
            return path, " ".join(words) + " takes more than 5 minutes"
        if r.returncode:
            return path, " ".join(words) + ": " + r.stderr.strip()[:300]
    return path, ""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("part", nargs="?", default="1/1")
    a = p.parse_args()
    k, n = map(int, a.part.split("/"))
    known = {line.strip() for line in open(ROOT + "/tests/compiles_known.txt") if line.strip() and not line.startswith("#")}
    files = sorted(glob.glob(TESTS + "/*.c"))[k - 1::n]
    taken = bad = 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for path, said in pool.map(one, files):
            name = os.path.basename(path)[:-2]
            taken += not said
            if bool(said) != (name in known):
                bad += 1
                print(f"{name}: " + (said or "npkcee takes it, though it's in the list"))
    print(f"{len(files)} programs to compile: {taken} compile, {len(files) - taken} don't, {bad} are a surprise")
    return bad > 0


sys.exit(main())
