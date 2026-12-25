#!/usr/bin/env python3
"""Random macros, and random uses of them: does npkcee -E write what Clang's does, or GCC's?

    tests/random_pp.py [PROGRAMS] [SEED]

Macros with and without parameters, `...` with and without a name, # and ##, __VA_OPT__, macros
that name themselves and each other, uses that go over the end of what a macro stands for, and
#if over all of them. What's compared is the tokens, and # shows the spaces that were between
them. Where Clang and GCC differ about a space, either will do.
"""
import os, random, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ["A", "B", "C", "D", "E", "F", "G", "H"]
WORDS = NAMES + ["x", "y", "a1", "_b", "7", "42", "0x1f", "+", "-", "*", "<", ",", "(", ")", '"s t"', "'c'", ";", ".", "==", "[", "]"]


class Macro:
    def __init__(self, r, name):
        self.name = name
        self.params = None if r.random() < 0.35 else r.sample(["p", "q", "r"], r.choice([0, 1, 1, 2, 2, 3]))
        self.rest = None
        if self.params is not None and r.random() < 0.35:
            self.rest = r.choice(["__VA_ARGS__", "__VA_ARGS__", "rest"])
        self.body = self.made(r)

    def made(self, r):
        mine = (self.params or []) + ([self.rest] if self.rest else [])
        out = []
        for _ in range(r.choice([0, 1, 2, 3, 3, 4, 5, 7])):
            k = r.random()
            if mine and k < 0.30:
                out.append(r.choice(mine))
            elif mine and k < 0.42:
                out.append("#" + r.choice(["", " "]) + r.choice(mine))
            elif k < 0.54:
                # Only what makes one token, whatever's in the arguments' place: so a name goes first, or nothing.
                out.append(r.choice(["n", "k9", "A"]) + r.choice([" ## ", "##"]) + r.choice(["z", "1", "B", "_"]))
            elif mine and k < 0.60:
                out.append(r.choice(["n", "B"]) + " ## " + r.choice(mine))
            elif mine and k < 0.63:
                out.append(r.choice(mine) + "##" + r.choice(mine))
            elif self.rest and k < 0.69:
                out.append(", ##" + r.choice(["", " "]) + self.rest)
            elif self.rest and k < 0.76:
                inner = " ".join(r.choice(mine + ["x", ",", "+", "A", "(3)"]) for _ in range(r.randint(0, 3)))
                out.append(r.choice(["", "", "", "#"]) + f"__VA_OPT__({inner})")
            elif k < 0.90:
                out.append(use(r, 1, r.choice(NAMES)))
            else:
                w = r.choice(WORDS)
                out.append(w if w not in "()" else "x")
        text = ""
        for w in out:
            text += r.choice([" ", " ", "", "  ", " /* c */ "] if not text or not re.match(r"[\w']", w) or not re.search(r"\w$", text) else [" ", "  "]) + w
        return text.strip()

    def __str__(self):
        head = f"#define {self.name}"
        if self.params is not None:
            head += "(" + ", ".join(self.params + ([] if not self.rest else ["..."] if self.rest == "__VA_ARGS__" else [self.rest + "..."])) + ")"
        return head + " " + self.body


ARITY = {}


def use(r, deep, name=None):
    name = name or r.choice(NAMES)
    n = ARITY.get(name)
    if n is None or r.random() < 0.08:
        return name                                             # with no arguments, now and then
    low, more = n
    count = low + (r.randint(0, 3) if more else 0)
    return name + r.choice(["", "", " "]) + "(" + ",".join(argument(r, deep + 1) for _ in range(max(count, 1 if low else 0))) + ")"


def argument(r, deep):
    out = []
    for _ in range(r.choice([0, 1, 1, 1, 2, 3])):
        if deep < 4 and r.random() < 0.35:
            out.append(use(r, deep))
        elif r.random() < 0.1:
            out.append("(" + argument(r, deep + 1) + "," + argument(r, deep + 1) + ")")
        else:
            w = r.choice(WORDS)
            out.append("w" if w in "()," else w)
    text = r.choice(["", "", " "])
    for w in out:
        text += w + r.choice([" ", " ", "  "])
    return text if r.random() < 0.3 else text.rstrip()


def number(r, deep=0):
    """What an #if can ask: only what has an answer in C, so that all have to agree."""
    k = r.random()
    if deep > 4 or k < 0.25:
        return r.choice(["0", "1", "2", "3", "7", "0x7fffffffffffffff", "0xffffffffffffffff", "1u", "5U", "010", "'a'", "'\\n'", "'\\377'", "100", "63", "defined M1", "defined(M9)",
                         "M1", "M2", "M3(4)", "M3(1u)", "nothing", "0b101", "true", "false", "18446744073709551615u", "4294967296"])
    a, b = number(r, deep + 1), number(r, deep + 1)
    if k < 0.40:
        return r.choice(["-", "~", "!", "+"]) + "(" + a + ")"
    if k < 0.48:
        return f"({a} ? {b} : {number(r, deep + 1)})"
    if k < 0.54:
        return r.choice([f"(0 && ({a} / 0))", f"(1 || ({a} % 0))", f"({a} ? 3 : 1 << 2)", f"({a} << ({b} & 15))", f"({a} >> ({b} & 63))"])
    if k < 0.60:
        return f"({a} {r.choice(['/', '%'])} (({b} & 0xff) + 1))"
    op = r.choice(["+", "-", "*", "&", "|", "^", "==", "!=", "<", ">", "<=", ">=", "&&", "||"])
    return f"({a} {op} {b})" if op in "+-*" or r.random() < 0.6 else f"{a} {op} {b}"


