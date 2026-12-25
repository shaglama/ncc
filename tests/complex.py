#!/usr/bin/env python3
"""Random sums with complex numbers: do npkcee's and Clang's programs print the same bits?

    tests/complex.py [COUNT [SEED]]

COUNT expressions (2,000 if not said) of all four sizes, with real numbers between them,
on values that have infinities, NaNs and minus zeros among them. Both build them at -O0
and at -O2. A NaN is a NaN, whatever its bits are.

Whole imaginary numbers like `1i` only go with whole ones here: beside a `double` Clang takes
the real number for a complex one, and a minus zero gets lost. npkcee does as GCC does.
"""
import concurrent.futures, os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = ["float", "double", "long double"]
VALUES = ["0.0", "-0.0", "1.0", "-1.5", "3.25", "-7.0", "0.1", "1e30", "-1e-30", "INF", "-INF", "NAN_", "1e-40", "2.0", "123456.789"]
HEAD = """#include <stdio.h>
#include <string.h>
#define INF (1.0 / zero)
#define NAN_ (zero / zero)
static volatile double zero;
static void one(long double v) { unsigned long b[2] = { 0, 0 }; if (v != v) { printf(" nan"); return; } memcpy(b, &v, 10); printf(" %lx:%lx", b[1], b[0]); }
"""


def make(seed, count):
    r = random.Random(seed)
    out = [HEAD, "int main(void) {"]
    names = []
    for i in range(24):
        real = i % 3 == 0
        part = r.choice(PARTS)
        if i % 8 == 5:
            t, real = r.choice(["int", "long"]), False
            out.append(f"    volatile _Complex {t} v{i} = {r.randint(-50, 50)} + {r.randint(-50, 50)}i;")
            names.append((f"v{i}", "whole"))
            continue
        a, b = r.choice(VALUES), r.choice(VALUES)
        out.append(f"    volatile {part} v{i} = {a};" if real else f"    volatile _Complex {part} v{i}; __real__ v{i} = {a}; __imag__ v{i} = {b};")
        names.append((f"v{i}", "real" if real else "complex"))

    def leaf(whole):
        k = r.random()
        if k < .12:
            return str(r.randint(1, 9)) + (("i" if whole else ".0i") if r.random() < .5 else "")
        if k < .2 and not whole:
            return r.choice(["1.5", "2.5i", "0.5fi", "(1 - 2.0Li)", "4.0f"])
        return r.choice([n for n, kind in names if (kind == "whole") == whole])

    def expression(depth, whole):
        if depth == 0:
            return leaf(whole)
        k = r.random()
        a = expression(r.randrange(depth), whole)
        if k < .1:
            return f"(-{a})"
        if k < .18:
            return f"(~({1 if whole else '1.0'}i * {a}))"
        if k < .26:
            return f"({r.choice(['__real__', '__imag__'])} {a})"
        if k < .3 and not whole:
            return f"((_Complex {r.choice(PARTS)}){a})"
        b = expression(r.randrange(depth), whole)
        if k < .34:
            return f"({a} {r.choice(['==', '!='])} {b} ? {a} : {b})"
        return f"({a} {r.choice(['+', '-', '*'] if whole else ['+', '-', '*', '/'])} {b})"

    for i in range(count):
        whole = r.random() < .2
        e = expression(r.randint(1, 4), whole)
        t = r.choice(PARTS)
        if r.random() < .3:
            out.append(f"    {{ _Complex {t} x = {e}; x {r.choice(['+', '-', '*', '/'] if not whole else ['+', '-', '*'])}= {expression(1, whole)}; one(__real__ x); one(__imag__ x); }}")
        else:
            out.append(f"    {{ __typeof__({e}) x = {e}; one(__real__ x); one(__imag__ x); }}")
        out.append('    puts("");')
    return "\n".join(out + ["    return 0;", "}"]) + "\n"


def one(job):
    seed, count = job
    with tempfile.TemporaryDirectory(prefix="npkcee-complex-") as tmp:
        with open(tmp + "/a.c", "w") as f:
            f.write(make(seed, count))
        said = []
        for k, c in enumerate([["clang-20", "-O0"], [ROOT + "/build/npkcee", "-O0"], ["clang-20", "-O2"], [ROOT + "/build/npkcee", "-O2"]]):
            r = subprocess.run([*c, "-w", tmp + "/a.c", "-o", f"{tmp}/{k}"], capture_output=True, text=True, timeout=120)
            if r.returncode:
                return seed, [f"{c}: {r.stderr[:1500]}"]
            said.append(subprocess.run([f"{tmp}/{k}"], capture_output=True, text=True, timeout=20).stdout.split("\n"))
        lines = [x for x in open(tmp + "/a.c").read().split("\n") if "x = " in x]
        return seed, [f"{lines[i]}\n   Clang     {a}\n   npkcee       {b}\n   Clang -O2 {c}\n   npkcee   -O2 {d}" for i, (a, b, c, d) in enumerate(zip(*said)) if a != b or c != d] + ([] if len(set(map(len, said))) == 1 else ["not as many lines"])


def main():
    count, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 2000, int(sys.argv[2]) if len(sys.argv) > 2 else 1
    jobs = [(seed + k, 200) for k in range(max(1, count // 200))]
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        for s, wrong in pool.map(one, jobs):
            for w in wrong[:4]:
                print(f"seed {s}: {w}")
            bad += len(wrong)
    print(f"{len(jobs) * 200} sums with complex numbers, {bad} wrong")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
