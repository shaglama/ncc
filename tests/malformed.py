#!/usr/bin/env python3
"""Damaged C: npkcee must accept or refuse it, and never fail itself.

    tests/malformed.py [COUNT] [SEED] [-j N] [--keep DIR]

Takes npkcee's own test programs and c-testsuite's, and damages them: pieces of text dropped,
doubled, swapped or put in from another file, characters changed, brackets and numbers
made extreme. npkcee_core has to return 0 or 1. Anything else, or taking more than 20 seconds
or 1 GiB, is a mistake in npkcee.
"""
import argparse, concurrent.futures, glob, os, random, re, resource, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(ROOT + "/tests/run/*.c") + glob.glob(ROOT + "/tests/errors/*.c") + glob.glob(ROOT + "/build/suites/c-testsuite/tests/single-exec/*.c"))
TOKEN = re.compile(r"\s+|//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\n\\])*\"|'(?:\\.|[^'\n\\])*'|\w+|[^\w\s]", re.S)
ODD = ["0", "-1", "18446744073709551615ULL", "9223372036854775807", "(-9223372036854775807L - 1)", "0x", "1e999999", "1e-999999", "''", "'\\x'", "\"", "'", "#", "##",
       "\n#if\n", "\n#endif\n", "\n#else\n", "\n#include __FILE__\n", "\n#define X X X\n", "\n#undef int\n", "...", "->", ";", "{", "}", "(", ")", "[", "]", ",", "*", "&", "&&", "=", "?", ":", "/", "%",
       "<<", "sizeof", "struct", "union", "enum", "typedef", "extern", "static", "int", "char", "void", "double", "long double", "_Bool", "__int128", "const", "return", "case", "default", "goto", "switch",
       "_Generic", "__attribute__((aligned(4096)))", "__attribute__((packed))", "_Alignas(16)", "__builtin_va_arg", "__builtin_offsetof", "typeof", "asm", "[0]", "[]", "[-1]", "[1L << 60]", "{0}", ".a = ",
       "[5 ... 3] = ", ": 0", ": 65", "&&x", "({", "})", "\\", "\0", "\x80", "\xff", "@", "$", "`", "_Atomic", "_Static_assert", "__VA_ARGS__", "__VA_OPT__", "\n#line 4000000000\n", "\n#pragma pack(1)\n", "inline", "register"]


def damaged(r):
    with open(r.choice(FILES), encoding="latin-1") as f:
        t = TOKEN.findall(f.read())
    for _ in range(r.choice([1, 1, 1, 2, 3, 8])):
        if not t:
            break
        i, k = r.randrange(len(t)), r.random()
        n = r.choice([1, 1, 1, 2, 5, 20])
        if k < 0.25:
            del t[i:i + n]
        elif k < 0.35:
            t[i:i] = t[i:i + n] * r.choice([1, 2, 3])
        elif k < 0.5:
            j = r.randrange(len(t))
            t[i], t[j] = t[j], t[i]
        elif k < 0.8:
            t[i:i + r.choice([0, 1])] = [" " + r.choice(ODD) + " "]
        elif k < 0.88:
            t[i] = "".join(chr(ord(c) ^ (1 << r.randrange(8))) if r.random() < 0.2 else c for c in t[i])
        elif k < 0.93:
            with open(r.choice(FILES), encoding="latin-1") as f:
                other = TOKEN.findall(f.read())
            j = r.randrange(len(other))
            t[i:i] = other[j:j + 30]
        elif k < 0.95:
            many = r.choice([100, 3000, 100000])
            c = r.choice(["(", "[", "{", "*", "-", "!", "~", "1+", "a.", "if(1)", "x,", "((", "&", "const ", "struct{", "x?", "?1:"])
            t[i] = c * many
        else:
            del t[i:]
    return "".join(t).encode("latin-1")


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))


def one(seed):
    r = random.Random(seed)
    text = damaged(r)
    with tempfile.NamedTemporaryFile(suffix=".c") as f:
        f.write(text)
        f.flush()
        try:
            run = subprocess.run([ROOT + "/build/npkcee_core", "-I" + ROOT + "/include", "-isystem", "/usr/include/x86_64-linux-gnu", "-isystem", "/usr/include", f.name, "-o", "/dev/null"],
                                 capture_output=True, timeout=20, preexec_fn=limits)
        except subprocess.TimeoutExpired:
            return seed, "takes too long", text, 0
    if run.returncode in (0, 1):
        return seed, None, None, run.returncode
    return seed, "exit %d: %s" % (run.returncode, run.stderr.decode("latin-1")[-300:]), text, 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", nargs="?", type=int, default=2000)
    p.add_argument("seed", nargs="?", type=int, default=1)
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--keep")
    a = p.parse_args()
    bad = refused = 0
    with concurrent.futures.ProcessPoolExecutor(a.j) as pool:
        for seed, why, text, code in pool.map(one, range(a.seed, a.seed + a.count), chunksize=16):
            refused += code
            if why:
                bad += 1
                if bad <= 20:
                    print("seed %d: %s" % (seed, why.strip()))
                if a.keep:
                    os.makedirs(a.keep, exist_ok=True)
                    with open("%s/%d.c" % (a.keep, seed), "wb") as f:
                        f.write(text)
    print("%d damaged programs: %d refused, %d on which npkcee itself fails" % (a.count, refused, bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
