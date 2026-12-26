#!/usr/bin/env python3
"""Every operator between numbers of every two types: which type comes out, and which value?

    tests/number_pairs.py [HOWMANY] [SEED] [rounds]

Each pair of types with each operator, once worked out by npkcee itself and once by the program, against Clang.
HOWMANY is how many values to try for each. What C leaves open (a sum of signed numbers that overflows, a shift that's
too far, a floating number that has no place in an integer) isn't asked: the values are small enough. With `rounds`
it's floating numbers that have to be rounded, in each of the four ways, with FENV_ACCESS on.
"""
import os, random, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# A type, what its values can be, and whether it's an integer.
SMALL = [0, 1, 2, 3, 5, 7, 100, 127]
SIGNED = SMALL + [-1, -2, -7, -100, -128]
FLOATS = [0.0, 1.0, 0.5, 2.25, 100.0, 3.0, -1.0, -0.75, -7.5]
TYPES = [("_Bool", [0, 1], True), ("char", SIGNED, True), ("signed char", SIGNED, True), ("unsigned char", SMALL + [128, 255], True),
         ("short", SIGNED + [-32768, 32767], True), ("unsigned short", SMALL + [65535, 32768], True), ("int", SIGNED, True),
         ("unsigned", SMALL + [0xffffffff, 0x80000000], True), ("enum few", SMALL, True), ("enum below", SIGNED, True), ("long", SIGNED, True),
         ("unsigned long", SMALL + [2**64 - 1, 2**63], True), ("long long", SIGNED, True), ("unsigned long long", SMALL + [2**64 - 1], True),
         ("__int128", SIGNED, True), ("unsigned __int128", SMALL, True), ("_BitInt(5)", [0, 1, 3, 7, 15, -1, -2, -16], True),
         ("unsigned _BitInt(9)", [0, 1, 3, 7, 511, 256], True), ("_BitInt(40)", SIGNED, True), ("unsigned _BitInt(64)", SMALL + [2**64 - 1], True),
         ("float", FLOATS, False), ("double", FLOATS, False), ("long double", FLOATS, False)]
KINDS = ["_Bool", "char", "signed char", "unsigned char", "short", "unsigned short", "int", "unsigned", "long", "unsigned long", "long long",
         "unsigned long long", "__int128", "unsigned __int128", "_BitInt(5)", "unsigned _BitInt(9)", "_BitInt(40)", "unsigned _BitInt(64)", "float", "double", "long double"]
BOTH = ["+", "-", "*", "/", "<", ">", "<=", ">=", "==", "!=", "&&", "||", ","]
WHOLE = ["%", "&", "|", "^", "<<", ">>"]
CHANGES = ["=", "+=", "-=", "*=", "/="]
WHOLE_CHANGES = ["%=", "&=", "|=", "^=", "<<=", ">>="]

ROUNDS = "rounds" in sys.argv
if ROUNDS:
    INTS, FLOATS = [1, 3, 7, 10, 2**24 + 1, 2**24 + 3], [0.1, 1.0, 3.0, 0.7, 2.5, 123456.789, 1e-3, -0.3, -7.0]
    LONG = INTS + [2**53 + 1, 2**60 + 12345]
    TYPES = [("int", INTS + [-3, -2**24 - 1], True), ("unsigned", INTS + [0xffffffff], True), ("long", LONG + [-2**55 - 3], True), ("unsigned long", LONG + [2**64 - 1], True),
             ("__int128", LONG, True), ("float", FLOATS, False), ("double", FLOATS, False), ("long double", FLOATS, False)]

def text(v, ty):
    if isinstance(v, float): return f"({ty}){v}"
    if v >= 2**63: return f"({ty}){v}u"
    return f"({ty}){v}" if v >= 0 else f"({ty})({v})"

def bits(ty):
    if "BitInt" in ty: return int(ty.split("(")[1][:-1])
    return {"_Bool": 32, "char": 32, "signed char": 32, "unsigned char": 32, "short": 32, "unsigned short": 32, "int": 32, "unsigned": 32, "enum few": 32,
            "enum below": 32, "__int128": 128, "unsigned __int128": 128}.get(ty, 64)

def signed(ty): return not (ty.startswith("unsigned") or ty in ("_Bool", "enum few"))

def defined(op, a, b, x, y, whole):
    """Does C say what comes out? `x` and `y` are the types."""
    bare = op.rstrip("=") if op not in ("==", "<=", ">=", "!=") else op
    if bare in ("/", "%") and b == 0: return False
    if bare in ("<<", ">>"): return 0 <= b < min(bits(x), 32) and (bare == ">>" or 0 <= a and (a << b) < 2 ** (bits(x) - 2))
    if ROUNDS and whole: return False
    if not whole:
        # Into an integer goes only what fits there; a negative one has no place in an unsigned one.
        if op in CHANGES and x not in ("float", "double", "long double"):
            try: out = {"=": lambda: b, "+=": lambda: a + b, "-=": lambda: a - b, "*=": lambda: a * b, "/=": lambda: a / b}[op]()
            except ZeroDivisionError: return False
            return x == "_Bool" or (0 if not signed(x) else -8) <= out <= 7
        return True
    if op in BOTH + CHANGES and bare in ("+", "-", "*", "/"):
        # Signed _BitInts and ints can overflow.
        out = {"+": a + b, "-": a - b, "*": a * b, "/": abs(a) + 1}[bare]
        n = min(bits(x), bits(y)) if "BitInt" in x + y else 32
        return not (signed(x) or signed(y)) or -2 ** (n - 1) < out < 2 ** (n - 1) or max(bits(x), bits(y)) > n and abs(out) < 2 ** (max(bits(x), bits(y)) - 2)
    return True

