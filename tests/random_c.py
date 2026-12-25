#!/usr/bin/env python3
"""Random C programs: does what npkcee makes of them do the same as Clang's and GCC's?

    tests/random_c.py [COUNT] [SEED] [-j N] [--keep DIR]

Each program works on globals, locals, arrays, records with bit-fields, pointers and
every kind of number, in loops, switches, gotos and calls, and prints a sum of it all
now and then. Nothing it does is undefined, or left to the compiler where Clang and GCC
choose otherwise: when those two disagree, that's a mistake in this file, and it's said.
A program is built by Clang at -O1, by GCC at -O0, and by npkcee at -O0 and -O2.
"""
import argparse, concurrent.futures, os, random, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPKCEE = os.path.join(ROOT, "build", "npkcee")

INTS = [("char", 8, True), ("signed char", 8, True), ("unsigned char", 8, False), ("short", 16, True), ("unsigned short", 16, False),
        ("int", 32, True), ("unsigned", 32, False), ("long", 64, True), ("unsigned long", 64, False), ("long long", 64, True),
        ("unsigned long long", 64, False), ("_Bool", 1, False), ("__int128", 128, True), ("unsigned __int128", 128, False)]
INT_WEIGHTS = [3, 1, 3, 3, 3, 9, 6, 5, 5, 1, 2, 2, 1, 1]
FLOATS = [("float", 24, None), ("double", 53, None), ("long double", 64, None)]
INT = INTS[5]

HEAD = r"""#include <stdio.h>
#include <string.h>
typedef unsigned long long U;
static U sum = 1469598103934665603ULL;
static void mix(U v) { sum = (sum ^ v) * 1099511628211ULL; sum ^= sum >> 29; }
static void mix_f(float v) { unsigned b = 0; if (v == v) memcpy(&b, &v, sizeof b); mix(b); }
static void mix_d(double v) { U b = 0; if (v == v) memcpy(&b, &v, sizeof b); mix(b); }
static void mix_l(long double v) { U b[2] = { 0, 0 }; if (v == v) memcpy(b, &v, 10); mix(b[0]); mix(b[1]); }
#define TO_INT(t, x) ((x) > -1e6 && (x) < 1e6 ? (t)(x) : (t)7)
#define TO_BIG(t, x) ((x) >= 0 && (x) < 1e18 ? (t)(x) : (t)9)
"""


