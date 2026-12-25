#!/usr/bin/env python3
"""Which types go together, however they're spelled, and how large they are: the same as Clang says?

    tests/type_pairs.py [PAIRS] [SEED]

Random types are written as C writes them, with the words of each in any order, and few enough
kinds that two of them are often the same. For each pair the program holds whether they're
compatible, and for each type its size and its alignment. Where Clang says otherwise, GCC is asked
too: Clang holds the qualifiers of what a function returns to be a part of it, and C17 doesn't.
"""
import os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = ["char", "signed char", "unsigned char", "short", "short int", "unsigned short int", "signed short", "int", "signed", "signed int", "unsigned",
         "unsigned int", "long", "long int", "signed long int", "unsigned long", "unsigned long int", "long long", "unsigned long long int", "signed long long",
         "float", "double", "long double", "_Bool", "__int128", "unsigned __int128", "_Complex double", "float _Complex", "long double _Complex"]
OTHER = ["struct s", "struct r", "union u", "enum e", "enum big", "word", "row", "op", "__typeof__(n)", "__typeof__(int[3])"]
START = """struct s { int a; }; struct r { char c; long b : 3; }; union u { short s[5]; float f; };
enum e { A, B }; enum big { C = -1, D = 5000000000 };
typedef unsigned int word; typedef int row[4]; typedef int op(int, char); const long n;
"""


def base(r):
    if r.random() < 0.25:
        words = [r.choice(OTHER)]
    else:
        words = r.choice(WORDS).split()
        r.shuffle(words)
    for q in ("const", "volatile"):
        if r.random() < 0.12 and "enum" not in words[0]:         # neither GCC nor Clang goes by the Standard there
            words.insert(r.randint(0, len(words)), q)
    return " ".join(words)


def kind_of(b):
    return "array" if "row" in b or "[3]" in b else "function" if "op" in b.split() else "value"


def written(r, deep=0):
    """A type: its text, and its kind."""
    b = base(r)
    last = kind_of(b)
    steps = [r.choice(["pointer", "pointer", "array", "function"]) for _ in range(r.choice([0, 0, 1, 1, 2, 3]))]
    d = ""
    kinds = []
    for i, step in enumerate(steps):                            # from the name outwards
        of = steps[i + 1] if i + 1 < len(steps) else last
        if step == "array" and of == "function" or step == "function" and (of != "pointer" and of != "value" or deep > 1):
            step = "pointer"                                    # C has none like that
        kinds.append(step)
        if step == "pointer":
            d = "*" + r.choice(["", "", "", " const ", " volatile "]) + d
            continue
        if kinds[-2:-1] == ["pointer"]:
            d = "(" + d + ")"
        d += "[%s]" % r.choice("134") if step == "array" else "(" + params(r, deep) + ")"
    return f"{b} {d}", (kinds + [last])[0]


def params(r, deep):
    if r.random() < 0.2:
        return r.choice(["", "void"])
    out = []
    for _ in range(r.randint(1, 2)):
        out.append(written(r, deep + 1)[0])
    return ", ".join(out) + (", ..." if r.random() < 0.2 else "")


def main():
    pairs = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    types = []
    while len(types) < pairs // 4:
        types.append(written(r))
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        text = START
        asked = []
        for i in range(pairs):
            a, b = r.choice(types), r.choice(types) if r.random() < 0.5 else None
            if b is None:                                       # one word more or less
                k = r.randrange(len(types))
                b = types[k]
                a = (r.choice(["const ", "volatile ", "", ""]) + b[0], b[1]) if b[1] == "value" else types[k]
            asked.append(f"{a[0]}   and   {b[0]}")
            text += f"int c{i} = __builtin_types_compatible_p({a[0]}, {b[0]}) + 2 * __builtin_types_compatible_p({a[0]} *, {b[0]} *);\n" \
                if a[1] == b[1] == "value" and "(" not in a[0] + b[0] else f"int c{i} = __builtin_types_compatible_p({a[0]}, {b[0]});\n"
        for i, (t, kind) in enumerate(types):
            asked.append(t)
            text += f"int s{i} = sizeof({t}) * 100 + _Alignof({t});\n" if kind != "function" else f"int s{i} = 0;\n"
        text += f"int main(void) {{ int all[] = {{ {', '.join([f'c{i}' for i in range(pairs)] + [f's{i}' for i in range(len(types))])} }};\n" \
            "for (int i = 0; i < (int)(sizeof all / sizeof *all); i++) __builtin_printf(\"%d\\n\", all[i]); }\n"
        open(tmp + "/a.c", "w").write(text)
        said = []
        for cc in (ROOT + "/build/npkcee", "clang-20", "gcc"):
            p = subprocess.run([cc, "-std=gnu17", "-w", "a.c", "-o", "a"], cwd=tmp, capture_output=True, text=True)
            if p.returncode:
                print(f"{cc} refuses it:\n" + p.stderr[:1500])
                return 1
            said.append(subprocess.run([tmp + "/a"], capture_output=True, text=True).stdout.split())
    if any(len(a) != len(asked) for a in said):
        print("not every answer is there")
        return 1
    for what, x, y, z in zip(asked, *said):
        if x != y and x != z:
            bad += 1
            if bad < 8:
                print(f"{what}: {x}, and Clang {y}, and GCC {z}")
    print(f"{pairs} pairs of types and {len(types)} types, {bad} wrong ({sum(a != '0' for a in said[1][:pairs])} pairs go together)")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
