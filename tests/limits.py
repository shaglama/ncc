#!/usr/bin/env python3
"""npkcee's limits: a program that goes up to one compiles, and one step more is refused.

Each of these makes a C program for a number, and the number's the limit that the source
has, with the few steps taken off that are always there. With one more, there has to be one message, the right one, and nothing else.
"""
import os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def included(folder, n):
    for i in range(1, n + 1):
        with open(f"{folder}/{i}.h", "w") as f:
            f.write(f'#include "{i + 1}.h"\n' if i < n else "int x;\n")
    return '#include "1.h"\n'


# what it is, the most that's fine, the message's number after that, the program for `n`, options
LIMITS = [
    ("files in files", 200, "PP-004", included, []),
    ("brackets in a condition", 199, "PP-044", lambda d, n: f"#if {'(' * n}1{')' * n}\nint x;\n#endif\n", []),
    ("! in a condition", 199, "PP-044", lambda d, n: f"#if {'! ' * n}1\n#endif\nint x;\n", []),
    ("macros in the arguments of macros", 200, "PP-014", lambda d, n: f"#define F(x) x\nint x = {'F(' * n}1{')' * n};\n", []),
    ("expansions", 1000, "PP-015", lambda d, n: f"#define ONE 1\nint x[] = {{ {'ONE, ' * n}}};\n", ["--max-expansions=1000"]),
    ("operators on operators", 3997, "SYN-090", lambda d, n: f"int f(int x) {{ return x{' + 1' * n}; }}\n", []),
    ("brackets in brackets", 399, "SYN-091", lambda d, n: f"int f(int x) {{ return {'(' * n}x{')' * n}; }}\n", []),
    ("blocks in blocks", 200, "SYN-091", lambda d, n: f"int f(int x) {{ {'{' * n}{'}' * n} return x; }}\n", []),
    ("pointers to pointers", 1000, "SYN-091", lambda d, n: f"int {'*' * n}x;\n", []),
]


def said(folder, program, options):
    with open(folder + "/a.c", "w") as f:
        f.write(program)
    r = subprocess.run([ROOT + "/build/npkcee", *options, "-ferror-limit=0", "-c", "a.c", "-o", "/dev/null"], cwd=folder, capture_output=True, text=True, errors="replace", timeout=60)
    return r.returncode, re.findall(r"\[NPKCEE-(\w+-\d+)\]", r.stderr), r.stderr


def main():
    bad = 0
    for what, most, code, program, options in LIMITS:
        with tempfile.TemporaryDirectory(prefix="npkcee-limits-") as folder:
            status, codes, text = said(folder, program(folder, most), options)
            if status or codes:
                bad += 1
                print(f"{what}, {most}: status {status}, {codes[:3]}: {text[:300]}")
            status, codes, text = said(folder, program(folder, most + 1), options)
            if status != 1 or codes != [code]:
                bad += 1
                print(f"{what}, {most + 1}: status {status}, {codes[:3]} and not {code}: {text[:300]}")
    print(f"{len(LIMITS)} limits, {bad} wrong")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
