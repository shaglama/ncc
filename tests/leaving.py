#!/usr/bin/env python3
"""Every way out of a block, with something to be done on the way: the same as Clang's and GCC's?

    tests/leaving.py [FUNCTIONS] [SEED]

Random functions of blocks inside loops, switches and ({ }), left with break, continue, goto,
return, and by their end. Variables with a cleanup function, arrays whose length isn't a
constant and alloca's memory are on the way, and what the program prints is the order it all
happens in.
"""
import os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START = """#include <stdio.h>
#include <string.h>
static int fuel;
static unsigned long all = 5381;
static void did(char c, long n) { all = all * 33 + c; all = all * 33 + (unsigned long)n; if (fuel > 0) printf("%c%ld ", c, n); }
static void undo(int *p) { did('u', *p); }
static void undo_other(long (*p)[2]) { did('w', (*p)[1]); }
static int ask(int n) { return --fuel > 0 ? (fuel * 7 + n) % 3 : -1; }
"""


class Function:
    def __init__(self, r, k):
        self.r, self.k, self.n, self.labels, self.out = r, k, 0, [], []

    def number(self):
        self.n += 1
        return self.n

    def way_out(self, loops, breaks, inside):
        """A statement that leaves, now and then."""
        ways = ["return"] * (0 if inside else 1) + ["break"] * (3 if breaks else 0) + ["continue"] * (3 if loops else 0) + ["goto"] * (4 if self.labels else 0)
        if not ways:
            return "did('s', 0);"
        w = self.r.choice(ways)
        if w == "return":
            return f"return {self.value()};"
        return f"goto {self.r.choice(self.labels)};" if w == "goto" else w + ";"

    def value(self):
        return self.r.choice([str(self.number()), f"(did('v', {self.number()}), {self.number()})"])

    def block(self, deep, loops, breaks, inside, ind):
        """What's between braces: what's declared, and then what's done."""
        r, pad = self.r, "    " * ind
        out = []
        for _ in range(r.choice([0, 0, 1, 1, 2])):
            n = self.number()
            out.append(pad + r.choice([f"__attribute__((cleanup(undo))) int c{n} = {n};", f"__attribute__((cleanup(undo))) int c{n} = {n};",
                                       f"__attribute__((cleanup(undo_other))) long c{n}[2] = {{ 0, {n} }};",
                                       f"int v{n}[ask({n}) + 3]; memset(v{n}, 1, sizeof v{n}); did('v', v{n}[1]);", f"int p{n} = {n}; did('p', p{n});"]))
        mine = []
        if True:
            first, last = f"a{self.number()}", f"z{self.number()}"
            mine = [last] + ([first] if r.random() < 0.3 else [])
            if first in mine:
                out.append(f"{pad}{first}: did('l', 0);")
            self.labels += mine
        for _ in range(r.randint(1, 3)):
            out += self.statement(deep, loops, breaks, inside, ind)
        for m in mine:
            self.labels.remove(m)
        out.append(f"{pad}{last}: did('e', {self.number()});")
        return out

    def statement(self, deep, loops, breaks, inside, ind):
        r, pad = self.r, "    " * ind
        k = r.random()
        q = f"ask({self.number()})"
        if deep == 0 or k < 0.35:
            return [f"{pad}if ({q} == {r.randrange(3)}) {self.way_out(loops, breaks, inside)}"]
        n = self.number()
        if k < 0.45:
            return [pad + "{"] + self.block(deep - 1, loops, breaks, inside, ind + 1) + [pad + "}"]
        if k < 0.60:
            head, tail = r.choice([(f"for (int i{n} = 0; i{n} < 3; i{n}++, did('i', {n})) {{", "}"), (f"while ({q} > 0) {{", "}"), ("do {", f"}} while ({q} > 0);"),
                                   (f"for (__attribute__((cleanup(undo))) int i{n} = {n}; i{n} < {n + 2}; i{n}++) {{", "}")])
            return [pad + head] + self.block(deep - 1, True, True, inside, ind + 1) + [pad + tail]
        if k < 0.80:
            out = [f"{pad}switch ({q}) {{"]
            for case in ("case 0:", "case 1:", "default:"):
                if r.random() < 0.8:
                    out += [f"{pad}{case} {{"] + self.block(deep - 1, loops, True, inside, ind + 1) + [pad + "}" + r.choice(["", " break;"])]
            return out + [pad + "}"]
        if k < 0.90:
            return [f"{pad}if ({q}) {{"] + self.block(deep - 1, loops, breaks, inside, ind + 1) + [pad + "} else {"] + self.block(deep - 1, loops, breaks, inside, ind + 1) + [pad + "}"]
        # Nothing leaves one of these but by its end: GCC and Clang differ there.
        kept, self.labels = self.labels, []
        body = self.block(deep - 1, False, False, True, ind + 1)
        self.labels = kept
        return [f"{pad}int x{n} = ({{"] + body + [f"{pad}    {self.number()}; }}); did('x', x{n} + {q});"]

    def text(self):
        return f"static int f{self.k}(void) {{\n" + "\n".join(self.block(3, False, False, False, 1)) + f"\n    return {self.value()};\n}}\n"


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    r = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    text = START + "".join(Function(r, k).text() for k in range(count)) + "int main(void) {\n"
    text += "".join(f'    for (int k = 2; k < 40; k += 7) {{ fuel = k; all = 1; int x = f{k}(); printf("\\n{k} %d %lx\\n", x, all); }}\n' for k in range(count)) + "    return 0;\n}\n"
    with tempfile.TemporaryDirectory() as tmp:
        open(tmp + "/a.c", "w").write(text)
        ways = ((ROOT + "/build/npkcee", "-O0"), (ROOT + "/build/npkcee", "-O2"), ("clang-20", "-O0"), ("gcc", "-O0"))
        started = [subprocess.Popen([*cc, "-w", "a.c", "-o", f"a{i}"], cwd=tmp, stderr=subprocess.PIPE, text=True) for i, cc in enumerate(ways)]
        said = []
        for i, p in enumerate(started):
            err = p.communicate()[1]
            if p.returncode:
                print(f"{ways[i]} refuses it:\n" + err[:1500])
                return 1
            p = subprocess.run([f"{tmp}/a{i}"], capture_output=True, text=True, timeout=50)
            said.append(p.stdout.split("\n") + [f"the end: {p.returncode}"])
    wrong = differ = 0
    for i, clang in enumerate(said[2]):
        mine = [s[i] if i < len(s) else "nothing" for s in said]
        if mine[2] != mine[3]:
            differ += 1
        elif mine[0] != clang or mine[1] != clang:
            wrong += 1
            if wrong < 4:
                print(f"line {i}:\n  npkcee     {mine[0][-300:]}\n  npkcee -O2 {mine[1][-300:]}\n  Clang   {clang[-300:]}")
    print(f"{count} functions, {len(said[2])} lines of what they do, {wrong} wrong" + (f", and {differ} where Clang and GCC differ" if differ else ""))
    return wrong > 0


if __name__ == "__main__":
    sys.exit(main())