class Gen:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.out = []
        self.globals = []       # (text of the lvalue, type)
        self.arrays = []        # (name, type, length)
        self.records = []       # (tag, members: (name, type, bits or 0, length or 0))
        self.record_vars = []   # (name, record)
        self.functions = []     # (name, return type, parameter types)
        self.locals = []
        self.pointers = []      # (name, type)
        self.fixed = set()      # loop counters: nothing assigns to them
        self.n = 0
        self.loops = 0
        self.labels = []

    def name(self, p):
        self.n += 1
        return "%s%d" % (p, self.n)

    def int_type(self):
        return self.r.choices(INTS, INT_WEIGHTS)[0]

    def type(self):
        return self.r.choice(FLOATS) if self.r.random() < 0.15 else self.int_type()

    # --- values ---------------------------------------------------------------------------------

    def constant(self, t):
        r = self.r
        name, bits, signed = t
        if signed is None:
            return r.choice(["0.0", "1.0", "(-1.0)", "0.5", "(-2.25)", "3.75", "1024.0", "1e10", "1e-3", "0x1.8p3", ".125"])
        k = r.random()
        if k < 0.5:
            v = r.randint(-9, 20)
        elif k < 0.75 and bits > 1:
            b = min(bits, 64)
            v = r.choice([(1 << (b - 1)) - 1, -(1 << (b - 1)) + 1, 1 << r.randint(0, b - 2), (1 << r.randint(1, b - 1)) - 1])
        else:
            v = r.getrandbits(min(max(bits, 2) - 1, 63))
        if not signed and v < 0:
            v = -v
        if bits == 1:
            v &= 1
        text = r.choice(["%d", "%d", "0x%X"]) % v if v >= 0 else "%d" % v
        if abs(v) >= 1 << 31 or r.random() < 0.1:
            text += r.choice(["L", "LL"]) if signed else "UL"
        elif not signed and r.random() < 0.4:
            text += "U"
        if r.random() < 0.05:
            text = "'%s'" % r.choice(["a", "Z", "0", "\\n", "\\0", "\\x7f", "\\\\"])
            return "((%s)%s)" % (name, text) if bits > 32 or bits == 32 and not signed else text
        if bits > 32 and "L" not in text or bits == 128 or bits >= 32 and not signed and "U" not in text:
            text = "(%s)%s" % (name, text)
        return "(%s)" % text if text[0] in "-(" else text

    def places(self, want=None, write=False):
        found = [p for p in self.globals + self.locals if (want is None or want(p[1])) and not (write and p[0] in self.fixed)]
        for n, t, k in self.arrays:
            if want is None or want(t):
                found.append(("%s[%s %% %d]" % (n, "(unsigned)(%s)" % self.atom_int(), k), t))
        for n, rec in self.record_vars:
            for m, t, bits, k in rec[1]:
                if want is None or want(t):
                    found.append(("%s.%s" % (n, m) + ("[%d]" % self.r.randrange(k) if k else ""), t if not bits else (t[0], bits, t[2], t)))
        for n, t in self.pointers:
            if want is None or want(t):
                found.append(("(*%s)" % n, t))
        return found

    def atom_int(self):
        found = [p[0] for p in self.locals + self.globals if p[1][2] is not None and p[1][1] <= 64]
        return self.r.choice(found) if found and self.r.random() < 0.8 else str(self.r.randint(0, 40))

    def read(self, want=None):
        found = self.places(want)
        if not found:
            return None
        p = self.r.choice(found)
        # What a wide bit-field is promoted to is where GCC and Clang part ways.
        return ("((%s)%s)" % (p[1][0], p[0]), p[1][3]) if len(p[1]) > 3 else p

    # A number of any kind, with nothing that happens on the way: (text, type).
    def expr(self, depth):
        r = self.r
        if depth <= 0 or r.random() < 0.15:
            if r.random() < 0.7:
                p = self.read()
                if p:
                    return p
            t = self.type()
            return self.constant(t), t
        k = r.random()
        if k < 0.42:
            return self.arithmetic(depth)
        if k < 0.52:
            a, ta = self.expr(depth - 1)
            b, tb = self.expr(depth - 1)
            return "(%s %s %s)" % (self.same_sign(a, ta, tb), r.choice(["<", "<=", ">", ">=", "==", "!="]), self.same_sign(b, tb, ta)), INT
        if k < 0.60:
            a, _ = self.expr(depth - 1)
            b, _ = self.expr(depth - 1)
            return "(%s %s %s)" % (a, r.choice(["&&", "||"]), b), INT
        if k < 0.70:
            c, _ = self.expr(depth - 1)
            a, ta = self.expr(depth - 1)
            b, tb = self.expr(depth - 1)
            return "(%s ? %s : %s)" % (c, a, b), self.common(ta, tb)
        if k < 0.84:
            return self.cast(depth)
        if k < 0.93:
            a, ta = self.integer(depth - 1)
            if r.random() < 0.4:
                return "(!%s)" % a, INT
            return "(~%s)" % a, INT if ta[1] < 32 else ta
        a, ta = self.expr(depth - 1)
        if ta[2] is None:
            return "(-%s)" % a, ta
        return "(-(unsigned long)%s)" % a, INTS[8]

    def same_sign(self, a, ta, tb):
        return a

    @staticmethod
    def common(a, b):
        for t in (FLOATS[2], FLOATS[1], FLOATS[0]):
            if a[0] == t[0] or b[0] == t[0]:
                return t
        a, b = (INT if t[1] < 32 or (t[1] == 32 and t[2]) else t for t in (a, b))
        if a[1] != b[1]:
            return a if a[1] > b[1] else b
        if a[2] != b[2]:
            return a if not a[2] else b
        return a if a[0] != "long" else b

    def integer(self, depth):
        for _ in range(4):
            e = self.expr(depth)
            if e[1][2] is not None:
                return e
        t = self.int_type()
        return self.constant(t), t

    def cast(self, depth):
        a, ta = self.expr(depth - 1)
        t = self.type()
        if ta[2] is None and t[2] is not None:
            if t[1] == 1:
                return "(_Bool)%s" % a, t
            macro = "TO_INT" if t[2] and t[1] > 16 else "TO_BIG" if t[1] >= 64 else None
            if macro is None:
                return "(%s)TO_INT(int, %s)" % (t[0], a), t
            return "%s(%s, %s)" % (macro, t[0], a), self.common(t, t) if t[1] < 32 else t
        return "((%s)%s)" % (t[0], a), t

    def arithmetic(self, depth):
        r = self.r
        op = r.choice("+-*+-*/%&|^&|^<>")
        if op in "+-*/" and r.random() < 0.2:
            a, ta = self.expr(depth - 1)
            b, tb = self.expr(depth - 1)
            t = self.common(ta, tb)
            if t[2] is None:
                return "(%s %s %s)" % (a, op, b), t
        a, ta = self.integer(depth - 1)
        b, tb = self.integer(depth - 1)
        t = self.common(ta, tb)
        if op in "&|^":
            return "(%s %s %s)" % (a, op, b), t
        if op in "<>":
            ta = self.common(ta, ta)
            by = "(%s & %d)" % (b, ta[1] - 1)
            if op == ">":
                return "(%s >> %s)" % (a, by), ta
            u = "unsigned __int128" if ta[1] == 128 else "unsigned long" if ta[1] == 64 else "unsigned"
            return "((%s)%s << %s)" % (u, a, by), (u, ta[1], False)
        if op in "/%":
            if t[2]:        # never by 0, nor by -1
                return "(%s %s ((%s & 1023) + 1))" % (a, op, b), t if t[1] > 32 else INT
            return "(%s %s ((%s)%s | 1))" % (a, op, t[0], b), t
        if not t[2]:
            return "(%s %s %s)" % (a, op, b), t
        if r.random() < 0.5:        # small enough to fit
            return "((%s & 0xFFF) %s (%s & 0x7FF))" % (a, op, b), t
        u = "unsigned __int128" if t[1] == 128 else "unsigned long" if t[1] == 64 else "unsigned"
        return "((%s)((%s)%s %s (%s)%s))" % (t[0], u, a, op, u, b), t

    def value_for(self, t, depth):
        for _ in range(6):
            e, te = self.expr(depth)
            if te[2] is None and t[2] is not None and t[0] != "_Bool":            # one bit of another type is no truth value
                continue
            if self.r.random() < 0.5 and t[2] is not None and te[2] is not None:
                e = "(%s)%s" % (t[0], e)
            return e
        return self.constant(t)

    # --- statements -------------------------------------------------------------------------------

    def mix(self, text, t):
        if t[2] is None:
            return "mix_%s(%s);" % ({"float": "f", "double": "d", "long double": "l"}[t[0]], text)
        if t[1] == 128:
            return "mix((U)%s); mix((U)(%s >> 64));" % (text, text)
        return "mix((U)%s);" % text

    def initial(self, t, k):
        r = self.r
        if not k:
            return self.constant(t)
        items = []
        for _ in range(r.randint(0, min(k, 5))):
            items.append((("[%d] = " % r.randrange(k)) if r.random() < 0.2 else "") + self.constant(t))
        # What goes past the end would be an error.
        at, kept = 0, []
        for i in items:
            if i.startswith("["):
                at = int(i[1:i.index("]")])
            if at >= k:
                break
            kept.append(i)
            at += 1
        return "{ %s }" % ", ".join(kept or ["0"])

    def declare(self, ind):
        r = self.r
        k = r.random()
        if k < 0.55:
            t = self.type()
            n = self.name("x")
            v = self.value_for(t, 2)
            static = r.random() < 0.08
            words = "static " if static else r.choice(["", "", "", "", "volatile ", "register "])
            self.out.append("%s%s%s %s = %s;" % (ind, words, t[0], n, self.constant(t) if static else v))
            self.locals.append((n, t))
        elif k < 0.75:
            t, n, k = self.type(), self.name("a"), r.randint(1, 12)
            self.out.append("%s%s %s[%d] = %s;" % (ind, t[0], n, k, self.initial(t, k)))
            self.arrays.append((n, t, k))
        elif k < 0.88:
            # Of the exact type, which only those that aren't bit-fields or the like have.
            exact = [p for p in self.globals if not p[0].startswith("(")]
            if exact:
                p = r.choice(exact)
                n = self.name("p")
                self.out.append("%s%s *%s = &%s;" % (ind, p[1][0], n, p[0]))
                self.pointers.append((n, p[1]))
        elif self.records:
            rec = r.choice(self.records)
            n = self.name("r")
            same = [v for v, q in self.record_vars if q is rec]
            v = r.choice(same) if same and r.random() < 0.6 else self.record_initial(rec)
            self.out.append("%sstruct %s %s = %s;" % (ind, rec[0], n, v))
            self.record_vars.append((n, rec))

    def record_initial(self, rec, literal=False):
        r = self.r
        parts = []
        members = list(rec[1])
        if r.random() < 0.5:
            r.shuffle(members)
            for m, t, bits, k in members[:r.randint(1, len(members))]:
                parts.append(".%s = %s" % (m, self.initial(t, k)))
        else:
            for m, t, bits, k in members[:r.randint(1, len(members))]:
                parts.append(self.initial(t, k))
        return "{ %s }" % ", ".join(parts)

    def assign(self, ind):
        r = self.r
        places = self.places(write=True)
        if not places:
            return
        p, t = r.choice(places)
        k = r.random()
        if k < 0.5 or t[2] is None:
            op = "=" if t[2] is not None or r.random() < 0.6 else r.choice(["+=", "-=", "*="])
            self.out.append("%s%s %s %s;" % (ind, p, op, self.value_for(t, 3)))
        elif k < 0.75:
            op = r.choice(["^=", "|=", "&="])
            self.out.append("%s%s %s %s;" % (ind, p, op, self.integer(2)[0]))
        elif k < 0.88 and (not t[2] or t[1] < 32):
            e, te = self.integer(2)
            self.out.append("%s%s %s (%s & 0xFF);" % (ind, p, r.choice(["+=", "-=", "*="]), e))
        elif k < 0.94:
            self.out.append("%s%s >>= (%s & %d);" % (ind, p, self.integer(1)[0], (t[1] if t[1] in (64, 128) else 32) - 1 if t[1] > 16 else 7))
        elif not t[2] or t[1] < 32:
            self.out.append("%s%s;" % (ind, r.choice(["%s++", "++%s", "%s--", "--%s"]) % p))

    def call(self, ind):
        r = self.r
        if not self.functions or self.loops > 1:
            return self.assign(ind)
        name, ret, params = r.choice(self.functions)
        args = []
        for t in params:
            if isinstance(t[1], list):
                same = [v for v, q in self.record_vars if q is t]
                args.append(r.choice(same) if same else "(struct %s)%s" % (t[0], self.record_initial(t)))
            else:
                args.append(self.value_for(t, 2))
        text = "%s(%s)" % (name, ", ".join(args))
        if isinstance(ret[1], list):
            v = self.name("r")
            self.out.append("%sstruct %s %s = %s;" % (ind, ret[0], v, text))
            self.record_vars.append((v, ret))
        else:
            v = self.name("x")
            self.out.append("%s%s %s = %s;" % (ind, ret[0], v, text))
            self.locals.append((v, ret))

    def block(self, ind, depth, count):
        keep = (len(self.locals), len(self.arrays), len(self.pointers), len(self.record_vars))
        for _ in range(count):
            self.statement(ind, depth)
        del self.locals[keep[0]:]
        del self.arrays[keep[1]:]
        del self.pointers[keep[2]:]
        del self.record_vars[keep[3]:]

    def statement(self, ind, depth):
        r = self.r
        k = r.random()
        if k < 0.25:
            return self.declare(ind)
        if k < 0.55 or depth <= 0:
            return self.assign(ind)
        if k < 0.62:
            return self.call(ind)
        inner = ind + "    "
        if k < 0.76:
            self.out.append("%sif (%s) {" % (ind, self.expr(3)[0]))
            self.block(inner, depth - 1, r.randint(1, 3))
            if r.random() < 0.5:
                self.out.append("%s} else {" % ind)
                self.block(inner, depth - 1, r.randint(1, 3))
            self.out.append("%s}" % ind)
        elif k < 0.90 and self.loops < 3:
            v = self.name("i")
            n = r.randint(1, 9)
            self.loops += 1
            self.locals.append((v, INT))
            self.fixed.add(v)
            kind = r.random()
            if kind < 0.5:
                self.out.append("%sfor (int %s = 0; %s < %d; %s++) {" % (ind, v, v, n, v))
            elif kind < 0.75:
                self.out.append("%s{ int %s = %d; while (%s-- > 0) {" % (ind, v, n, v))
            else:
                self.out.append("%s{ int %s = 0; do {" % (ind, v))
            self.block(inner, depth - 1, r.randint(1, 3))
            if r.random() < 0.4:
                self.out.append("%sif (%s) %s;" % (inner, self.expr(2)[0], r.choice(["break", "continue"])))
                self.block(inner, depth - 1, 1)
            self.out.append(ind + ("}" if kind < 0.5 else "} }" if kind < 0.75 else "} while (++%s < %d); }" % (v, n)))
            self.loops -= 1
            self.locals.pop()
        elif k < 0.96:
            e, t = self.integer(2)
            self.out.append("%sswitch (%s) {" % (ind, "(%s) %% 8" % e if t[1] <= 64 else "(int)%s & 7" % e))
            values = r.sample(range(-3, 9), r.randint(1, 5))
            order = values + ["default"]
            r.shuffle(order)
            used = set(values)
            for v in order:
                if v == "default":
                    self.out.append("%sdefault:" % ind)
                elif r.random() < 0.2 and not (used & {v + 100}):
                    self.out.append("%scase %d ... %d:" % (ind, v, v) if r.random() < 0.5 else "%scase %d: case %d:" % (ind, v, v + 100))
                    used.add(v + 100)
                else:
                    self.out.append("%scase %d:" % (ind, v))
                self.out.append(inner + "{")
                self.block(inner, depth - 1, r.randint(1, 2))
                self.out.append(inner + "}")
                if r.random() < 0.75:
                    self.out.append(inner + "break;")
            self.out.append("%s;}" % ind)
        else:
            label = self.name("L")
            self.out.append("%sif (%s) goto %s;" % (ind, self.expr(2)[0], label))
            self.out.append(ind + "{")
            self.block(inner, depth - 1, r.randint(1, 3))
            self.out.append(ind + "}")
            self.out.append("%s%s: ;" % (ind, label))

    # --- the program --------------------------------------------------------------------------------

    def function(self):
        r = self.r
        name = self.name("f")
        ret = r.choice(self.records) if self.records and r.random() < 0.25 else self.type()
        params = [r.choice(self.records) if self.records and r.random() < 0.2 else self.type() for _ in range(r.randint(0, 6))]
        names = [self.name("q") for _ in params]
        words = lambda t: ("struct " if isinstance(t[1], list) else "") + t[0]
        self.out.append("%s%s %s(%s)\n{" % (r.choice(["", "static ", "static inline "]), words(ret), name, ", ".join("%s %s" % (words(t), n) for t, n in zip(params, names)) or "void"))
        for t, n in zip(params, names):
            (self.record_vars if isinstance(t[1], list) else self.locals).append((n, t))
        keep = (list(self.locals), list(self.record_vars))
        for _ in range(r.randint(3, 9)):
            self.statement("    ", 3)
        if isinstance(ret[1], list):
            same = [v for v, q in self.record_vars if q is ret]
            self.out.append("    return %s;" % (r.choice(same) if same else "(struct %s)%s" % (ret[0], self.record_initial(ret))))
        else:
            self.out.append("    return %s;" % self.value_for(ret, 3))
        self.out.append("}\n")
        self.locals, self.arrays, self.pointers = [], [a for a in self.arrays if a[0].startswith("g")], []
        self.record_vars = [v for v in self.record_vars if v[0].startswith("g")]
        self.functions.append((name, ret, params))

    def program(self):
        r = self.r
        self.out.append(HEAD)
        for _ in range(r.randint(1, 4)):
            tag = self.name("s")
            members = []
            for _ in range(r.randint(1, 6)):
                t = self.type()
                k = r.random()
                bits = r.randint(1, t[1]) if k < 0.35 and t[2] is not None and t[1] <= 64 else 0
                members.append((self.name("m"), t, bits, r.randint(1, 4) if k > 0.85 else 0))
            self.out.append("struct %s { %s }%s;" % (tag, " ".join("%s %s%s;" % (t[0], m, " : %d" % b if b else "[%d]" % n if n else "") for m, t, b, n in members), " __attribute__((packed))" if r.random() < 0.1 else ""))
            self.records.append((tag, members))
        for _ in range(r.randint(3, 9)):
            t, n = self.type(), self.name("g")
            self.out.append("%s%s %s = %s;" % (r.choice(["", "static ", "volatile "]), t[0], n, self.constant(t)))
            if "volatile" not in self.out[-1]:
                self.globals.append((n, t))
            else:
                self.arrays.append(("(&%s)" % n, t, 1)) if False else None
        for _ in range(r.randint(1, 4)):
            t, n, k = self.type(), self.name("g"), r.randint(1, 20)
            self.out.append("%s%s %s[%d] = %s;" % (r.choice(["", "static "]), t[0], n, k, self.initial(t, k)))
            self.arrays.append((n, t, k))
        for _ in range(r.randint(1, 3)):
            rec, n = r.choice(self.records), self.name("g")
            self.out.append("static struct %s %s = %s;" % (rec[0], n, self.record_initial(rec)))
            self.record_vars.append((n, rec))
        self.out.append("")
        for _ in range(r.randint(1, 5)):
            self.function()
        self.out.append("static void all(void)\n{")
        for p, t in self.globals:
            self.out.append("    " + self.mix(p, t))
        for n, t, k in self.arrays:
            self.out.append("    for (int i = 0; i < %d; i++) { %s }" % (k, self.mix("%s[i]" % n, t)))
        for n, rec in self.record_vars:
            for m, t, bits, k in rec[1]:
                for i in range(max(k, 1)):
                    self.out.append("    " + self.mix("%s.%s" % (n, m) + ("[%d]" % i if k else ""), t))
        self.out.append('    printf("%016llx\\n", sum);\n}\n\nint main(void)\n{\n    all();')
        for _ in range(r.randint(2, 5)):
            for _ in range(r.randint(2, 5)):
                self.statement("    ", 3)
            self.out.append("    all();")
            for p, t in self.locals[-3:]:
                self.out.append("    " + self.mix(p, t))
        self.out.append("    all();\n    return 0;\n}")
        return "\n".join(self.out) + "\n"


