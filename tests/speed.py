#!/usr/bin/env python3
"""How fast are programs built by npkcee, next to Clang's and GCC's? And how fast is npkcee?

    tests/speed.py [TIMES]

SQLite's own speedtest1, Lua running tests/speed/work.lua, and xxHash over 256 MB, each built by
npkcee, Clang and GCC. The best of TIMES (5) runs is what's given, in seconds of processor time.
What the programs print must be the same whoever built them. Needs scripts/suites.sh and
tests/projects.sh sqlite once before.
"""
import glob, os, re, resource, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S, P = ROOT + "/build/suites", ROOT + "/build/projects"
OUT = P + "/speed"
Q = P + "/sqlite-source"
COMPILERS = [("npkcee", ROOT + "/build/npkcee"), ("clang", "clang-20"), ("gcc", "gcc")]

HASH = """#define XXH_INLINE_ALL
#include "xxhash.h"
#include <stdio.h>
static unsigned char data[1 << 20];
int main(void)
{
    unsigned long long h = 0;
    for (int i = 0; i < 1 << 20; i++) data[i] = i * 31 + (i >> 8);
    for (int i = 0; i < 256; i++) h = XXH64(data, sizeof data, h);
    printf("%016llx\\n", h);
}
"""


def run(command, **more):
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    r = subprocess.run(command, capture_output=True, **more)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if r.returncode != 0:
        sys.exit("%s: exit %d\n%s" % (" ".join(command), r.returncode, (r.stdout + r.stderr).decode(errors="replace")[-600:]))
    return after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime, r.stdout


def main():
    times = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    os.makedirs(OUT, exist_ok=True)
    open(OUT + "/hash.c", "w").write(HASH)
    lua = [f for f in sorted(glob.glob(S + "/lua/l*.c")) if os.path.basename(f) not in ("ltests.c",)]
    programs = {
        "SQLite speedtest1": (["-DSQLITE_THREADSAFE=0", "-DSQLITE_OMIT_LOAD_EXTENSION", "-DSQLITE_ENABLE_RTREE", "-I" + Q, Q + "/sqlite3.c", S + "/sqlite/test/speedtest1.c", "-lm"],
                              ["--size", "25", "--verify", "--memdb"]),
        "Lua work.lua": (["-std=gnu99", "-DLUA_USE_POSIX"] + lua + ["-lm"], [ROOT + "/tests/speed/work.lua"]),
        "xxHash 256 MB": (["-I" + S + "/xxhash", OUT + "/hash.c"], []),
    }
    print("%-20s %-4s %s" % ("", "", "".join("%10s" % c for c, _ in COMPILERS)))
    for name, (build, args) in programs.items():
        for level in ("-O0", "-O2"):
            answers = set()
            exes = [OUT + "/" + c for c, _ in COMPILERS]
            made = [subprocess.Popen([path, "-w", level] + build + ["-o", e]) for (_, path), e in zip(COMPILERS, exes)]
            if any([m.wait() for m in made]):
                sys.exit("%s doesn't build" % name)
            best = [1e9] * len(exes)
            for _ in range(times if level != "-O0" else 1):
                for i, e in enumerate(exes):
                    t, text = run([e] + args)
                    best[i] = min(best[i], t)
                    answers.add(re.sub(rb" *[0-9.]+s$", b"", text, flags=re.M))
            print("%-20s %-4s %s%s" % (name, level, "".join("%9.2fs" % b for b in best), "" if len(answers) == 1 else "   THEY DON'T SAY THE SAME"))
    for f in (Q + "/sqlite3.c",):
        npkcee, _ = run([ROOT + "/build/npkcee", "-w", "-S", "-emit-llvm", f, "-o", OUT + "/out.ll"])
        clang, _ = run(["clang-20", "-w", "-O0", "-S", "-emit-llvm", f, "-o", OUT + "/out.ll"])
        print("C to LLVM IR, %s, %d lines: npkcee %.2fs, clang %.2fs" % (os.path.basename(f), open(f, errors="replace").read().count("\n"), npkcee, clang))


main()
