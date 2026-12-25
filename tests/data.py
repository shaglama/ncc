#!/usr/bin/env python3
"""What variables hold before the program starts: the bytes in npkcee's object file, against Clang's.

    tests/data.py [COUNT [SEED]] [-j N] [--keep DIR]

Each program has 12 variables of random types (structs in unions in arrays, bit-fields,
packed ones, flexible members, pointers) with random values, some of them by name or by
index and out of order. Every variable has to have the same size, the same bytes and the
same addresses in it.
"""
import argparse, concurrent.futures, os, random, shutil, struct, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPKCEE = ROOT + "/build/npkcee"
WHOLE = ["char", "signed char", "unsigned char", "short", "unsigned short", "int", "unsigned", "long", "unsigned long", "long long", "_Bool", "enum Colour"]
BITS = {"char": 8, "signed char": 8, "unsigned char": 8, "short": 16, "unsigned short": 16, "int": 32, "unsigned": 32, "long": 64, "unsigned long": 64, "long long": 64, "_Bool": 1, "enum Colour": 31}


class Maker:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.out = ["enum Colour { RED, GREEN, BLUE };", *(f"typedef {t} v_{t.replace(chr(32), chr(95))}{n} __attribute__((vector_size({n})));" for t, n in (("int", 16), ("signed char", 8), ("float", 16), ("double", 32), ("short", 2), ("unsigned long", 16))), "extern int other; extern char bytes[64]; int call(int); int other = 3;"]
        self.records = []

    def scalar(self):
        k = self.r.random()
        if k < .6:
            return ("int", self.r.choice(WHOLE))
        if k < .78:
            return ("real", self.r.choice(["float", "double", "long double"]))
        if k < .82:
            return ("complex", self.r.choice(["_Complex float", "_Complex double", "_Complex long double", "_Complex int"]))
        if k < .87:
            return ("vector", *self.r.choice([("int", 16), ("signed char", 8), ("float", 16), ("double", 32), ("short", 2), ("unsigned long", 16)]))
        return ("pointer", self.r.choice(["char *", "int *", "const void *", "FN"]))

    def type(self, depth):
        k = self.r.random()
        if depth <= 0 or k < .5:
            return self.scalar()
        if k < .72:
            return ("array", self.type(depth - 1), self.r.randint(1, 5))
        if self.records and k < .8:
            return self.r.choice(self.records)
        return self.record(depth - 1)

    def record(self, depth, flexible=False):
        union = not flexible and self.r.random() < .25
        members = []
        for i in range(self.r.randint(1, 6)):
            if self.r.random() < .25:
                t = self.r.choice(WHOLE)
                members.append((f"m{i}", ("int", t), self.r.randint(1, BITS[t])))
                if self.r.random() < .2:
                    members.append((None, ("int", "int"), self.r.choice([0, 3, 9])))
            else:
                members.append((f"m{i}", self.type(depth), 0))
        if flexible:
            members.append(("rest", ("array", self.type(depth), -1), 0))
        name = f"R{len(self.records)}_{self.r.randrange(10**6)}"
        words = " __attribute__((packed))" if self.r.random() < .15 else ""
        body = " ".join((self.declare(t, n or "") + (f" : {w}" if w else " : 0" if n is None else "")) + ";" for n, t, w in members)
        kind = "union" if union else "struct"
        self.out.append(f"{kind}{words} {name} {{ {body} }};")
        made = ("record", f"{kind} {name}", members, union)
        if not flexible:
            self.records.append(made)
        return made

    def declare(self, t, name):
        if t[0] == "array":
            return self.declare(t[1], f"{name}[{t[2] if t[2] >= 0 else ''}]")
        if t[0] == "pointer":
            return f"int (*{name})(int)" if t[1] == "FN" else f"{t[1]}{name}" if "[" not in name else f"{t[1]}{name}"
        if t[0] == "vector":
            return f"v_{t[1].replace(' ', '_')}{t[2]} {name}"
        return f"{t[1]} {name}"

    def value(self, t, bits=0):
        r = self.r
        if t[0] == "vector":
            real = t[1] in ("float", "double")
            n = t[2] // (8 if t[1] == "double" else 4 if real else BITS[t[1]] // 8)
            listed = "{ " + ", ".join(self.value(("real" if real else "int", t[1])) if t[1] != "unsigned long" else str(r.getrandbits(63)) + "ul" for _ in range(r.randint(1, n))) + " }"
            return listed if r.random() < .7 else f"(v_{t[1].replace(' ', '_')}{t[2]}){listed}"
        if t[0] == "int":
            n = bits or BITS[t[1]]
            if t[1] == "_Bool":
                return r.choice(["0", "1"])
            if t[1] == "enum Colour":
                return r.choice(["RED", "GREEN", "BLUE"]) if n > 1 else "RED"
            if r.random() < .2:
                return "0"
            if t[1] == "unsigned long" and not bits and r.random() < .3:
                return f"(unsigned long)&bytes[{r.randrange(64)}]"
            high = (1 << (n - 1)) - 1
            return str(r.randint(-high, high)) + ("ll" if n > 32 else "") if "unsigned" not in t[1] else str(r.randint(0, high)) + ("ull" if n > 32 else "u")
        if t[0] == "complex":
            return r.choice(["0", "1.5", "-2.5 + 3.25i", "4i", "3 - 7i", "(1 + 2i) * (3 - 4i)", "~(5 + 6i) / 2", "-(1.0f - 2i)", "__imag__ (3 + 4i)", "(10 + 20i) / (1 + 3i)"])
        if t[0] == "real":
            return r.choice(["0", "1.5", "-0.0", "3.25e10", "-1e-3", "0x1.8p-3", "1e300 * 1e10", "7"]) + ""
        if t[0] == "pointer":
            if t[1] == "FN":
                return r.choice(["0", "call", "&call"])
            if t[1] == "int *":
                return r.choice(["0", "&other", "(int *)(bytes + 8)", "(int *)16", "&other + 1"])
            return r.choice(["0", f"bytes + {r.randrange(60)}", f"&bytes[{r.randrange(60)}]", "(char *)&other + 2", "(void *)-1"])
        if t[0] == "array":
            n = t[2] if t[2] >= 0 else r.randint(0, 5)
            if t[1][0] == "int" and t[1][1] in WHOLE[:3] and r.random() < .5 and n:
                return '"' + "".join(r.choice("ab\0z").replace("\0", "\\0") for _ in range(r.randint(0, n - 1))) + '"'
            if r.random() < .3 and n:
                picks = [r.randrange(n) for _ in range(r.randint(1, n))]
                return "{ " + ", ".join(f"[{i}] = {self.value(t[1])}" for i in picks) + " }"
            some = r.randint(0, n)
            return "{ " + ", ".join(self.value(t[1]) for _ in range(some)) + " }"
        named = [m for m in t[2] if m[0]]
        if t[3]:
            m = r.choice(named)
            return f"{{ .{m[0]} = {self.value(m[1], m[2])} }}"
        if r.random() < .35:
            picks = r.sample(named, r.randint(1, len(named)))
            return "{ " + ", ".join(f".{n} = {self.value(k, w)}" for n, k, w in picks) + " }"
        some = named[:r.randint(0, len(named))]
        return "{ " + ", ".join(self.value(k, w) for n, k, w in some) + " }"

    def program(self):
        for i in range(12):
            t = self.record(2, True) if self.r.random() < .2 else self.type(3)
            v = self.value(t)
            self.out.append(f"{'' if "'FN'" in str(t)[:60] and t[0] != 'record' else self.r.choice(['', '', 'const ', 'static '])}{self.declare(t, f'v{i}')} = {v};")
        self.out.append("const void *volatile all[] = { " + ", ".join(f"&v{i}" for i in range(12)) + " };")
        return "\n".join(self.out) + "\n"


