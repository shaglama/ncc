#!/usr/bin/env python3
"""The values of bit-fields: of what type are they, once something is done with them?

    tests/bitfields.py

Each kind of field, at each width that matters, in each way that one can be read or changed, against Clang. GCC sees
x++ otherwise, and a field of more than 32 bits, so what it does isn't asked.
"""
import os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPES = {"signed char": 8, "unsigned char": 8, "short": 16, "unsigned short": 16, "int": 32, "unsigned": 32, "enum few": 32, "long": 64,
         "unsigned long": 64, "unsigned long long": 64, "_Bool": 1}
WAYS = ["F", "(F)", "+F", "(0, F)", "((0, F))", "F = 1", "F = -1", "F += 1", "F -= 3", "F *= 3", "F <<= 1", "F |= 2", "++F", "--F", "F++", "F--", "(0, F = 1)",
        "(F = 1, F)", "1 ? F : F", "0 ? F : 1", "1 ? F = 1 : F", "F ?: F", "(F = 1) ?: 5", "({ F; })", "({ F = 1; })", "(F = F2)", "(F = F2 = 1)", "s = t, s.f", "p->f = 1",
        "(p->f)++", "(F = 1) + F", "~F", "~(F = 1)", "-(F = 1)", "!F", "(F = 3) << 1", "(F = 3) >> 1"]
USES = ["-10 < (X)", "(X) - 5 < 0", "sizeof(+(X))", "(long long)-(X)", "(long long)~(X)", "((X) - 7) / 2 != 0", "(unsigned char)(X)"]

def main():
    parts, n = [], 0
    for ty, most in TYPES.items():
        for width in sorted({w for w in (1, 2, 7, 8, 15, 16, 17, 31, 32, 33, 63, 64) if w <= most}):
            body = []
            for way in WAYS:
                e = way.replace("F2", "s.g").replace("F", "s.f")
                for use in USES:
                    body.append(f"    fill(); out((long long)({use.replace('X', e)}));")
            if ty == "_Bool": body = [b for b in body if "s.f--" not in b and "--s.f" not in b]
            parts.append(f"static void part{n}(void) {{\n    struct {{ int before : 5; {ty} f : {width}; {ty} g : {width}; }} s, t, *p = &s;\n"
                         f"#undef fill\n#define fill() (s.f = 1, s.g = 0, t = s)\n    puts(\"{ty} : {width}\");\n" + "\n".join(body) + "\n}\n")
            n += 1
    text = ("#include <stdio.h>\nenum few { ONE, TWO };\nstatic int count;\nstatic void out(long long v) { printf(\"%lld%c\", v, ++count % %d ? ' ' : '\\n'); }\n"
            .replace("%d ?", f"{len(USES)} ?")) + "".join(parts) + "int main(void) {\n" + "".join(f"    part{i}();\n" for i in range(n)) + "    return 0;\n}\n"
    with tempfile.TemporaryDirectory() as tmp:
        open(f"{tmp}/a.c", "w").write(text)
        jobs = {}
        for name, cmd in (("clang", ["clang-20", "-O0"]), ("npkcee", [f"{ROOT}/build/npkcee"]), ("npkcee -O2", [f"{ROOT}/build/npkcee", "-O2"])):
            exe = f"{tmp}/{name.replace(' ', '')}"
            jobs[name] = (exe, subprocess.Popen(cmd + ["-w", f"{tmp}/a.c", "-o", exe], stderr=subprocess.PIPE, text=True))
        said = {}
        for name, (exe, job) in jobs.items():
            err = job.communicate()[1]
            if job.returncode: print(f"{name} doesn't take it:\n{err[:2000]}"); sys.exit(1)
            said[name] = subprocess.run([exe], capture_output=True, text=True, timeout=60).stdout.split("\n")
    wrong = 0
    for name in ("npkcee", "npkcee -O2"):
        field = ""
        for a, b in zip(said["clang"], said[name]):
            if ":" in a: field, row = a, 0
            else: row += 1
            if a != b:
                wrong += 1
                if wrong <= 20: print(f"{name}: {field}, line {row}: {b} and not {a}")
    print(f"{n} kinds of bit-field, {len(WAYS)} ways to use each: {wrong} go wrong")
    sys.exit(wrong != 0 or len(set(map(len, said.values()))) != 1)

main()