def program(rng, x, howmany):
    lines, know = [], []
    xt, xv, xw = x
    for yt, yv, yw in TYPES:
        whole = xw and yw
        for op in BOTH + CHANGES + (WHOLE + WHOLE_CHANGES if whole else []) + ["?"]:
            for _ in range(howmany):
                a, b = rng.choice(xv), rng.choice(yv)
                if not defined(op, a, b, xt, yt, whole): continue
                A, B = text(a, xt), text(b, yt)
                if op == "?": e, k = "c ? a : b", f"1 ? {A} : {B}"
                else: e, k = f"a {op} b", None if op in CHANGES + WHOLE_CHANGES else f"({A}) {op} ({B})"
                lines.append(f"    {{ {xt} a = {A}; {yt} b = {B}; SHOW({e}); }}")
                if k: lines.append(f"    SHOW({k});")
        for op in ("-", "~", "!", "+", "++", "--") if yt == "int" else ():
            if op == "~" and not xw or op in ("++", "--") and xt.startswith(("enum", "_Bool")): continue
            for a in xv:
                if op in ("-", "++", "--") and signed(xt) and abs(a) >= 15: continue
                lines.append(f"    {{ {xt} a = {text(a, xt)}; SHOW({op}a); }}")
                if op in ("++", "--"): lines.append(f"    {{ {xt} a = {text(a, xt)}; SHOW(a{op}); SHOW(a); }}")
    head = ("#include <fenv.h>\n#pragma STDC FENV_ACCESS ON\n" if ROUNDS else "") + """#include <stdio.h>
enum few { ONE, TWO, MANY = 200 }; enum below { LESS = -200, MORE = 200 };
static volatile int c = 0;
static void show(int line, int kind, long double f, __int128 i) { printf("%d %d %La %llx%016llx\\n", line, kind, f, (unsigned long long)(i >> 64), (unsigned long long)i); }
#define KIND(e) _Generic((e), """ + ", ".join(f"{k}: {i}" for i, k in enumerate(KINDS)) + """)
#define WHOLE(e) (KIND(e) < 18)
#define SHOW(...) SHOWN((__VA_ARGS__))
#define SHOWN(e) do { __auto_type v = e; show(__LINE__, KIND(e), WHOLE(e) ? 0 : (long double)v, WHOLE(e) ? (__int128)v : 0); } while (0)
"""
    funcs, calls = [], []
    for i in range(0, len(lines), 400):
        funcs.append(f"static void part{i}(void) {{\n" + "\n".join(lines[i:i + 400]) + "\n}\n")
        calls.append(f"    part{i}();\n")
    if ROUNDS: calls = ["    static const int ways[] = { FE_TONEAREST, FE_UPWARD, FE_DOWNWARD, FE_TOWARDZERO };\n    for (int i = 0; i < 4; i++) {\n        fesetround(ways[i]);\n"] + calls + ["    }\n"]
    return head + "".join(funcs) + "int main(void) {\n" + "".join(calls) + "    return 0;\n}\n", len(lines)

def one(job):
    i, seed, howmany, tmp = job
    code, n = program(random.Random(seed * 100 + i), TYPES[i], howmany)
    path = f"{tmp}/{i}.c"
    open(path, "w").write(code)
    said = []
    for name, cmd in (("clang", ["clang-20", "-O0"]), ("npkcee", [f"{ROOT}/build/npkcee"]), ("npkcee-O2", [f"{ROOT}/build/npkcee", "-O2"])):
        p = subprocess.run(cmd + ["-std=gnu23", "-w", path, "-lm", "-o", f"{path}.{name}"], capture_output=True, text=True)
        if p.returncode: return n, [f"{name} doesn't take it: " + p.stderr[:1500]]
        said.append(subprocess.run([f"{path}.{name}"], capture_output=True, text=True, timeout=60).stdout.split("\n"))
    wrong, source = [], code.split("\n")
    for k in (1, 2):
        if len(said[k]) != len(said[0]): wrong.append(f"{len(said[k])} lines, and Clang's has {len(said[0])}")
        for a, b in zip(said[0], said[k]):
            if ROUNDS and k == 2 and a.replace(" -0x0p", " 0x0p") == b: continue     # LLVM's optimizer: findings/minus_itself.c
            if a != b: wrong.append(f"{source[int(a.split()[0]) - 1].strip()}\n      {b} and not {a}")
    return n, wrong

def main():
    howmany = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(os.cpu_count()) as pool:
        done = list(pool.map(one, [(i, seed, howmany, tmp) for i in range(len(TYPES))]))
    wrong = [w for _, ws in done for w in ws]
    for w in wrong[:25]: print("  ", w)
    print(f"{sum(n for n, _ in done)} uses of an operator, {len(wrong)} wrong")
    sys.exit(wrong != [])

main()
