#!/usr/bin/env python3
"""Reads and writes of volatile things that no program's output shows: are they still there once it's optimized?

    tests/unseen.py

Each line below reads or writes the volatile `it` so many times, whatever becomes of the value. The machine code at -O2
has to name it that often at least, as Clang's or GCC's does.
"""
import re, subprocess, sys, tempfile, os
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {"one int": "struct S { int x; }", "a few": "struct S { char a; short b; long c; }", "large": "struct S { long a[20]; }", "a union": "union S { int a; double b; }",
         "packed": "struct S { char a; long b; } __attribute__((packed))", "with bits": "struct S { unsigned a : 3, b : 20; }"}
RECORD = ["R c = it; (void)c;", "R c; c = it;", "it;", "(void)it;", "take(it);", "R c[2] = { it }; (void)c;", "struct { int i; R s; } w = { 1, it }; (void)w;", "R c = *&it; (void)c;",
          "R c = n ? it : other; (void)c;", "R c = (n++, it); (void)c;", "(void)(R){ 0 }, it;", "it = other;", "it = (R){ 0 };", "R c = ({ it; }); (void)c;", "many(1, it);", "it = it;"]
NUMBER = ["it;", "(void)it;", "int c = it; (void)c;", "it = 1;", "it++;", "it += 0;", "it, 1;", "n = 0 * it;", "n = it && 0;", "n = 0 && 1 || it;", "(void)(it ? 1 : 1);", "!it;", "-it;", "(void)&(int){ it };",
          "n = &(int){ it } ? 1 : 2;", "n = sizeof(int) + 0 * it;", "if (it) { }", "while (it) break;", "switch (it) { }", "for (; it; ) break;", "n = it - it;", "int c[2] = { it, it }; (void)c;", "(void)(char)it;",
          "n = it ? 1 : 1;", "n = (it, 0) || 0;", "(void)__builtin_expect(it, 0);"]

def one(job):
    kind, before, line = job
    twice = line in ("it = it;", "n = it - it;", "int c[2] = { it, it }; (void)c;", "it++;", "it += 0;")
    text = before + f"\nint n;\nvoid test(void) {{ {line} }}\n"
    counts = {}
    with tempfile.TemporaryDirectory() as tmp:
        open(f"{tmp}/a.c", "w").write(text)
        for name, cmd in (("clang", "clang-20"), ("gcc", "gcc"), ("npkcee", f"{ROOT}/build/npkcee")):
            p = subprocess.run([cmd, "-w", "-O2", "-fno-pic", "-S", f"{tmp}/a.c", "-o", f"{tmp}/a.s"], capture_output=True, text=True)
            if p.returncode: return f"{kind}: {line}: {name} doesn't take it: {p.stderr[:300]}"
            code = open(f"{tmp}/a.s").read()
            body = code[code.index("\ntest:"):]
            counts[name] = len(re.findall(r"\bit\b", body[:body.index("\tret") if "\tret" in body else None]))
    least = min(counts["clang"], counts["gcc"], 2 if twice else 1)
    return f"{kind}: {line}: it's there {counts['npkcee']} times, and {counts['clang']} with Clang, {counts['gcc']} with GCC" if counts["npkcee"] < least else ""

jobs = [(k, d + f";\ntypedef {d.split()[0]} S R;\nvolatile R it;\nextern R other;\nvoid take(R), many(int, ...);", l) for k, d in KINDS.items() for l in RECORD]
jobs += [(t, f"volatile {t} it;", l) for t in ("int", "unsigned char", "_Bool", "long", "_Atomic int") for l in NUMBER]
with ThreadPoolExecutor(os.cpu_count()) as pool: wrong = [w for w in pool.map(one, jobs) if w]
print("\n".join(wrong[:25]))
print(f"{len(jobs)} uses of volatile things, {len(wrong)} wrong")
sys.exit(wrong != [])
