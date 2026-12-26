#!/usr/bin/env python3
"""Records with bit-fields that have no name, given to a function and returned: which compilers understand each other?

    tests/unnamed.py [--npkcee COMMAND]

Makes every record of one to three members from eleven kinds, that has a name in it somewhere. A bit-field without a name
isn't a member, and the ABI's text doesn't say if its bits count as a number or as padding. GCC says a number, and Clang
says padding, so in some records they use other registers for what comes next. npkcee has to do as Clang does, for every
one of them. How many aren't as GCC does them is only said (roadmap/AUDIT-ANSWERS.md, B1).
"""
import itertools, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
npkcee = sys.argv[2] if sys.argv[1:2] == ["--npkcee"] else f"{ROOT}/build/npkcee"
KINDS = ["float", "double", "int", "long", "char", "int : 5", "int : 32", "long : 64", "char : 0", "short : 9", "int = 11"]
FOLLOWS = "npkcee", "clang"

def record(i, kinds):
    names, text = [], ""
    for j, k in enumerate(kinds):
        if ":" in k: text += f" {k};"; continue
        names.append(f"m{j}")
        text += f" int m{j} : {k.split()[-1]};" if "=" in k else f" {k} m{j};"
    return names, f"struct s{i} {{{text} }};\n"

all_kinds = [k for n in (1, 2, 3) for k in itertools.product(KINDS, repeat=n) if any(":" not in x for x in k) and any(":" in x for x in k)]
types, callees, calls, texts = "", "", "", []
for i, kinds in enumerate(all_kinds):
    names, text = record(i, kinds)
    types += text; texts.append(text.strip())
    good = " && ".join(f"s.{x} == {j + 3}" for j, x in enumerate(names))
    start = " ".join(f"s.{x} = {j + 3};" for j, x in enumerate(names))
    callees += f"struct s{i} f{i}(struct s{i} s, long t, double u) {{ right = {good} && t == 19 && u == 2.5; {start} return s; }}\n"
    types += f"struct s{i} f{i}(struct s{i}, long, double);\n"
    calls += f"static int c{i}(void) {{ struct s{i} s; right = 0; {start} s = f{i}(s, 19, 2.5); return right && {good}; }}\n"
main = "int printf(const char *, ...);\nint main(void) {\n" + "".join(f"printf(\"%d\\n\", c{i}());\n" for i in range(len(all_kinds))) + "return 0; }\n"

with tempfile.TemporaryDirectory() as tmp:
    open(f"{tmp}/a.c", "w").write("int right;\n" + types + calls + main)
    open(f"{tmp}/b.c", "w").write("extern int right;\n" + types + callees)
    compilers = {"npkcee": npkcee, "clang": "clang-20", "gcc": "gcc"}
    for name, cmd in compilers.items():
        for half in "ab": subprocess.run([cmd, "-w", "-Wno-psabi", "-O1", "-c", f"{tmp}/{half}.c", "-o", f"{tmp}/{half}.{name}.o"], check=True)
    def differ(one, other):
        wrong = set()
        for a, b in ((one, other), (other, one)):
            subprocess.run(["gcc", f"{tmp}/a.{a}.o", f"{tmp}/b.{b}.o", "-o", f"{tmp}/x"], check=True)
            out = subprocess.run([f"{tmp}/x"], capture_output=True, text=True).stdout.split()
            assert len(out) == len(all_kinds), "it stopped"
            wrong |= {i for i, x in enumerate(out) if x != "1"}
        return wrong
    for name in compilers: assert not differ(name, name), f"{name} doesn't understand itself"
    wrong, aside = differ(*FOLLOWS), {o: len(differ("npkcee", o)) for o in ("clang", "gcc")}
    print("\n".join(texts[i] for i in sorted(wrong)[:20]))
    print(f"{len(all_kinds)} records with a bit-field that has no name: {len(wrong)} aren't as {FOLLOWS[1]} gives and returns them ({aside['gcc']} aren't as GCC does, {len(differ('clang', 'gcc'))} differ between GCC and Clang)")
sys.exit(wrong != set())
