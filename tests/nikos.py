#!/usr/bin/env python3
"""NIKOS, a static analyser, on npkcee's code.

    tests/nikos.py [SUITE...]       boa dbz null uva ... or all of them

NIKOS comes with hundreds of small C programs, with and without faults, and says on which
lines it has to find what. This runs those with npkcee in Clang's place. Then it tries
`npkcee --nikos-verify` on the two programs in tests/nikos: one has five faults, each marked
with `//~`, and in the other there's nothing to find.

scripts/nikos.sh builds NIKOS, in build/nikos.
"""
import concurrent.futures, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NIKOS = os.environ.get("NIKOS", ROOT + "/build/nikos")
SUITES = NIKOS + "/src/analyzer/test/regression"
# What NIKOS says of npkcee's code is right, and more than it can say of Clang's.
KNOWN = {"48-volatile-unsafe.c": "it expects that what goes in a volatile array in one piece isn't known, and npkcee stores it value by value",
         "test-44-bit-field-warning.c": "it's sure of the fault, where Clang's code leaves it at a warning"}

CLANG = """#!{python}
import os, sys
words = sys.argv[1:]
if not any(w.endswith(".c") for w in words):
    os.execvp("clang-20", ["clang-20"] + words)
kept = [w for i, w in enumerate(words) if w != "-Xclang" and (i == 0 or words[i - 1] != "-Xclang")]
os.execv("{npkcee}", ["{npkcee}", "-w"] + kept)
"""
# npkcee's structs are packed ones with the gaps written out, and its unions are bytes.
ANALYZER = """#!/bin/sh
exec {nikos}/bin/ikos-analyzer -allow-dbg-mismatch "$@"
"""


def script(path, text):
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, 0o755)


def suite(tmp, name):
    words = [sys.executable, f"{SUITES}/{name}/runtest", "--no-colors", "--no-interactive", "--clang", tmp + "/clang",
             "--ikos-pp", NIKOS + "/bin/ikos-pp", "--ikos-analyzer", tmp + "/analyzer", "--taint-config", NIKOS + "/src/analyzer/taint_config.json"]
    r = subprocess.run(words, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600)
    done = re.findall(r"(?m)^\s*(\S+\.c)\b.*\.\.\. (.*)$", r.stdout)
    if not done and ".cpp" not in r.stdout:
        return 0, [f"{name}: nothing ran: {r.stdout[-300:]}"]
    return len(done), [f"{name}/{file}: {how}" for file, how in done if "Failed" in how and file not in KNOWN]


def verify(name):
    path = f"{ROOT}/tests/nikos/{name}"
    with open(path) as f:
        wanted = {n for n, line in enumerate(f, 1) if "//~" in line}
    env = dict(os.environ, PATH=NIKOS + "/bin:" + os.environ["PATH"])
    r = subprocess.run([ROOT + "/build/npkcee", "--nikos-verify", path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, timeout=100)
    found = {int(n) for n in re.findall(r":(\d+):\d+: (?:error|warning):", r.stdout)}
    if r.returncode or found != wanted:
        return [f"--nikos-verify {name}: lines {sorted(found)}, and it should be {sorted(wanted)}: {r.stdout[-600:]}"]
    return []


def main():
    if not os.path.exists(NIKOS + "/bin/ikos-analyzer"):
        print("NIKOS isn't here: scripts/nikos.sh builds it")
        return 2
    names = sys.argv[1:] or sorted(d for d in os.listdir(SUITES) if os.path.exists(f"{SUITES}/{d}/runtest") and d != "apron")
    bad, count = [], 0
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        script(tmp + "/clang", CLANG.format(python=sys.executable, npkcee=ROOT + "/build/npkcee"))
        script(tmp + "/analyzer", ANALYZER.format(nikos=NIKOS))
        for n, wrong in pool.map(lambda name: suite(tmp, name), names):
            count += n
            bad += wrong
    if not sys.argv[1:]:
        bad += verify("faults.c") + verify("sound.c")
    for b in bad:
        print(b)
    print(f"{count} of NIKOS's own tests in C, {len(bad)} wrong")
    return len(bad) > 0


if __name__ == "__main__":
    sys.exit(main())
