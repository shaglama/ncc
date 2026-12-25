#!/usr/bin/env python3
"""GCC's largest collection of C tests, gcc.dg, which scripts/suites.sh fetches: what a compiler takes, and what not.

    tests/diagnoses.py [-j N] [--list] [PART]            PART k/n: only every n-th test, from the k-th

A test with a `dg-error` in it has to be refused. Any other has to compile, and to give 0 if it's one that
runs. Those in tests/diagnoses_known.txt go another way, for the reasons given there, and one of them that
doesn't is a mistake in the list. --list shows what goes another way and why, whether it's known or not.

What the tests expect of warnings and of optimizing isn't looked at. Tests that ask for something npkcee's
targets don't have (another processor, decimal floating point, LTO and the like) are left out.
"""
import argparse, concurrent.futures, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS = ROOT + "/build/suites/gcc-tests/gcc/testsuite/gcc.dg"
NPKCEE = ROOT + "/build/npkcee"
HERE = re.compile(r"x86_64|i\?86|\*-\*-\*|linux|lp64|int32|native|\|\|")
NOT_HERE = re.compile(r"dg-require-effective-target\s+(\{?\s*)(dfp|lto|int128|vect|ilp32|bitint|offload|size20|tls_run|pie_enabled|powerpc|arm|mips|sparc|label_values_x)")
KEPT = re.compile(r"-(std=|ansi|D|O|U|funsigned|fsigned|include|trigraphs|fwrapv|fno-common|fcommon|fgnu89|fms-ext|fplan9|ffree|fno-built|lm|w$|pedantic)")


def options(text):
    m = re.search(r'dg-options\s+(?:"([^"]*)"|\{([^}]*)\})', text)
    words = (m.group(1) or m.group(2) or "").replace('"', "").split() if m else ["-pedantic-errors"]
    m = re.search(r'dg-additional-options\s+"([^"]*)"\s*\}', text)
    words = [w for w in words + (m.group(1).split() if m else []) if KEPT.match(w)]
    return words if any(w.startswith("-std") or w == "-ansi" for w in words) else words + ["-std=gnu17"]


def one(name, folder):
    """None for a test that's left out, "" for one that goes as it should, or what's different."""
    path = f"{TESTS}/{name}.c"
    text = open(path, errors="replace").read()
    m = re.search(r"dg-do\s+(\w+)", text)
    runs = m is not None and m.group(1) == "run"
    target = re.search(r"dg-do\s+\w+\s*\{\s*target\s+([^}]*)", text)
    if target and not HERE.search(target.group(1)) or NOT_HERE.search(text) or 'dg-skip-if "" { *-*-* }' in text:
        return None
    wrong = re.search(r"dg-error|dg-bogus-x", text) is not None
    exe = f"{folder}/{name}"
    words = [NPKCEE, "-w", *options(text), path, "-o", exe] + (["-lm"] if runs else ["-c"])
    try:
        r = subprocess.run(words, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=60)
    except subprocess.TimeoutExpired:
        return "takes more than a minute"
    try:
        if r.returncode not in (0, 1):
            return f"status {r.returncode}: {r.stderr[:200]}"
        if r.returncode:
            m = re.search(r"error: .*", r.stderr)
            return "" if wrong else "refused: " + (m.group(0) if m else r.stderr)[7:160]
        if wrong:
            return "taken, and it has mistakes"
        if runs:
            try:
                r = subprocess.run([exe], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
            except subprocess.TimeoutExpired:
                return "runs for more than 20 seconds"
            if r.returncode:
                return f"gives {r.returncode} when it runs"
        return ""
    finally:
        if os.path.exists(exe):
            os.unlink(exe)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--list", action="store_true")
    p.add_argument("part", nargs="?", default="1/1")
    a = p.parse_args()
    k, n = map(int, a.part.split("/"))
    known = {line.strip() for line in open(ROOT + "/tests/diagnoses_known.txt") if line.strip() and not line.startswith("#")}
    names = sorted(f[:-2] for f in os.listdir(TESTS) if f.endswith(".c"))[k - 1::n]
    count = other = bad = 0
    with tempfile.TemporaryDirectory(prefix="npkcee-dg-") as folder, concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for name, said in zip(names, pool.map(lambda x: one(x, folder), names)):
            if said is None:
                continue
            count += 1
            other += said != ""
            surprise = bool(said) != (name in known)
            bad += surprise
            if a.list and said or surprise and not a.list:
                print(f"{name}: " + (said.replace("\n", " ") or "goes as it should, though it's in the list"))
    print(f"{count} tests of what's taken: {count - other} go as they should, {other} don't, {bad} are a surprise")
    return bad > 0


sys.exit(main())
