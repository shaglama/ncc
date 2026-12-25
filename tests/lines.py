#!/usr/bin/env python3
"""Programs of one line, or nearly, compared with Clang and GCC.

    tests/lines.py [-j N] [-v]

tests/lines/taken.txt has right ones and wrong ones: npkcee has to take what both of the others take, and to
refuse what both refuse. tests/lines/values.txt has variables with what they start with: npkcee's have to have
the same bytes as Clang's or GCC's. tests/lines/runs.txt has what a program does: each P( ) prints a
number, at -O0 and at -O2. ⏎ is a new line.

A line that ends in `//! why` goes another way in npkcee on purpose, or for now. -v shows where the others differ.
"""
import argparse, concurrent.futures, os, struct, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPILERS = [ROOT + "/build/npkcee", "clang-20", "gcc"]


def objects(path):
    """The bytes of each variable in an object file, by its name."""
    b = open(path, "rb").read()
    shoff, = struct.unpack_from("<Q", b, 40)
    shentsize, shnum = struct.unpack_from("<HH", b, 58)
    sections = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * shentsize) for i in range(shnum)]
    found = {}
    for s in sections:
        if s[1] != 2:
            continue
        names = sections[s[6]][4]
        for at in range(s[4], s[4] + s[5], 24):
            name, info, _, section, value, size = struct.unpack_from("<IBBHQQ", b, at)
            if info & 15 != 1 or section == 0 or section >= shnum:
                continue
            text = b[names + name:b.index(b"\0", names + name)].decode()
            where = sections[section]
            if "." not in text and info >> 4 != 0:                 # only what others can see: some leave the rest out
                found[text] = "00" * size if where[1] == 8 else b[where[4] + value:where[4] + value + size].hex()
    return found


RUNS = """int printf(const char *, ...);
#define P(...) printf("%%lld ", (long long)(__VA_ARGS__))
int main(void) {
%s
return 0; }
int f(int a, int b) { return a * 10 + b; }
"""


def answers(compiler, text, folder, number):
    """What a program prints, without optimizing and with it."""
    source = f"{folder}/{number}.c"
    open(source, "w").write(RUNS % text)
    told = []
    for level in "-O0", "-O2":
        exe = f"{folder}/{number}.{os.path.basename(compiler)}{level}"
        r = subprocess.run([compiler, "-w", "-std=gnu17", level, source, "-o", exe] + ["-latomic"] * (compiler == "gcc"), capture_output=True, text=True, errors="replace", timeout=60)
        if r.returncode:
            return "refused"
        try:
            r = subprocess.run([exe], capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:           # Clang's `_Atomic _Bool b; b++` never ends
            return "goes on and on"
        told.append(r.stdout + (f"and status {r.returncode}" if r.returncode else ""))
    return told[0] if told[0] == told[1] else " ".join(told)


def compiled(compiler, text, standard, values, folder, number):
    source = f"{folder}/{number}.c"
    out = f"{folder}/{number}.{os.path.basename(compiler)}.o"
    open(source, "w").write(text)
    r = subprocess.run([compiler, "-w", "-std=" + standard, "-fno-common", "-c", source, "-o", out], capture_output=True, text=True, errors="replace", timeout=60)
    if r.returncode not in (0, 1):
        return "status %d" % r.returncode
    if r.returncode:
        return "refused"
    return objects(out) if values else "taken"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("-v", action="store_true")
    a = p.parse_args()
    jobs = []
    for name, standard, values in ("taken", "gnu17", False), ("values", "gnu2x", True), ("runs", "", None):
        for line in open(f"{ROOT}/tests/lines/{name}.txt"):
            if line.strip():
                jobs.append((line.rstrip("\n").replace("⏎", "\n") + "\n", standard, values))
    wrong = 0
    with tempfile.TemporaryDirectory(prefix="npkcee-lines-") as folder, concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        def one(k):
            return [answers(c, jobs[k][0], folder, k) if jobs[k][2] is None else compiled(c, *jobs[k], folder, k) for c in COMPILERS]
        for (text, _, values), (mine, clang, gcc) in zip(jobs, pool.map(one, range(len(jobs)))):
            line, _, why = text.strip().replace("\n", "⏎").partition("//!")
            fits = mine in (clang, gcc)
            if fits == bool(why):
                wrong += 1
                print(line.strip() + ("\n    is as it should be, though it says otherwise" if fits else f"\n    npkcee: {mine}\n    clang: {clang}\n    gcc: {gcc}"))
            elif a.v and clang != gcc:
                print(f"{line.strip()}\n    clang: {clang}\n    gcc: {gcc}")
    print(f"{len(jobs)} programs of one line, {wrong} wrong")
    return wrong > 0


sys.exit(main())
