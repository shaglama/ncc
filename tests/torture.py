#!/usr/bin/env python3
"""GCC's own torture tests, which scripts/suites.sh fetches: npkcee's programs have to return 0.

    tests/torture.py [-j N] [--with=OPTIONS] [PART]      PART k/n: only every n-th test, from the k-th

tests/torture_known.txt names the ones npkcee isn't expected to pass, with the reason.
Any other that fails is a mistake, and so is one of those that passes: the list has to be right.
"""
import argparse, concurrent.futures, glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tests")
import programs

TESTS = ROOT + "/build/suites/gcc-tests/gcc/testsuite/gcc.c-torture/execute"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--with", dest="options", default="", help="more options for npkcee, as in --with=-g")
    p.add_argument("part", nargs="?", default="1/1")
    a = p.parse_args()
    k, n = map(int, a.part.split("/"))
    known, why = {}, None
    for line in open(ROOT + "/tests/torture_known.txt"):
        if line.startswith("# "):
            why = line[2:].strip()
        elif line.strip():
            known[line.strip()] = why
    files = sorted(glob.glob(TESTS + "/*.c") + glob.glob(TESTS + "/ieee/*.c") + glob.glob(TESTS + "/builtins/*[0-9a-z].c"))
    files = [f for f in files if "/builtins/" not in f][k - 1::n]
    failed, bad = 0, 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for path, verdict, text in pool.map(lambda f: programs.one(f, ["-std=gnu17", "-ferror-limit=3"] + a.options.split(), False, True), files):
            name = os.path.relpath(path, TESTS)
            failed += verdict != "right"
            if (verdict == "right") == (name in known):
                bad += 1
                print("%s: %s\n    %s" % (name, "passes, though it's in the list" if verdict == "right" else verdict, "" if verdict == "right" else text.strip()[:400].replace("\n", "\n    ")))
    print("%d of the torture tests: %d pass, %d are known not to, %d are a surprise" % (len(files), len(files) - failed, len([f for f in files if os.path.relpath(f, TESTS) in known]), bad))
    sys.exit(1 if bad else 0)


main()
