#!/usr/bin/env python3
"""Random programs about structs, unions, arrays and pointers: does npkcee's do what GCC's and Clang's do?

    tests/shapes.py [COUNT] [SEED] [--keep DIR]

tests/random_c.py is mostly sums. These are about what values are made of: records inside
records with bit-fields, unions and arrays in them, initializers with designators in any
order, records that are given to functions, come back from them, stand in `? :`, commas,
compound literals and `({ })`, pointers that walk through arrays, arrays whose length is
known when the program runs, tables of functions and arguments after `...`.
All that's stored is printed at the end of each function, member by member. When GCC and
Clang disagree the program proves nothing, and that's said.
"""
import concurrent.futures, os, random, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPKCEE = os.path.join(ROOT, "build", "npkcee")
# name, bits, signed
NUMBERS = [("char", 8, 1), ("signed char", 8, 1), ("unsigned char", 8, 0), ("short", 16, 1), ("unsigned short", 16, 0), ("int", 32, 1), ("unsigned", 32, 0),
           ("long", 64, 1), ("unsigned long", 64, 0), ("long long", 64, 1), ("_Bool", 1, 0), ("float", 0, 1), ("double", 0, 1), ("long double", 0, 1), ("enum e", 32, 0), ("__int128", 128, 1)]
HEAD = """#include <stdio.h>
#include <string.h>
#include <stdarg.h>
#include <stddef.h>
typedef unsigned long long U;
enum e { e0, e1, e5 = 5, e9 = 9 };
static int turn;
static void n(const char *what, long long v) { printf("%s %lld\\n", what, v); }
static void d(const char *what, double v) { printf("%s %g\\n", what, v); }
"""


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.records = {}      # tag: (is union, [(name, type, bits, is unnamed record)])
        self.out = []
        self.k = 0

    # A type is ("n", number), ("r", tag) or ("a", type, length).
    def new(self, p):
        self.k += 1
        return f"{p}{self.k}"

    def number(self):
        return ("n", self.r.choice(NUMBERS))

    def type(self, depth=0):
        x = self.r.random()
        if x < 0.45 or depth > 2:
            return self.number()
        if x < 0.75 and self.records:
            return ("r", self.r.choice(list(self.records)))
        return ("a", self.type(depth + 1), self.r.randint(1, 4))

    def declare(self, t, name):
        if t[0] == "n":
            return f"{t[1][0]} {name}"
        if t[0] == "r":
            return f"{'union' if self.records[t[1]][0] else 'struct'} {t[1]} {name}"
        return self.declare(t[1], f"{name}[{t[2]}]")

    def spell(self, t):
        return self.declare(t, "").strip()

    def record(self):
        tag, union = self.new("R"), self.r.random() < 0.2
        members = []
        for _ in range(self.r.randint(1, 6)):
            x = self.r.random()
            if x < 0.25:
                t = ("n", self.r.choice([k for k in NUMBERS if 0 < k[1] <= 64 and k[0] not in ("char", "enum e")]))
                members.append((self.new("b"), t, self.r.randint(1, t[1][1]), False))
                if self.r.random() < 0.15:
                    members.append(("", ("n", NUMBERS[5]), self.r.choice([0, 3]), False))
            elif x < 0.35 and self.records:
                old = self.r.choice(list(self.records))
                if not any(m[3] for m in members) and not any(m[3] for m in self.records[old][1]):
                    # Another record's members, without a name for the whole.
                    copy = (self.records[old][0], [(self.new("u") if m[0] else "", *m[1:]) for m in self.records[old][1]])
                    members.append((copy, None, 0, True))
            else:
                members.append((self.new("m"), self.type(1), 0, False))
        if not any(m[0] and not m[3] for m in members):
            members.append((self.new("m"), self.number(), 0, False))
        body = "".join(" " + self.member(m) + ";" for m in members)
        packed = " __attribute__((packed))" if self.r.random() < 0.1 else ""
        self.records[tag] = (union, members)
        self.out.append(f"{'union' if union else 'struct'}{packed} {tag} {{{body} }};")

    def member(self, m):
        if m[3]:
            return ("union" if m[0][0] else "struct") + " {" + "".join(" " + self.member(x) + ";" for x in m[0][1]) + " }"
        return self.declare(m[1], m[0]) + (f" : {m[2]}" if m[2] or not m[0] else "")

    def members(self, tag_or_copy):
        """Those with names, of a union the first only: that's the one that's written and read."""
        union, ms = self.records[tag_or_copy] if isinstance(tag_or_copy, str) else tag_or_copy
        found = []
        for m in ms:
            if m[3]:
                found += self.members(m[0])
            elif m[0]:
                found.append(m)
            if union and found:
                return found[:1] if not m[3] else found
        return found

    def constant(self, t, bits=0):
        name, wide, signed = t
        if not wide:
            return self.r.choice(["0", "1.5", "-2.25", "3e2", "7", "-0.5f"])
        if name == "enum e":
            return self.r.choice(["e0", "e1", "e5", "e9"])
        wide = min(bits or wide, 40)
        top = (1 << (wide - 1 if signed else wide)) - 1
        v = self.r.choice([0, 1, top, self.r.randint(0, top)])
        return (f"-{v}" if signed and v and self.r.random() < 0.4 else str(v)) + ("L" if v > 2**31 - 1 else "")

    # An initializer in braces, with some of it left out and some of it said out of order.
    def initial(self, t, bits=0):
        if t[0] == "n":
            return self.constant(t[1], bits)
        parts = []
        if t[0] == "a":
            if t[1][0] == "n" and t[1][1][0] in ("char", "unsigned char", "signed char") and self.r.random() < 0.5:
                return '"' + "abcdefg"[:self.r.randint(0, t[2])] + '"'
            if self.r.random() < 0.3:
                for _ in range(self.r.randint(1, 4)):
                    i = self.r.randrange(t[2])
                    parts.append(f"[{i}] = " + self.initial(t[1]))
            elif self.r.random() < 0.2:
                parts = [f"[0 ... {t[2] - 1}] = " + self.initial(t[1])]
            else:
                parts = [self.initial(t[1]) for _ in range(self.r.randint(1, t[2]))]
        else:
            union = self.records[t[1]][0]
            ms = self.members(t[1])
            if union or self.r.random() < 0.6:
                chosen = ms[:1] if union else self.r.sample(ms, self.r.randint(1, len(ms)))
                parts = [f".{m[0]} = " + self.initial(m[1], m[2]) for m in chosen]
            elif any(m[3] for m in self.records[t[1]][1]):
                parts = [f".{m[0]} = " + self.initial(m[1], m[2]) for m in ms]
            else:
                parts = [self.initial(m[1], m[2]) for m in ms[:self.r.randint(1, len(ms))]]
        return "{ " + ", ".join(parts) + (", " if self.r.random() < 0.1 else "") + " }"

    # Every number in it: (text, number, bits).
    def leaves(self, text, t, bits=0):
        if t[0] == "n":
            return [(text, t[1], bits)]
        if t[0] == "a":
            return [x for i in range(t[2]) for x in self.leaves(f"{text}[{i}]", t[1])]
        return [x for m in self.members(t[1]) for x in self.leaves(f"{text}.{m[0]}", m[1], m[2])]

    def show(self, text, t, ind="    "):
        for leaf, k, _ in self.leaves(text, t):
            self.out.append(f'{ind}{"n" if k[1] else "d"}("{leaf}", {leaf});')

    def value(self, k, places, bits=0):
        """A number for a place of type k, which fits when it has to."""
        ints = [p for p in places if p[1][1]]
        floats = [p for p in places if not p[1][1]]
        r = self.r
        if not k[1]:
            if floats and r.random() < 0.6:
                a = r.choice(floats)[0]
                return r.choice([f"{a} / 2", f"{a} + 1", f"-{a}", a, f"({a} > 1 ? {a} - 1 : 3.5)"])
            return self.constant(k)
        if not ints or r.random() < 0.3:
            return self.constant(k, bits)
        a, b = r.choice(ints)[0], r.choice(ints)[0]
        made = r.choice([f"(U){a} + {b}", f"(U){a} * 3 ^ {b}", f"{a} < {b}", f"({a} & 255) - ({b} & 15)", f"!{a}", f"(U){a} >> ({b} & 7)", f"({a} ? {b} : {a})", f"(U){a} % ({b} & 7 | 1)", f"~(U){a}"])
        # What doesn't fit goes round in GCC and Clang alike, but not in an enum.
        return f"({made}) & 1" if k[0] == "enum e" else made

    def pick_record(self):
        return ("r", self.r.choice(list(self.records)))

    def function(self, others):
        r, out = self.r, self.out
        t, back, name = self.pick_record(), self.pick_record(), self.new("f")
        k = r.choice(NUMBERS[:9])
        out.append(f"static {self.declare(back, name)}({self.declare(t, 'p')}, {self.declare(back, '*q')}, {k[0]} s)\n{{")
        things = [("p", t), ("(*q)", back)]
        for _ in range(r.randint(1, 4)):
            u = self.type() if r.random() < 0.5 else self.pick_record()
            v = self.new("v")
            how = r.choice(["", "", "static ", "const " if False else ""])
            out.append(f"    {how}{self.declare(u, v)} = {self.initial(u)};")
            things.append((v, u))
        same = lambda u: [x[0] for x in things if x[1] == u]
        for _ in range(r.randint(4, 10)):
            places = [x for text, u in things for x in self.leaves(text, u)] + [("s", k, 0)]
            x = r.random()
            text, u = r.choice(things)
            if x < 0.30:
                place, n, bits = r.choice(places)
                out.append(f"    {place} = {self.value(n, places, bits)};")
            elif x < 0.42:
                place, n, bits = r.choice([q for q in places if q[1][1] and q[1][0] not in ("_Bool", "enum e", "__int128")])
                wide = "U" if n[1] == 64 or n[1] == 32 else "int"
                out.append(r.choice([f"    n(\"was\", {place}{'++' if not n[2] or n[1] < 32 else ''});", f"    {place} = ({wide}){place} * 5 + 1;", f"    {place} ^= {r.randint(0, 99)};", f"    {place} |= {self.value(n, places, bits)};",
                                     f"    {place} &= {self.value(n, places, bits)};", f"    n(\"then\", {place} >>= 1);"]) if n[1] < 32 or not n[2] else f"    {place} ^= {r.randint(0, 99)};")
            elif x < 0.72 and u[0] == "r":
                made = [f"({self.spell(u)}){self.initial(u)}", f"({{ {self.declare(u, 'z')} = {text}; z; }})"] + same(u)
                if self.records[u[1]][0] is False:
                    made.append(f"(turn++, {r.choice(same(u))})")
                for f, a, b, n in others:
                    if b == u and same(a):
                        made += [f"{f}({r.choice(same(a))}, &{text}, {self.value(n, places)})"] * 4
                one, two = r.choice(made), r.choice(made)
                call = one if r.random() < 0.6 else f"({self.value(NUMBERS[5], places)} ? {one} : {two})"
                if r.random() < 0.3:
                    leaf, n, _ = r.choice(self.leaves("", u))
                    out.append(f'    {"n" if n[1] else "d"}("of it", ({call}){leaf});')
                else:
                    to = r.choice(same(u))
                    out.append(f"    {to} = {call};" if to != one or r.random() < 0.5 else f"    ({to} = {call});")
            elif x < 0.86 and u[0] == "a":
                e, at = self.spell(u[1]), self.new("w")
                star = self.declare(u[1], f"(*{at})") if u[1][0] == "a" else self.declare(u[1], f"*{at}")
                leaf = r.choice(self.leaves("", u[1]))
                p = "n" if leaf[1][1] else "d"
                out.append(r.choice([
                    f'    for ({star} = {text}; {at} < {text} + {u[2]}; {at}++) {p}("walk", (*{at}){leaf[0]});',
                    f'    {{ {star} = {text} + {u[2]}; while ({at}-- > {text}) {p}("back", {at}[0]{leaf[0]}); }}',
                    f'    {{ {star} = &{text}[{r.randrange(u[2])}]; n("apart", {at} - {text}); n("bytes", (char *)(&{text})[1] - (char *){at}); {p}("there", ({at} - ({at} - {text}))[{r.randrange(u[2])}]{leaf[0]}); }}']))
            elif x < 0.93:
                a, b = r.randint(1, 4), r.randint(1, 5)
                v = self.new("l")
                n = r.choice(NUMBERS[:9])
                out.append(f"    {{ int a = {a} + (turn & 1), b = {b}; {n[0]} {v}[a][b]; for (int i = 0; i < a; i++) for (int j = 0; j < b; j++) {v}[i][j] = i * 7 + j;"
                           f" {n[0]} (*row)[b] = {v} + a - 1; n(\"rows\", (*row)[b - 1] + sizeof *row + ({v}[a] - {v}[0]) + sum(a, b, {v}[0][b - 1] + 0, (long)sizeof {v})); }}")
            elif u[0] == "r":
                out.append(r.choice([f"    memcpy(&{r.choice(same(u))}, &{text}, sizeof {text});", f"    {{ {self.declare(u, '*a')} = &{text}, *b = &{r.choice(same(u))}, c = *a; *a = *b; *b = c; }}",
                                     f"    n(\"where\", offsetof({self.spell(u)}, {next((m[0] for m in self.members(u[1]) if not m[2]), None) or 0}));" if any(not m[2] for m in self.members(u[1])) else "    ;"]))
        for text, u in things:
            self.show(text, u)
        found = [x[0] for x in things if x[1] == back]
        out.append(f"    return {r.choice(found)};\n}}")
        others.append((name, t, back, k))

    def program(self):
        for _ in range(self.r.randint(2, 6)):
            self.record()
        self.out.append("static long sum(int count, ...) { va_list l; va_start(l, count); long t = va_arg(l, int); t += va_arg(l, int); t += va_arg(l, long); va_end(l); return t + count; }")
        fs = []
        for _ in range(self.r.randint(2, 5)):
            self.function(fs)
        self.out.append("int main(void)\n{")
        for f, t, back, k in fs:
            a, b = self.new("g"), self.new("g")
            self.out.append(f"    static {self.declare(t, a)} = {self.initial(t)}; {self.declare(back, b)} = {self.initial(back)};")
            self.out.append(f"    {self.declare(back, '(*volatile ' + a + 'f)')}({self.spell(t)}, {self.declare(back, '*')}, {k[0]}) = {f};")
            self.out.append(f"    for (int i = 0; i < 2; i++) {b} = {a}f({a}, &{b}, i + 40); printf(\"%zu %zu\\n\", sizeof {a}, _Alignof({self.spell(back)}));")
            self.show(b, back)
        self.out.append("    return 0;\n}")
        return HEAD + "\n".join(self.out) + "\n"


