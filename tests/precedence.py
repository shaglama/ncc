#!/usr/bin/env python3
"""Expressions with as few brackets as C needs: does npkcee read them as Clang does?

    tests/precedence.py [COUNT] [SEED]

Random rows of operators, casts, sizeof, ?: and commas over a few numbers and pointers, worked out
by the compiler and, once more, when the program runs.
"""
import os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BINARY = ["*", "/", "%", "+", "-", "<<", ">>", "<", ">", "<=", ">=", "==", "!=", "&", "^", "|", "&&", "||"]
UNARY = ["-", "~", "!", "+", "- -", "!!", "~-", "(char)", "(unsigned)", "(long)", "sizeof ", "sizeof (int)*", "(short)-", "_Alignof(long)+"]


def one(r, atoms):
    out = r.choice(atoms)
    if r.random() < 0.35:
        out = r.choice(UNARY) + out
    return out


def row(r, atoms, deep=0):
    out, after_shift = one(r, atoms), False
    for _ in range(r.randint(1, 6)):
        k = r.random()
        if k < 0.12 and deep < 3:
            out += " ? " + row(r, atoms, deep + 1) + " : " + row(r, atoms, deep + 1)
            after_shift = True                              # its last part can end in one
            continue
        op = r.choice(BINARY if not after_shift else BINARY[5:])
        after_shift = op in ("<<", ">>")              # its right side is what it says: 0 to 31
        if op in "/%":                                      # never by 0
            out += f" {op} {r.choice(['3', '7u', '(5)', '11L'])}"
        elif op in ("<<", ">>"):
            out += f" {op} {r.choice(['1', '2', '(3)'])}"
        else:
            out += f" {op} {one(r, atoms)}"
    return out


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    known = ["1", "2", "3u", "4", "5L", "0", "6", "9", "'a'", "0x10", "(2)", "7u"]
    variables = ["a", "b", "c", "d", "u", "l", "p[1]", "*p", "s.m", "q->m", "f(3)", "a", "b", "(a, 4)", "*&b", "p[2]"]
    lines = ["extern int printf(const char *, ...);", "struct s { int m; } s = { 8 }, *q = &s; int a = 5, b = 3, c = -7, d, n[4] = { 9, -2, 6 }, *p = n; unsigned u = 12; long l = -4;",
             "int f(int x) { return x * 2 - 1; }"]
    asked = []
    for i in range(count):
        # What overflows, or shifts a number below 0, isn't asked about twice: -fwrapv gives it an answer.
        asked += [row(r, known), row(r, known), row(r, variables)]
        lines.append(f"enum {{ e{i} = ({asked[-3]}) != 0 }}; long g{i} = ({asked[-2]});")
    lines.append("int main(void) {")
    lines += [f'    printf("%d %ld %ld\\n", e{i}, g{i}, (long)({asked[3 * i + 2]}));' for i in range(count)] + ["    return 0;", "}"]
    with tempfile.TemporaryDirectory() as tmp:
        open(tmp + "/a.c", "w").write("\n".join(lines) + "\n")
        said = []
        for cc in (ROOT + "/build/npkcee", "clang-20"):
            p = subprocess.run([cc, "-w", "-O0", "-fwrapv", "a.c", "-o", "a"], cwd=tmp, capture_output=True, text=True)
            if p.returncode:
                print(f"{cc} refuses it:\n" + p.stderr[:1500])
                return 1
            said.append(subprocess.run([tmp + "/a"], capture_output=True, text=True).stdout.split())
    wrong = [(e, x, y) for e, x, y in zip(asked, *said) if x != y]
    for e, x, y in wrong[:6]:
        print(f"{e}\n  npkcee {x}, Clang {y}")
    print(f"{len(asked)} expressions, {len(wrong)} wrong")
    return bool(wrong) or len(said[0]) != len(asked)


if __name__ == "__main__":
    sys.exit(main())
