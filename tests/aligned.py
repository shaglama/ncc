#!/usr/bin/env python3
"""How far may a thing in memory be out of step? npkcee has to promise LLVM no more than is true.

    tests/aligned.py [COUNT [SEED]]

A load that's said to be aligned to 16 can be turned into an instruction that faults when it
isn't, so a promise that's too big is a mistake that may not show for years. This makes COUNT
random places (2,000 if not said) - members of packed and aligned structs, in arrays in
structs, through pointers and through sums with pointers - copies structs to and from more
of them, and compares what npkcee says of each with what Clang says. Where Clang promises less, npkcee is wrong. Where npkcee promises less that's
only counted: for `*(packed.array + i)` Clang believes the pointer's type, and npkcee what it's of.
LESS=1 in the environment shows some of those.
"""
import os, random, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCALARS = ["char", "short", "int", "long", "float", "double", "long double", "__int128"]


def struct(r, made):
    """Another struct in `made`: (name, what it says, members as (name, type, how many))."""
    n = len(made)
    members, text = [], []
    for i in range(r.randint(1, 4)):
        t = r.choice(made)[0] if made and r.random() < 0.35 else r.choice(SCALARS)
        many = r.randint(1, 4) if r.random() < 0.4 else 0
        extra = r.choice([" __attribute__((aligned(16)))", " __attribute__((packed))", " __attribute__((packed, aligned(2)))"]) if r.random() < 0.15 else ""
        members.append((f"m{i}", t, many))
        text.append(f"{t} m{i}" + (f"[{many}]" if many else "") + extra + ";")
    after = r.choice(["", "", " __attribute__((packed))", " __attribute__((packed, aligned(4)))", " __attribute__((aligned(32)))"])
    made.append((f"struct s{n}", f"struct s{n} {{ {' '.join(text)} }}{after};", members))


def place(r, made, whole=False):
    """A place of a scalar type, or with `whole` of a struct: (its text, its type, the parameters and what else it needs)."""
    types = {m[0]: m[2] for m in made}
    at = r.choice(made)[0]
    text = r.choice(["p->", "(*p).", "p[i].", "p[2].", "(p + i)->", "g.", "l.", "(&g)->", "(&g + 1)[-1]."])
    now = at
    while now in types and not (whole and text[-1] != "." and r.random() < 0.5):
        if text[-1] not in ".>":
            text += "."
        name, now, many = r.choice(types[now])
        text += name
        if many:
            text = r.choice([f"{text}[i & 1]", f"{text}[{r.randrange(many)}]", f"*({text} + i)", f"*({text} + {r.randrange(many)})", f"(&{text}[0])[i]"])
            if text[0] == "*":
                text = f"({text})"
    if text[-1] in ".>":                                     # nothing was chosen: all of it
        text = "(*p)"
    return text, now, at


def copies(ir):
    """Of each function that copies a struct: what's promised of where it goes, and of where it's from."""
    found = {}
    for name, body in re.findall(r"^define [^\n]*@([wr]\d+)\([^\n]*\{\n(.*?)^\}", ir, re.M | re.S):
        marked = [re.findall(r"ptr align (\d+) ", line) for line in re.findall(r"call void @llvm\.memcpy[^\n]*", body)]
        found[name] = (int(marked[-1][0]), int(marked[0][1])) if marked else None
    return found


def loads(ir):
    found = {}
    for name, body in re.findall(r"^define [^\n]*@(f\d+)\([^\n]*\{\n(.*?)^\}", ir, re.M | re.S):
        marked = re.findall(r"= load volatile [^\n]*, align (\d+)", body)
        found[name] = int(marked[-1]) if marked else None
    return found


def main():
    count, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 2000, int(sys.argv[2]) if len(sys.argv) > 2 else 1
    r, bad, seen, less = random.Random(seed), 0, 0, 0
    with tempfile.TemporaryDirectory(prefix="npkcee-aligned-") as tmp:
        while seen < count:
            made = []
            for _ in range(8):
                struct(r, made)
            places = [place(r, made) for _ in range(100)]
            wholes = [w for w in (place(r, made, True) for _ in range(60)) if w[1] not in SCALARS]
            with open(tmp + "/a.c", "w") as f:
                f.write("\n".join(m[1] for m in made) + "\n")
                for k, (text, t, at) in enumerate(places):
                    # Volatile, so that it can be told from every other load.
                    text = re.sub(r"\bg\b", f"g{k}", text)
                    f.write(f"extern volatile {at} g{k}; void use{k}(volatile {at} *);\n")
                    outer = f"volatile {at} l; use{k}(&l);" if re.search(r"\bl\.", text) else ""
                    f.write(f"{t} f{k}(volatile {at} *p, long i) {{ {outer} return {text}; }}\n")
                for k, (text, t, at) in enumerate(wholes):
                    text = re.sub(r"\bg\b", f"h{k}", text)
                    f.write(f"extern {at} h{k};\n")
                    outer = f"{at} l; use0(&l);" if re.search(r"\bl\.", text) else ""
                    f.write(f"void w{k}({at} *p, long i, {t} *q) {{ {outer} {text} = *q; }}\nvoid r{k}({at} *p, long i, {t} *q) {{ {outer} *q = {text}; }}\n")
            said, whole = [], []
            for c in (ROOT + "/build/npkcee", "clang-20"):
                out = subprocess.run([c, "-w", "-O0", "-S", "-emit-llvm", tmp + "/a.c", "-o", "-"], capture_output=True, text=True, timeout=60)
                if out.returncode:
                    sys.exit(f"{c}: {out.stderr[:2000]}")
                said.append(loads(out.stdout))
                whole.append(copies(out.stdout))
            for k, (text, t, at) in enumerate(wholes):
                for way in "wr":
                    ours, theirs = whole[0].get(f"{way}{k}"), whole[1].get(f"{way}{k}")
                    seen += 1
                    if ours is None or theirs is None or ours[0] > theirs[0] or ours[1] > theirs[1]:
                        bad += 1
                        if bad < 8:
                            print(f"{text} ({t}, p points to {at}), {'written' if way == 'w' else 'read'}: npkcee says {ours}, Clang {theirs}\n   " + "\n   ".join(m[1] for m in made))
            for k, (text, t, at) in enumerate(places):
                ours, theirs = said[0].get(f"f{k}"), said[1].get(f"f{k}")
                seen += 1
                if ours is None or theirs is None or ours > theirs:
                    bad += 1
                    if bad < 8:
                        print(f"{text} ({t}, p points to {at}): npkcee says {ours}, Clang {theirs}\n   " + "\n   ".join(m[1] for m in made))
                if ours and theirs and ours < theirs:
                    less += 1
                    if os.environ.get("LESS") and less < 12:
                        print(f"{text} ({t}): npkcee {ours}, Clang {theirs}")
    print(f"{seen} places: npkcee promises more than Clang of {bad}, and less of {less}")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