def built(words, path, exe):
    r = subprocess.run([*words, "-w", path, "-o", exe], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return "doesn't build: " + r.stderr[:600]
    try:
        r = subprocess.run([exe], capture_output=True, timeout=20)
    except subprocess.TimeoutExpired:
        return "never ends"
    return f"{r.returncode}\n" + r.stdout.decode("latin1")


def one(job):
    seed, folder, keep = job
    path = f"{folder}/{seed}.c"
    with open(path, "w") as f:
        f.write(Gen(seed).program())
    said = {name: built(words, path, f"{folder}/{seed}.{i}") for i, (name, words) in enumerate((("GCC", ["gcc", "-O0"]), ("Clang", ["clang-20", "-O1"]), ("-O0", [NPKCEE, "-O0"]), ("-O2", [NPKCEE, "-O2"])))}
    if said["GCC"] != said["Clang"]:
        kind = "GCC and Clang disagree"
    elif said["-O0"] != said["GCC"] or said["-O2"] != said["GCC"]:
        kind = "WRONG"
    else:
        kind = ""
    if kind and keep:
        shutil.copy(path, keep)
    first = ""
    if kind:
        a, b = said["GCC"].split("\n"), said["Clang" if kind != "WRONG" else "-O0" if said["-O0"] != said["GCC"] else "-O2"].split("\n")
        first = next((f"line {i}: {y!r} for {x!r}" for i, (x, y) in enumerate(zip(a, b)) if x != y), "one says more") if len(b) > 1 else b[0]
    for i in range(4):
        if os.path.exists(f"{folder}/{seed}.{i}"):
            os.remove(f"{folder}/{seed}.{i}")
    return seed, kind, first


def main():
    words = sys.argv[1:]
    keep = words[words.index("--keep") + 1] if "--keep" in words else None
    if keep:
        os.makedirs(keep, exist_ok=True)
        del words[words.index("--keep"):words.index("--keep") + 2]
    count, seed = int(words[0]) if words else 100, int(words[1]) if len(words) > 1 else 1
    folder = tempfile.mkdtemp(prefix="npkcee-shapes-")
    wrong = apart = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for s, kind, first in pool.map(one, [(k, folder, keep) for k in range(seed, seed + count)]):
            if kind == "WRONG":
                wrong += 1
                print(f"{s}: {first}"[:700])
            elif kind:
                apart += 1
                if "-v" in words or apart <= 3:
                    print(f"{s}: GCC and Clang disagree: {first}"[:300])
    shutil.rmtree(folder)
    print(f"{count} programs about structs, unions, arrays and pointers: {wrong} wrong, {apart} that GCC and Clang see differently")
    return wrong > 0


sys.exit(main())