def questions(r):
    lines = ["#define M1 1", "#define M2 (M1 + 0x10u)", "#define M3(x) (x * -3)"]
    for i in range(40):
        lines += [f"#if {number(r)}", f"@{i + 100} yes", "#else", f"@{i + 100} no", "#endif"]
    return "\n".join(lines) + "\n"


def program(r):
    ARITY.clear()
    macros = []
    for name in NAMES:
        m = Macro(r, name)
        macros.append(m)
        ARITY[name] = None if m.params is None else (len(m.params), m.rest is not None)
    # Bodies were made before all were known: again, now that they are.
    for m in macros:
        m.body = m.made(r)
    lines = [str(m) for m in macros] + ["#define STR(...) #__VA_ARGS__", "#define SHOW(...) STR(__VA_ARGS__)"]
    for i in range(12):
        lines.append(f"@{i} SHOW({use(r, 0)}) {use(r, 0)} {r.choice(['', '(1)', '(2,3)', '()'])}")
    return "\n".join(lines) + "\n" + questions(r)


def lines_of(text):
    """What came of each use, as its tokens. The mark is an @, which is in nothing else."""
    out = {}
    for part in text.split("@")[1:]:
        tokens = re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\.?\d(?:[eEpP][+-]|[\w.])*|\w+|##|==|\S', part)
        out[tokens[0]] = tokens[1:]
    return out


def spaced(tokens):
    """Every character but the spaces, each with whether a space is in front of it."""
    out, space = [], False
    for c in "\n".join(tokens or ["nothing at all"]):
        if c != " ":
            out.append((c, space))
        space = c == " "
    return out


def fine(mine, clang, gcc):
    if mine == clang or mine == gcc:
        return True
    mine, clang, gcc = spaced(mine), spaced(clang), spaced(gcc)
    return [c for c, _ in mine] == [c for c, _ in clang] == [c for c, _ in gcc] and all(m in (c, g) for m, c, g in zip(mine, clang, gcc))


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    wrong = asked = refused = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(count):
            r = random.Random(seed * 1000003 + i)
            text = program(r)
            open(tmp + "/a.c", "w").write(text)
            # Uses that are mistakes, for one with too few arguments, are left out.
            for _ in range(3):
                p = subprocess.run(["clang-20", "-std=gnu2x", "-w", "-E", "-P", "-ferror-limit=0", "a.c"], cwd=tmp, capture_output=True, text=True, timeout=20)
                bad = {int(n) for n in re.findall(r"^a\.c:(\d+):\d+: error", p.stderr, re.M)}
                if not bad:
                    break
                kept = open(tmp + "/a.c").read().split("\n")
                open(tmp + "/a.c", "w").write("\n".join("" if k in bad and l.startswith("@") else l for k, l in enumerate(kept, 1)))
            said = []
            for cc in (ROOT + "/build/npkcee", "clang-20", "gcc"):
                p = subprocess.run([cc, "-std=gnu2x", "-w", "-E", "-P", "-x", "c", "a.c"], cwd=tmp, capture_output=True, text=True, timeout=20)
                said.append((p.returncode, lines_of(p.stdout), p.stderr))
            mine, clang, gcc = said
            if clang[0] and gcc[0]:
                refused += 1
                if mine[0] not in (0, 1) or mine[0] == 0:
                    wrong += 1
                    print(f"program {i} of seed {seed}: both refuse it, and npkcee says {mine[0]}: {clang[2][:200]}")
                continue
            if mine[0] and (clang[0] or gcc[0]):
                refused += 1
                continue
            for k in clang[1]:
                asked += 1
                if not fine(mine[1].get(k), clang[1][k], gcc[1].get(k)):
                    wrong += 1
                    if wrong < 6:
                        print(f"program {i} of seed {seed}, line @{k}:\n  npkcee   {mine[1].get(k)}\n  Clang {clang[1][k]}\n  GCC   {gcc[1].get(k)}\n  {mine[2][:200]}")
    print(f"{asked} uses of macros and of #if in {count} programs ({refused} refused), {wrong} wrong")
    return wrong > 0


if __name__ == "__main__":
    if len(sys.argv) > 3:
        print(program(random.Random(int(sys.argv[2]) * 1000003 + int(sys.argv[3]))))
        sys.exit()
    sys.exit(main())
