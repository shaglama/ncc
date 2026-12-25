#!/usr/bin/env python3
"""How a type is written in a message: the same as Clang writes it, for random types.

    tests/type_texts.py [COUNT] [SEED]
"""
import os, random, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = ["int", "char", "unsigned", "long", "double", "struct q", "union u", "enum e", "_Bool", "unsigned char", "signed char", "long double",
        "short", "float", "unsigned long", "long long", "unsigned short", "unsigned long long", "_Complex double", "void"]


def around(r, inner, deep, last):
    """`inner` as a declarator of something, and whether that can be nothing (void)."""
    k = r.random()
    if deep == 0 or k < 0.2:
        return inner, last
    if k < 0.6:
        # The qualifiers of a parameter, or of what a function returns, aren't part of its type.
        q = "" if last in ("function", "param") else r.choice(["", "", "", "const ", "volatile ", "const volatile "])
        return around(r, f"*{q}{inner}", deep - 1, "pointer")
    held = f"({inner})" if inner.startswith("*") else inner
    if k < 0.8 and last != "function":
        return around(r, f"{held}[{r.randint(1, 9)}]", deep - 1, "array")
    if last == "pointer":
        some = r.randint(0, 3)
        given = ", ".join(a_type(r, "", 2, "param") for _ in range(some)) or "void"
        if some and r.random() < 0.3:
            given += ", ..."
        return around(r, f"{held}({given})", deep - 1, "function")
    return inner, last


def a_type(r, name, deep, last):
    inner, last = around(r, name, deep, last)
    pointed = inner.startswith("*")
    base = r.choice(BASE if pointed else BASE[:-1])
    q = r.choice(["", "", "const ", "volatile ", "const volatile "]) if last not in ("function", "param") else ""
    return f"{q}{base} {inner}".rstrip()


def said(command, path, pattern):
    r = subprocess.run(command + [path], capture_output=True, text=True)
    out = {}
    for line in r.stderr.split("\n"):
        m = re.match(r"[^:]*:(\d+):\d+: error: " + pattern, line)
        if m:
            out[int(m.group(1))] = re.sub(r"\s", "", m.group(2))
    return out


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    types = [a_type(r, "*x", 4, "pointer") for _ in range(count)]
    with tempfile.TemporaryDirectory() as room:
        path = f"{room}/a.c"
        with open(path, "w") as f:
            f.write("struct q { int a; } q; union u { int b; }; enum e { E }; struct other { int a; } o; void f(void) {\n")
            f.writelines(f"{{ {t}; o = x; }}\n" for t in types)
            f.write("}\n")
        ours = said([f"{ROOT}/build/npkcee", "-w", "-fsyntax-only", "-ferror-limit=0"], path, r'what\'s assigned can\'t go from "(.*)" to "struct other"')
        theirs = said(["clang-20", "-w", "-fsyntax-only", "-ferror-limit=0"], path, r"assigning to 'struct other' from incompatible type '(.*?)'(?: \(aka|$)")
    wrong = same = 0
    for i, t in enumerate(types):
        a, b = ours.get(i + 2), theirs.get(i + 2)
        if b is None:
            continue                                    # Clang has something else against it
        if a == b:
            same += 1
            continue
        wrong += 1
        if wrong < 6:
            print(f"{t}\n  npkcee   {a}\n  Clang {b}")
    print(f"{same + wrong} types of {count}: {wrong} written in another way")
    return wrong > 0 or same < count // 2


sys.exit(main())
