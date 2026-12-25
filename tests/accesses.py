#!/usr/bin/env python3
"""What npkcee tells LLVM about each access to memory: how wide it is, and what address it can count on.

    tests/accesses.py [COUNT] [FIRST_SEED] [-j N]

A promise about alignment that isn't kept is seldom seen: most instructions of this processor don't mind. And a
volatile access that's done twice, or in two halves, gives the same value in a test, but not with a device. So
random structs (packed, aligned, nested, in arrays, beside bit-fields) are made, their volatile members are read
and written through pointers, and the loads and stores in npkcee's code have to be Clang's.
"""
import argparse, concurrent.futures, os, random, re, subprocess, sys

NPKCEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "npkcee")
NUMBERS = ["char", "short", "int", "long", "unsigned char", "unsigned", "float", "double", "long double", "char *", "_Bool", "__int128"]


class Program:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.structs = []           # (name, [(member, type or struct's index, lengths of an array, bits)])
        self.lines = []

    def struct(self):
        r = self.r
        members, text = [], []
        for i in range(r.randint(1, 6)):
            what = r.randrange(10)
            name = f"m{i}"
            aligned = f" __attribute__((aligned({r.choice([1, 2, 4, 8, 16, 32])})))" if r.random() < .15 else ""
            packed = " __attribute__((packed))" if r.random() < .15 else ""
            if what < 2 and self.structs:
                kind = r.randrange(len(self.structs))
                of = self.structs[kind][0]
            else:
                kind = of = r.choice(NUMBERS)
            if isinstance(kind, str) and what == 2 and kind in ("int", "unsigned", "short", "long"):
                bits = r.randint(1, 15)
                text.append(f"{of} {name} : {bits};")
                members.append((name, kind, [], bits))
                continue
            lengths = [r.randint(1, 5) for _ in range(r.choice([0, 0, 0, 1, 1, 2]))]
            text.append(f"{of} {name}{''.join(f'[{n}]' for n in lengths)}{packed}{aligned};")
            members.append((name, kind, lengths, 0))
        words = r.choice(["", "", "", "packed", "packed", "aligned(16)", "packed, aligned(4)", "packed, aligned(2)"])
        name = f"{r.choice(['struct', 'struct', 'struct', 'union'])} s{len(self.structs)}"
        before, after = r.choice([("", "")] * 4 + [("#pragma pack(push, %d)\n" % r.choice([1, 2, 4]), "\n#pragma pack(pop)")])
        self.lines.append(f"{before}{name} {{ {' '.join(text)} }}{f' __attribute__(({words}))' if words else ''};{after}")
        self.structs.append((name, members))

    def path(self, at):
        """A number in the struct, and what it's called from there."""
        r = self.r
        name, kind, lengths, bits = r.choice(self.structs[at][1])
        text = "." + name + "".join(f"[{r.choice([str(r.randrange(n)), 'i', 'j'])}]" for n in lengths)
        if isinstance(kind, int):
            more, number, bits = self.path(kind)
            return text + more, number, bits
        return text, kind, bits

    def text(self):
        r = self.r
        for _ in range(r.randint(2, 5)):
            self.struct()
        for i, (name, _) in enumerate(self.structs):
            self.lines.append(f"extern volatile {name} g{i}, a{i}[4]; extern volatile {name} *p{i};")
        self.lines.append("int f(int i, long j) {\n    long double sum = 0;")
        for _ in range(12):
            at = r.randrange(len(self.structs))
            path, number, bits = self.path(at)
            start = r.choice([f"g{at}", f"a{at}[{r.randrange(4)}]", f"a{at}[i]", f"(*q)", f"q[j]", f"q[2]"])
            place = start + path
            t = f"volatile {self.structs[at][0]} *q"
            what = r.randrange(4)
            if bits:                    # how many bytes around a bit-field are read is the compiler's choice
                continue
            step = {0: f"(void)({place} + 0);" if "*" not in number else f"(void)!{place};",
                    1: f"{place} = 0;", 2: f"{place} = {place};", 3: f"__auto_type b = &{place}; *b = *b;"}[what]
            self.lines.append(f"    {{ {t} = p{at}; {step} }}")
        self.lines.append("    return 0;\n}")
        return "\n".join(self.lines) + "\n"


def accesses(compiler, text):
    r = subprocess.run([compiler, "-w", "-O0", "-S", "-emit-llvm", "-x", "c", "-", "-o", "-"], input=text, capture_output=True, text=True, timeout=60)
    if r.returncode:
        return [("doesn't compile", r.stderr[:300], 0)]
    found = []
    for line in r.stdout.splitlines():
        m = re.search(r"\b(load|store) volatile (\w+).*align (\d+)", line)
        if m:
            found.append((m[1], m[2], int(m[3])))
    return found


def one(seed):
    text = Program(seed).text()
    mine, theirs = (accesses(c, text) for c in (NPKCEE, "clang-20"))
    if len(mine) != len(theirs):
        return seed, len(theirs), f"npkcee has {len(mine)} accesses, Clang {len(theirs)}"
    for i, (a, b) in enumerate(zip(mine, theirs)):
        if a[:2] != b[:2] or a[2] > b[2]:           # less than Clang knows is no mistake
            return seed, len(theirs), f"access {i}: npkcee {a}, Clang {b}"
    return seed, len(theirs), ""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", nargs="?", type=int, default=300)
    p.add_argument("first", nargs="?", type=int, default=1)
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--show", action="store_true", help="print the first program and stop")
    a = p.parse_args()
    if a.show:
        print(Program(a.first).text())
        return 0
    bad = total = 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for seed, n, wrong in pool.map(one, range(a.first, a.first + a.count)):
            total += n
            if wrong:
                bad += 1
                print(f"{seed}: {wrong}")
    print(f"{a.count} programs, {total} accesses, {bad} programs with others than Clang's")
    return bad > 0


sys.exit(main())
