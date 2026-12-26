#!/usr/bin/env python3
"""Compile C programs with npkcee at -O0 and -O2, run them, and compare what they do.

    tests/programs.py [-j N] [--with "NPKCEE OPTIONS"] [--clang] FILE.c...

What a program has to print and return is in FILE.c.expected if there is one (the
output, and 0): `--expect` writes those, from what Clang and GCC agree on, or from the
one of them that compiles the program at all, which it says. Otherwise Clang 20 and GCC each compile it, and npkcee's has to do the
same as theirs; a program on which those two disagree is reported, and proves nothing.
A line `/* npkcee: OPTIONS */` at the top gives options for that file, for all three.
"""
import argparse, concurrent.futures, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPKCEE = os.path.join(ROOT, "build", "npkcee")


def run(command, folder, seconds=20):
    try:
        r = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=seconds)
        return r.returncode, r.stdout + (b"\n--stderr--\n" + r.stderr if r.stderr else b"")
    except subprocess.TimeoutExpired:
        return "timeout", b""


def built_and_run(compiler, path, out, folder):
    libraries = [w for w in compiler if w.startswith("-l")]             # those come after what needs them
    code, text = run([w for w in compiler if w not in libraries] + [path, "-o", out, *libraries, "-lm"], os.path.dirname(path), 60)
    if code != 0:
        return "doesn't compile", text
    return run([out], folder)


def options_in(path):
    with open(path, errors="replace") as f:
        own = re.match(r"/\* npkcee: (.*?) \*/", f.readline())
    return own.group(1).split() if own else []


def expect(path, options):
    folder = tempfile.mkdtemp(prefix="npkcee-test-")
    said = {c: built_and_run([c, "-w"] + options + options_in(path), path, folder + "/" + c, folder) for c in ("clang-20", "gcc")}
    shutil.rmtree(folder)
    good = [c for c in said if said[c][0] == 0]
    if not good or len(good) == 2 and said["clang-20"] != said["gcc"]:
        return "Clang and GCC don't agree, so nothing is written"
    with open(path + ".expected", "wb") as f:
        f.write(said[good[0]][1])
    return "written" if len(good) == 2 else "written, from %s alone" % good[0]


def one(path, options, clang, zero):
    path = os.path.abspath(path)
    options = options + options_in(path)
    folder = tempfile.mkdtemp(prefix="npkcee-test-")
    try:
        if zero:
            wanted = (0, None)
            with open(path, errors="replace") as f:
                for said in re.findall(r"dg-(?:additional-)?options {? ?\"(.*?)\"", f.read()):
                    options = options + [o for o in said.split() if o in ("-fwrapv", "-fgnu89-inline") or o.startswith(("-std=", "-D"))]
        elif os.path.exists(path + ".expected"):
            with open(path + ".expected", "rb") as f:
                wanted = (0, f.read())
        else:
            wanted = built_and_run(["clang-20", "-w"] + options, path, folder + "/clang", folder)
            other = built_and_run(["gcc", "-w"] + options, path, folder + "/gcc", folder)
            if clang:
                other = wanted
            if wanted != other or wanted[0] == "doesn't compile":
                return path, "unclear", "Clang: %s\n%s\nGCC: %s\n%s" % (wanted[0], wanted[1].decode(errors="replace")[:600], other[0], other[1].decode(errors="replace")[:600])
        for level in ("-O0", "-O2"):
            got = built_and_run([NPKCEE, "-w", level] + options, path, folder + "/npkcee" + level, folder)
            if got[0] == "doesn't compile":
                return path, "refused", got[1].decode(errors="replace")[:1500]
            if zero and got[0] == 0:
                continue
            if zero:
                return path, "wrong", "at %s: returned %s\n%s" % (level, got[0], got[1].decode(errors="replace")[:300])
            if got != wanted:
                a, b = wanted[1].decode(errors="replace").split("\n"), got[1].decode(errors="replace").split("\n")
                where = next((i for i in range(max(len(a), len(b))) if a[i:i + 1] != b[i:i + 1]), 0)
                return path, "wrong", "at %s: returned %s for %s; line %d is %r for %r" % (level, got[0], wanted[0], where + 1, b[where:where + 1], a[where:where + 1])
        return path, "right", ""
    finally:
        shutil.rmtree(folder)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--with", dest="options", default="")
    p.add_argument("--clang", action="store_true", help="Clang alone says what's right")
    p.add_argument("--zero", action="store_true", help="all it has to do is return 0")
    p.add_argument("--expect", action="store_true", help="write the .expected files")
    p.add_argument("files", nargs="+")
    a = p.parse_args()
    if a.expect:
        for path in a.files:
            print(os.path.basename(path) + ": " + expect(os.path.abspath(path), a.options.split()))
        return
    counts = {"right": 0, "wrong": 0, "refused": 0, "unclear": 0}
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for path, verdict, why in pool.map(lambda f: one(f, a.options.split(), a.clang, a.zero), a.files):
            counts[verdict] += 1
            if verdict != "right":
                print("%s: %s\n    %s" % (os.path.relpath(path, ROOT), verdict, why.strip().replace("\n", "\n    ")))
    print("%d programs: " % len(a.files) + ", ".join("%d %s" % (n, v) for v, n in counts.items() if n or v == "right"))
    sys.exit(0 if counts["right"] == len(a.files) else 1)


if __name__ == "__main__":
    main()
