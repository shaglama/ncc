#!/usr/bin/env python3
"""Random work with vectors: do npkcee's and Clang's programs print the same?

    tests/vectors.py [COUNT [SEED]] [--other gcc]

COUNT statements (2,000 if not said) on vectors of 8 to 64 bytes, of every kind of
element: operators, comparisons, shuffles, conversions, single elements, and numbers
spread over a vector. Both build them at -O0 and at -O2. A NaN is a NaN, whatever its
bits are. GCC's __builtin_shuffle is compared with what it's meant to do, one element at
a time, since Clang doesn't have it.

LLVM's code generator has a mistake of its own (findings/times_nothing.c). So where npkcee's program is wrong only at
-O2, its optimized LLVM IR is made into a program with `llc -O0` as well, and if that one is right it's said, but not
counted.
"""
import argparse, concurrent.futures, os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {"signed char": 1, "unsigned char": 1, "short": 2, "unsigned short": 2, "int": 4, "unsigned": 4, "long": 8, "unsigned long": 8, "float": 4, "double": 8}
SIGNED = {1: "signed char", 2: "short", 4: "int", 8: "long"}
HEAD = """#include <stdio.h>
static void show(double v) { if (v != v) printf(" nan"); else printf(" %a", v); }
"""


def is_float(kind):
    return kind in ("float", "double")


def name(kind, bytes_):
    return "v_" + kind.replace(" ", "_") + f"_{bytes_}"


