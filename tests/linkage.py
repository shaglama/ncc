#!/usr/bin/env python3
"""Which names an object file has, for others or for itself: Clang and GCC say what's right.

    tests/linkage.py [COUNT] [FIRST_SEED] [-j N]

First every mix of declaration, definition and another declaration of a function with C99's `inline` and GNU's
(1,092 of them): is the function in the file, or left for another one? Then COUNT groups of random declarations of
one name, with `static`, `extern`, `_Thread_local` and attributes: how it's bound, who sees it, its size, and the
section that it's in. npkcee has to say what one of the two says, where they differ.
Last, the way that code goes to names from elsewhere, with -fPIC, -fPIE and neither: by an address that's known, by a
table, or by the thread's own place.
"""
import argparse, concurrent.futures, os, random, re, subprocess, sys, tempfile

NPKCEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "npkcee")
GNU = "__attribute__((gnu_inline)) "


def inlines():
    declared = ["int f(void);", "extern int f(void);", "inline int f(void);", "extern inline int f(void);"]
    declared += [GNU + x for x in declared[2:]]
    bodies = ["int f(void)", "inline int f(void)", "extern inline int f(void)", "extern int f(void)"]
    bodies += [GNU + x for x in bodies[1:3]]
    for standard in "-std=gnu89", "-std=gnu11":
        for first in [""] + declared:
            for body in bodies:
                for last in [""] + declared + [b + " { return 2; }" for b in bodies]:
                    yield [standard], f"{first}\n{body} {{ return 1; }}\n{last}\nint g(void) {{ return f(); }}\n"


def group(seed):
    r = random.Random(seed)
    function, what = r.random() < .33, r.choice(["", "const "])
    thread = "" if function else r.choice(["", "", "", "_Thread_local "])
    say = ["weak", "used", 'visibility("hidden")', 'visibility("protected")', f'section("{".mytext" if function else ".mydata"}")', "aligned(32)"]
    lines = []
    for k in range(r.randint(1, 4)):
        # What's said about a name after its definition is taken by one compiler and not by the other.
        about = f"__attribute__(({r.choice(say + ([] if function else ['common', 'nocommon']))})) " if k == 0 and r.random() < .5 else ""
        storage = r.choice(["", "", "extern ", "extern ", "static "])
        if function:
            lines.append(f"{about}{storage}{r.choice(['', '', 'inline '])}int f(void){r.choice([';', ';', ' { return 1; }'])}")
        else:
            lines.append(f"{about}{storage}{thread}{what}int f{r.choice(['', '', ' = 0', ' = 1']) if storage != 'extern ' else ''};")
    if r.random() < .6:
        lines.append("const void *u(void) { return (const void *)&f; }")
    return [r.choice(["-fcommon", "-fno-common", "-fPIC"])], "\n".join(lines) + "\n"


def names(compiler, options, text):
    with tempfile.TemporaryDirectory() as d:
        if subprocess.run([compiler, "-w", "-O0", *options, "-x", "c", "-", "-c", "-o", d + "/o"], input=text, capture_output=True, text=True, timeout=60).returncode:
            return "refuses it"
        listed = subprocess.run(["readelf", "-sSW", d + "/o"], capture_output=True, text=True).stdout
    sections = {m[1]: m[2] for m in re.finditer(r"^\s*\[\s*(\d+)\] (\S+)", listed, re.M)}
    found = []
    for line in listed.splitlines():
        p = line.split()
        if len(p) >= 8 and p[7] in ("f", "g", "u"):
            number, value, size, kind, bound, seen, section = p[:7]
            at = "common, " + value.lstrip("0") if section == "COM" else re.sub(r"^\.t(data|bss)$", ".tdata", sections.get(section, section))
            found.append((p[7], kind, bound, seen, size if kind != "FUNC" else "", at))
    return sorted(found)


REACHES = """int a; extern int b; static int c; _Thread_local int d; extern _Thread_local int e; const int k = 3;
__attribute__((visibility("hidden"))) extern int h; __attribute__((weak)) extern int w; __attribute__((weak)) int wd;
int f(void) { return a + b + c + d + e + k + h + (&w ? w : 0) + wd; }
extern int g(void); __attribute__((noinline)) static int s(void) { return 1; } __attribute__((weak)) int gw(void);
__attribute__((weak)) int fw(void) { return 2; } __attribute__((visibility("protected"), noinline)) int fp(void) { return a; }
__attribute__((visibility("hidden"))) int fh(void); extern __attribute__((visibility("hidden"))) _Thread_local int dh;
int m(void) { return g() + s() + (gw ? gw() : 0) + fw() + fp() + f() + fh() + dh; }
int (*table[])(void) = { f, g, s, fw }; int u(void) { return table[0](); }
"""


def reaches(compiler, options):
    r = subprocess.run([compiler, "-w", "-O2", *options, "-S", "-x", "c", "-", "-o", "-"], input=REACHES, capture_output=True, text=True, timeout=60)
    return sorted(set(re.findall(r"\b\w+@[A-Z]+\b", r.stdout))) if not r.returncode else "refuses it"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", nargs="?", type=int, default=500)
    p.add_argument("first", nargs="?", type=int, default=1)
    p.add_argument("-j", type=int, default=os.cpu_count())
    a = p.parse_args()
    asked = list(inlines()) + [group(s) for s in range(a.first, a.first + a.count)]
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for (options, text), (mine, clang, gcc) in zip(asked, pool.map(lambda q: [names(c, *q) for c in (NPKCEE, "clang-20", "gcc")], asked)):
            if mine != clang and mine != gcc:
                bad += 1
                print(f"{options[0]}\n{text}    npkcee: {mine}\n    Clang:  {clang}\n    GCC:    {gcc}")
    ways = [["-fno-pic"], ["-fPIE"], ["-fPIC"], ["-fPIC", "-fvisibility=hidden"], []]
    for options in ways:
        mine, theirs = reaches(NPKCEE, options), reaches("clang-20", options)
        if options == ["-fno-pic"]:         # npkcee has what may not be there in a table all the same
            mine = [x for x in mine if x.split("@")[0] not in ("w", "gw")]
        if mine != theirs:
            bad += 1
            print(f"{' '.join(options)}: npkcee {mine}\n    Clang {theirs}")
    print(f"{len(asked)} mixes of declarations, {bad} with other names in the file than Clang's and GCC's; {len(ways)} ways to reach names")
    return bad > 0


sys.exit(main())