def run(command, folder, seconds):
    try:
        r = subprocess.run(command, cwd=folder, capture_output=True, timeout=seconds)
        return r.returncode, r.stdout, r.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return "timeout", b"", ""


def check(seed):
    folder = tempfile.mkdtemp(prefix="npkcee-random-")
    try:
        text = Gen(seed).program()
        with open(folder + "/p.c", "w") as f:
            f.write(text)
        answers = {}
        for name, command in (("clang", ["clang-20", "-w", "-O1"]), ("gcc", ["gcc", "-w", "-O0"]), ("npkcee -O0", [NPKCEE, "-w", "-O0"]), ("npkcee -O2", [NPKCEE, "-w", "-O2"])):
            code, _, err = run(command + ["p.c", "-o", "p", "-lm"], folder, 60)
            if code != 0:
                return seed, name + " doesn't compile it: " + err[:400], text
            answers[name] = run(["./p"], folder, 10)[:2]
            if name == "gcc" and answers["gcc"] != answers["clang"]:
                return seed, "Clang and GCC disagree", text
            if name.startswith("npkcee") and answers[name] != answers["clang"]:
                return seed, name + " is wrong", text
        return seed, None, text
    finally:
        shutil.rmtree(folder)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", nargs="?", type=int, default=1000)
    p.add_argument("seed", nargs="?", type=int, default=1)
    p.add_argument("-j", type=int, default=os.cpu_count())
    p.add_argument("--keep", help="a folder for the programs that go wrong")
    p.add_argument("--show", action="store_true", help="print the program SEED, and do nothing else")
    a = p.parse_args()
    if a.show:
        print(Gen(a.seed).program(), end="")
        return
    bad = 0
    with concurrent.futures.ProcessPoolExecutor(a.j) as pool:
        for seed, why, text in pool.map(check, range(a.seed, a.seed + a.count), chunksize=4):
            if why:
                bad += 1
                if bad <= 12:
                    print("seed %d: %s" % (seed, why.strip()))
                if a.keep:
                    os.makedirs(a.keep, exist_ok=True)
                    with open("%s/%d.c" % (a.keep, seed), "w") as f:
                        f.write(text)
    print("%d random programs: %d go wrong" % (a.count, bad))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