class Maker:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.out = [HEAD]
        self.types = [(k, b) for k in KINDS for b in (8, 16, 32, 64)]
        for k, b in self.types + [(k, 4) for k in KINDS if KINDS[k] < 4] + [(k, 128) for k in KINDS]:
            self.out.append(f"typedef {k} {name(k, b)} __attribute__((vector_size({b})));")

    def number(self, kind):
        r = self.r
        if is_float(kind):
            return r.choice(["0.0f", "-0.0f", "1.5f", "-2.25f", "3", "1024.5f", "-7", "0.125f"])
        if kind.startswith("unsigned"):
            return str(r.choice([0, 1, 2, 7, 100, 127]))
        return str(r.choice([0, 1, -1, 2, -7, 100, -128]))

    def element(self, kind):
        r = self.r
        if is_float(kind):
            return self.number(kind)
        bits = KINDS[kind] * 8
        v = r.choice([r.getrandbits(bits), r.getrandbits(4), (1 << bits) - 1, 1 << (bits - 1)])
        return f"({kind}){v}u" + "l" * (bits == 64)

    def leaf(self, t):
        if self.r.random() < .15:
            n = t[1] // KINDS[t[0]]
            return f"({name(*t)}){{ " + ", ".join(self.element(t[0]) for _ in range(self.r.randint(1, n))) + " }"
        return self.r.choice(self.names[t])

    def expression(self, t, depth):
        r = self.r
        kind, bytes_ = t
        if depth == 0:
            return self.leaf(t)
        size = KINDS[kind]
        a = self.expression(t, r.randrange(depth))
        k = r.random()
        if k < .08:
            return f"(-{a})"
        if k < .13 and not is_float(kind):
            return f"(~{a})"
        if k < .2:                      # the same bytes
            other = r.choice([x for x in self.names if x[1] == bytes_])
            if is_float(kind):          # that aren't somebody's NaN, so its bits don't show
                return f"__builtin_convertvector({self.expression((SIGNED[size], bytes_), 1)}, {name(*t)})"
            return f"(({name(*t)}){self.expression(other, r.randrange(depth)) if not is_float(other[0]) else r.choice(self.names[other])})"
        if k < .27 and not is_float(kind):
            other = r.choice([x for x, b in self.names if KINDS[x] == size and b == bytes_])
            return f"(({name(*t)})({self.expression((other, bytes_), depth - 1)} {r.choice(['<', '<=', '>', '>=', '==', '!='])} {self.expression((other, bytes_), 0)}))"
        if k < .35:
            n = bytes_ // size
            marks = [str(r.randrange(2 * n)) for _ in range(n)]
            return f"__builtin_shufflevector({a}, {self.expression(t, r.randrange(depth))}, {', '.join(marks)})"
        if k < .43:                     # from elements of another size
            others = [(x, bytes_ // size * KINDS[x]) for x in KINDS if (x, bytes_ // size * KINDS[x]) in self.names and (not is_float(x) or is_float(kind))]
            if others:
                return f"__builtin_convertvector({self.expression(r.choice(others), r.randrange(depth))}, {name(*t)})"
        if k < .46 and kind in ("short", "int", "long"):
            half = (("signed char", bytes_ // size) if kind == "short" else ("short", bytes_ // size * 2))
            if half in self.names:
                f = ("float", bytes_ // size * 4)
                return f"__builtin_convertvector(__builtin_convertvector({self.expression(half, 0)}, {name(*f)}) * 0.5, {name(*t)})"
        if k < .5:
            return f"({r.choice(['zero', 'one'])} ? {a} : {self.expression(t, r.randrange(depth))})"
        if k < .55:
            return f"same_{name(*t)}({a})"
        if is_float(kind):
            op = r.choice("+-*/")
            b = self.number(kind) if r.random() < .25 else self.expression(t, r.randrange(depth))
            return f"({a} {op} {b})" if r.random() < .7 else f"({b} {op} {a})"
        op = r.choice(["+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>"])
        if op in "/%":
            return f"({a} {op} {r.choice([1, 2, 3, 7, 16, 100])})"
        if op in ("<<", ">>"):
            if r.random() < .5:
                return f"({a} {op} {r.randrange(size * 8)})"
            return f"({a} {op} ({self.expression(t, r.randrange(depth))} & {size * 8 - 1}))"
        if r.random() < .25:
            return f"({a} {op} {self.number(kind)})"
        return f"({a} {op} {self.expression(t, r.randrange(depth))})"

    def program(self, count):
        r = self.r
        self.names = {}
        used = r.sample(self.types, 14)
        used += [(SIGNED[KINDS[k]], b) for k, b in used] + [("signed char", 8), ("short", 16), ("float", 32), ("int", 32)]
        for t in dict.fromkeys(used):
            n = t[1] // KINDS[t[0]]
            self.names[t] = []
            self.out.append(f"__attribute__((noinline)) static {name(*t)} same_{name(*t)}({name(*t)} v) {{ return v; }}")
            for i in range(3):
                v = f"x{len(self.names)}_{i}"
                self.names[t].append(v)
                self.out.append(f"static {name(*t)} {v} = {{ " + ", ".join(self.element(t[0]) for _ in range(n if i else r.randint(1, n))) + " };")
        self.types = [t for t in self.types if t in self.names]
        out = ["static volatile int zero, one = 1;", "int main(void) {"]
        for _ in range(count):
            t = r.choice(list(self.names))
            n = t[1] // KINDS[t[0]]
            out.append(f"    {{ {name(*t)} x = {self.expression(t, r.randint(1, 4))};")
            k = r.random()
            if k < .15:
                out.append(f"      x {r.choice(['+=', '-=', '*='])} {self.expression(t, 1)};")
            elif k < .25:
                out.append(f"      x[{r.randrange(n)}] = {self.number(t[0])}; x[one * {r.randrange(n)}] {r.choice(['|=', '^=', '='] if not is_float(t[0]) else ['+=', '-='])} {self.number(t[0])};")
            elif k < .3:
                out.append(f"      {r.choice(self.names[t])} = x;")
            each = "show(x[i])" if is_float(t[0]) else 'printf(" %ld", (long)x[i])'
            out.append(f'      for (int i = 0; i < {n}; i++) {each}; puts(""); }}')
        self.out += out + ["    return 0;", "}"]
        return "\n".join(self.out) + "\n"

    def shuffles(self, count):
        """__builtin_shuffle beside the same thing in plain C: it says how many are wrong."""
        r = self.r
        out = self.out + ["int main(void) { int wrong = 0;"]
        for _ in range(count):
            kind, bytes_ = r.choice(self.types)
            n = bytes_ // KINDS[kind]
            t, m = name(kind, bytes_), name(SIGNED[KINDS[kind]], bytes_)
            two = r.random() < .5
            values = lambda k: "{ " + ", ".join(self.number(k) for _ in range(n)) + " }"
            mask = f"({m}){{ " + ", ".join(str(r.randint(-120, 120)) for _ in range(r.randint(1, n))) + " }"
            out.append(f"  {{ {t} a = {values(kind)}, b = {values(kind)}; {m} m = {mask};")
            out.append(f"    {t} x = __builtin_shuffle(a, {'b, ' if two else ''}m), y = __builtin_shuffle(a, {'b, ' if two else ''}{mask});")
            out.append(f"    for (int i = 0; i < {n}; i++) {{ int k = m[i] & {(2 if two else 1) * n - 1}; {kind} w = k < {n} ? a[k] : b[k - {n}]; if (x[i] != w || y[i] != w) wrong++; }} }}")
        return "\n".join(out + ['  printf("%d\\n", wrong); return wrong != 0; }']) + "\n"


def one(job):
    seed, count, other = job
    with tempfile.TemporaryDirectory(prefix="npkcee-vectors-") as tmp:
        text = Maker(seed).program(count)
        with open(tmp + "/a.c", "w") as f:
            f.write(text)
        with open(tmp + "/s.c", "w") as f:
            f.write(Maker(seed).shuffles(40))
        said = []
        npkcee = ROOT + "/build/npkcee"
        for k, c in enumerate([[other, "-O0"], [npkcee, "-O0"], [other, "-O2", "-ffp-contract=off"], [npkcee, "-O2"]]):
            r = subprocess.run([*c, "-w", tmp + "/a.c", "-o", f"{tmp}/{k}"], capture_output=True, text=True, timeout=300)
            if r.returncode:
                return seed, [f"{c}: {r.stderr[:1500]}"]
            r = subprocess.run([f"{tmp}/{k}"], capture_output=True, text=True, timeout=20)
            said.append(r.stdout.split("\n") + [f"exit {r.returncode}"])
        bad = []
        for level in ("-O0", "-O2"):
            r = subprocess.run([npkcee, level, "-w", tmp + "/s.c", "-o", tmp + "/s"], capture_output=True, text=True, timeout=300)
            if r.returncode or subprocess.run([tmp + "/s"], capture_output=True).returncode:
                bad.append(f"__builtin_shuffle at {level}: {r.stderr[:500]}")
        lines = [x for x in text.split("\n") if x.startswith("    { v_")] + ["the end"] * 2
        bad += [f"{lines[i]}\n   {other}      {a}\n   npkcee       {b}\n   {other} -O2  {c}\n   npkcee   -O2 {d}" for i, (a, b, c, d) in enumerate(zip(*said)) if a != b or c != d]
        if said[0] == said[1] and said[2] != said[3] and len(said[2]) == len(said[3]):
            subprocess.run([npkcee, "-O2", "-w", "-S", "-emit-llvm", tmp + "/a.c", "-o", tmp + "/a.ll"], timeout=300)
            subprocess.run(["llc-20", "-O0", "-relocation-model=pic", "-filetype=obj", tmp + "/a.ll", "-o", tmp + "/a.o"], timeout=300)
            subprocess.run(["gcc", tmp + "/a.o", "-o", tmp + "/plain", "-lm"], timeout=300)
            r = subprocess.run([tmp + "/plain"], capture_output=True, text=True, timeout=20)
            if r.stdout.split("\n") + [f"exit {r.returncode}"] == said[2]:
                bad = ["LLVM's own mistake: " + b if "-O2 " in b else b for b in bad]
        return seed, bad + ([] if len(set(map(len, said))) == 1 else ["not as many lines"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", nargs="?", type=int, default=2000)
    p.add_argument("seed", nargs="?", type=int, default=1)
    p.add_argument("--other", default="clang-20")
    p.add_argument("--print", action="store_true")
    a = p.parse_args()
    if a.print:
        print(Maker(a.seed).program(200))
        return 0
    jobs = [(a.seed + k, 200, a.other) for k in range(max(1, a.count // 200))]
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for s, wrong in pool.map(one, jobs):
            for w in wrong[:4]:
                print(f"seed {s}: {w}")
            bad += sum(not w.startswith("LLVM's own") for w in wrong)
    print(f"{len(jobs) * 200} statements with vectors, {bad} wrong")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
