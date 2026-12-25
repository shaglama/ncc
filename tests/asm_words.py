#!/usr/bin/env python3
"""What npkcee makes of an asm statement: the same words for LLVM as Clang's.

    tests/asm_words.py [COUNT] [FIRST_SEED] [-j N]

Which register an operand gets is LLVM's choice, so a program that runs seldom shows that npkcee asked for the wrong
kind, or left out that memory changes. COUNT random statements are compiled by both, and what they ask for has to
agree: the text, each operand's kind of place, what's lost, and whether the statement may be left out. Where C gives
a choice ("rm"), npkcee takes one of them, and Clang may leave it to LLVM.
"""
import argparse, concurrent.futures, os, random, re, subprocess, sys

NPKCEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "npkcee")
START = "struct two { int a, b; };\n"
REGISTERS = ["r", "q", "a", "d", "c", "b", "S", "D", "R", "Q", "l"]
NUMBERS = {"I": 31, "J": 63, "K": -128, "L": 255, "M": 3, "N": 255, "O": 127, "e": -5, "Z": 1 << 31, "i": 1 << 40, "n": 9}


def statement(seed):
    r = random.Random(seed)
    types = ["int", "long", "short", "char", "unsigned", "float", "double", "int *", "struct two", "__int128"]
    t, u = r.choice(types), r.choice(types)
    kinds = lambda t: ["x", "x", "x"] if t in ("float", "double") else REGISTERS
    given, taken = [], []
    for k in range(r.randint(0, 2)):
        place = r.choice(kinds(t) + ["m", "rm", "g"])
        given.append(f'"{r.choice(["=", "=", "=&", "+", "+&"] if place != "m" else ["=", "+"])}{place}"(v{k})')
    for k in range(r.randint(0, 3)):
        same = ["0"] if given and given[0].startswith('"=') and t == u else []
        taken.append(f'"{r.choice(kinds(u) + ["m", "rm", "g", "%r" if k < 2 else "r"] + same)}"(w{k})'.replace('"%r"', '"r"'))
    if r.random() < .4:
        letter = r.choice(list(NUMBERS))
        taken.append(f'"{letter}{r.choice(["", "", "r"])}"({NUMBERS[letter]})')
    lost = r.sample(['"memory"', '"cc"', '"r8"', '"r9"', '"xmm7"', '"st"', '"r15"', '"rbx"' if not any('b"' in g for g in given + taken) else '"r10"'], r.choice([0, 0, 1, 2]))
    word = r.choice(["", "volatile ", "__volatile__ ", "inline ", "volatile inline "])
    text = r.choice(["nop"] * 5 + ["nop {a|b} %% %= $x", "nop %%rax, $5"] + ["nop %0", "nop %w0 %b0"] * bool(given or taken))
    said = f'"{text}" : {", ".join(given)} : {", ".join(taken)}' + (f' : {", ".join(lost)}' if lost else "")
    if not given and not taken and not lost and r.random() < .5:
        said = '"nop % $ {a|b}"'
    return START + f"void f({t} v0, {t} v1, {u} w0, {u} w1, {u} w2) {{ __asm__ {word}({said}); }}\n"


def words(compiler, text):
    r = subprocess.run([compiler, "-w", "-O0", "-S", "-emit-llvm", "-x", "c", "-", "-o", "-"], input=text, capture_output=True, text=True, timeout=60)
    if r.returncode:
        return None
    m = re.search(r'asm (sideeffect )?((?:\w+ )*)"([^"]*)", "([^"]*)"', r.stdout)
    wants = [x.replace("{cc}", "{flags}") for x in m[4].split(",") if x]
    return (m[1], m[2], m[3]), [x for x in wants if x[0] != "~"], {x for x in wants if x[0] == "~"}


def agree(a, b):
    if a is None or b is None:
        return a is b
    if a[0] != b[0] or a[2] != b[2] or len(a[1]) != len(b[1]):
        return False
    for mine, theirs in zip(a[1], b[1]):
        m, t = mine.strip("=&*"), theirs.strip("=&*")
        if ("&" in mine) != ("&" in theirs) or ("=" in mine) != ("=" in theirs):
            return False
        # "l" is another name for "r" here, and a constant that fits its letter is one like others.
        if m != t and m not in t and not (m == "r" and "l" in t) and not (m == "i" and re.search("[InJKLMNOeZ]", t)):
            return False
    return True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", nargs="?", type=int, default=1000)
    p.add_argument("first", nargs="?", type=int, default=1)
    p.add_argument("-j", type=int, default=os.cpu_count())
    a = p.parse_args()
    asked = [statement(s) for s in range(a.first, a.first + a.count)]
    bad = refused = 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for text, (mine, theirs) in zip(asked, pool.map(lambda q: [words(c, q) for c in (NPKCEE, "clang-20")], asked)):
            refused += theirs is None
            if not agree(mine, theirs):
                bad += 1
                print(f"{text}    npkcee: {mine}\n    Clang:  {theirs}")
    print(f"{a.count} asm statements, {refused} that both refuse, {bad} that ask for something else than Clang's")
    return bad > 0


sys.exit(main())