def objects(path):
    """name -> (size, bytes, addresses in it) from an ELF object."""
    with open(path, "rb") as f:
        b = f.read()
    at = struct.unpack_from("<Q", b, 40)[0]
    count, names = struct.unpack_from("<HH", b, 60)
    sections = [struct.unpack_from("<IIQQQQIIQQ", b, at + 64 * i) for i in range(count)]

    def word(table, offset):
        start = sections[table][4] + offset
        return b[start:b.index(b"\0", start)].decode()
    symbols = []
    relocs = {}
    for x in sections:
        if x[1] == 2:
            for i in range(x[5] // 24):
                n, info, other, where, value, size = struct.unpack_from("<IBBHQQ", b, x[4] + 24 * i)
                symbols.append((word(x[6], n), info & 15, where, value, size))
    for x in sections:
        if x[1] == 4:
            for i in range(x[5] // 24):
                offset, info, add = struct.unpack_from("<QQq", b, x[4] + 24 * i)
                relocs.setdefault(x[7], []).append((offset, info >> 32, info & 0xffffffff, add))

    def target(n, add):
        name, kind, where, value, size = symbols[n]
        if kind == 3:           # a section: which variable is there?
            for m, k, w, v, z in symbols:
                if k == 1 and w == where and v <= add < v + max(z, 1):
                    return m, add - v
        return name, add
    found = {}
    for name, kind, where, value, size in symbols:
        if kind != 1 or name[:1] != "v":
            continue
        x = sections[where]
        data = bytes(size) if x[1] == 8 else b[x[4] + value:x[4] + value + size]
        inside = sorted((o - value, target(n, add), k) for o, n, k, add in relocs.get(where, []) if value <= o < value + size)
        found[name] = (size, data.hex(), inside)
    return found


def one(seed, keep):
    text = Maker(seed).program()
    with tempfile.TemporaryDirectory() as tmp:
        path = tmp + "/p.c"
        with open(path, "w") as f:
            f.write(text)
        r = subprocess.run(["clang-20", "-w", "-c", path, "-o", tmp + "/c.o"], capture_output=True, text=True)
        if r.returncode:
            return f"seed {seed}: Clang refuses it: {r.stderr[:300]}", False
        r = subprocess.run([NPKCEE, "-w", "-c", path, "-o", tmp + "/n.o"], capture_output=True, text=True)
        why = ""
        if r.returncode:
            why = "npkcee refuses it: " + (r.stderr + r.stdout)[:300]
        else:
            mine, theirs = objects(tmp + "/n.o"), objects(tmp + "/c.o")
            for name in sorted(theirs):
                if mine.get(name) != theirs[name]:
                    why = f"{name}:\n  npkcee   {str(mine.get(name))[:400]}\n  Clang {str(theirs[name])[:400]}"
                    break
        if why and keep:
            os.makedirs(keep, exist_ok=True)
            shutil.copy(path, f"{keep}/data{seed}.c")
        return (f"seed {seed}: {why}" if why else ""), True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", type=int, nargs="?", default=200)
    p.add_argument("seed", type=int, nargs="?", default=1)
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--keep")
    a = p.parse_args()
    bad = refused = 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for why, fine in pool.map(lambda n: one(n, a.keep), range(a.seed, a.seed + a.count)):
            if why:
                print(why)
                bad += fine
                refused += not fine
    print(f"{a.count} programs, {12 * a.count} variables: {bad} programs wrong" + (f", {refused} that Clang refuses" if refused else ""))
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
