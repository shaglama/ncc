"""LLVM's text as formulas for Z3: what a function gives back, for any arguments.

run(module, name, args) goes through a function's blocks in order, with every value as a
z3 bit-vector, and answers with a Result: the value returned, the condition under which the
function is well-defined all the way (no signed overflow where it's marked `nsw`, no
division by zero and so on), the condition under which it traps, and memory afterwards.
There are no loops: run LLVM's unroller first. Whatever it doesn't know is an error, and
never a guess.
"""
import collections, re
import z3

Result = collections.namedtuple("Result", "value defined trapped memory")


Table = collections.namedtuple("Table", "name index")


class Unknown(Exception):
    pass


def split(text, sep=","):
    """`text` cut at each `sep` that isn't inside brackets."""
    parts, deep, start, quoted = [], 0, 0, False
    for i, c in enumerate(text):
        if c == '"':
            quoted = not quoted
        elif quoted:
            continue
        elif c in "([{<":
            deep += 1
        elif c in ")]}>":
            deep -= 1
        elif c == sep and deep == 0:
            parts.append(text[start:i].strip())
            start = i + 1
    last = text[start:].strip()
    return parts + [last] if last else parts


class Module:
    def __init__(self, text):
        self.types = {m[1]: m[2] for m in re.finditer(r"(?m)^(%[\w.$\"]+) = type (.*)$", text)}
        self.functions = {}
        for m in re.finditer(r"(?ms)^define ([^\n]*?)@(\"[^\"]*\"|[\w.$]+)\((.*?)\)([^\n]*)\{\n(.*?)^\}", text):
            self.functions[m[2].strip('"')] = (m[1], split(m[3]), m[5])
        # Tables of numbers, which LLVM makes of a switch. One that nobody can read is a 0 here.
        self.tables = {}
        for m in re.finditer(r"(?m)^@([\w.$]+) = [^\n]*constant \[\d+ x i(\d+)\] \[(.*?)\]", text):
            self.tables[m[1]] = (int(m[2]), [int(x.split()[1]) if x.split()[1] != "poison" else 0 for x in split(m[3]) if x[0] == "i"])

    def type(self, t):
        """int bits, ("array", n, t), ("struct", [t...], packed) or "ptr"."""
        t = t.strip()
        if t in self.types:
            return self.type(self.types[t])
        if re.fullmatch(r"i\d+", t):
            return int(t[1:])
        if t == "ptr":
            return "ptr"
        if t == "float" or t == "double":
            return ("real", 32 if t == "float" else 64)
        m = re.fullmatch(r"\[(\d+) x (.*)\]", t)
        if m:
            return ("array", int(m[1]), self.type(m[2]))
        if t[:2] == "<{":
            return ("struct", [self.type(x) for x in split(t[2:-2])], True)
        if t[:1] == "{":
            return ("struct", [self.type(x) for x in split(t[1:-1])], False)
        raise Unknown("type " + t)

    def bits(self, t):
        if t == "ptr":
            return 64
        if isinstance(t, int):
            return t
        if t[0] == "real":
            return t[1]
        raise Unknown(f"bits of {t}")

    def align(self, t):
        if t == "ptr":
            return 8
        if isinstance(t, int):
            n = (t + 7) // 8
            a = 1
            while a < n and a < 16:
                a *= 2
            return a
        if t[0] == "real":
            return t[1] // 8
        if t[0] == "array":
            return self.align(t[2])
        return 1 if t[2] else max([self.align(x) for x in t[1]] or [1])

    def size(self, t):
        if t == "ptr":
            return 8
        if isinstance(t, int):
            n, a = (t + 7) // 8, self.align(t)
            return (n + a - 1) // a * a
        if t[0] == "real":
            return t[1] // 8
        if t[0] == "array":
            return t[1] * self.size(t[2])
        end, a = self.offset(t, len(t[1])), self.align(t)
        return (end + a - 1) // a * a

    def offset(self, t, n):
        at = 0
        for i, x in enumerate(t[1]):
            a = 1 if t[2] else self.align(x)
            if i == n:
                return (at + a - 1) // a * a
            at = (at + a - 1) // a * a + self.size(x)
        return at


def take_type(text):
    """The type that `text` starts with, and the rest."""
    text = text.strip()
    if text[0] in "{[<":
        deep = 0
        for i, c in enumerate(text):
            deep += (c in "{[<") - (c in "}]>")
            if deep == 0:
                return text[:i + 1], text[i + 1:].strip()
    m = re.match(r"(%\"[^\"]*\"|[%\w.$]+)\s*(.*)", text, re.S)
    return m[1], m[2]


def either(c, x, y):
    """`x` when `c` holds, and otherwise `y`: for structs, part by part."""
    return [either(c, a, b) for a, b in zip(x, y)] if isinstance(x, list) else z3.If(c, x, y)


WORDS = r"\b(noundef|signext|zeroext|nonnull|noalias|nocapture|readonly|writeonly|returned|inreg|dereferenceable\(\d+\)|align \d+|range\([^)]*\)|captures\([^)]*\))\s*"


class Run:
    def __init__(self, module, name, args, memory=None, known=None):
        self.m = module
        self.name = name
        self.v = {}
        self.defined = z3.BoolVal(True)
        self.trapped = z3.BoolVal(False)
        self.memory = memory
        self.known = known or {}
        self.stack = 0x7000000000000000
        self.args = args

    def value(self, t, text):
        text = re.sub(WORDS, "", text).strip()
        if text in self.v:
            return self.v[text]
        if text in ("undef", "poison"):
            if isinstance(t, tuple) and t[0] == "struct":
                return [self.value(x, text) for x in t[1]]
            return z3.FreshConst(z3.BitVecSort(self.m.bits(t)), "undef")
        if text == "zeroinitializer" and isinstance(t, tuple):
            return [self.value(x, text) for x in (t[1] if t[0] == "struct" else [t[2]] * t[1])]
        if isinstance(t, tuple) and t[0] == "struct" and text[0] == "{":
            return [self.value(a, b) for a, b in ((self.m.type(x), y) for x, y in map(take_type, split(text[1:-1])))]
        if text[1:] in self.m.tables and text[0] == "@":
            return Table(text[1:], z3.BitVecVal(0, 64))
        n = self.m.bits(t)
        if text == "null" or text == "zeroinitializer":
            return z3.BitVecVal(0, n)
        if text in ("true", "false"):
            return z3.BitVecVal(text == "true", 1)
        if re.fullmatch(r"-?\d+", text):
            return z3.BitVecVal(int(text), n)
        if text[:3] == "u0x":
            return z3.BitVecVal(int(text[3:], 16), n)
        raise Unknown("value " + text)

    def typed(self, text):
        t, rest = take_type(text)
        t = self.m.type(t)
        return t, self.value(t, rest)

    def need(self, here, condition):
        self.defined = z3.And(self.defined, z3.Implies(here, condition))

    def load(self, at, bits):
        if self.memory is None:
            raise Unknown("memory")
        parts = [z3.Select(self.memory, at + i) for i in range((bits + 7) // 8)]
        whole = z3.Concat(*reversed(parts)) if len(parts) > 1 else parts[0]
        return z3.Extract(bits - 1, 0, whole) if whole.size() != bits else whole

    def store(self, here, at, v):
        if self.memory is None:
            raise Unknown("memory")
        n = (v.size() + 7) // 8 * 8
        w = z3.ZeroExt(n - v.size(), v) if n != v.size() else v
        after = self.memory
        for i in range(n // 8):
            after = z3.Store(after, at + i, z3.Extract(8 * i + 7, 8 * i, w))
        self.memory = after if z3.is_true(here) else z3.If(here, after, self.memory)

    def binary(self, here, op, flags, a, b):
        n = a.size()
        if op == "add":
            if "nsw" in flags:
                self.need(here, z3.And(z3.BVAddNoOverflow(a, b, True), z3.BVAddNoUnderflow(a, b)))
            if "nuw" in flags:
                self.need(here, z3.BVAddNoOverflow(a, b, False))
            return a + b
        if op == "sub":
            if "nsw" in flags:
                self.need(here, z3.And(z3.BVSubNoOverflow(a, b), z3.BVSubNoUnderflow(a, b, True)))
            if "nuw" in flags:
                self.need(here, z3.UGE(a, b))
            return a - b
        if op == "mul":
            if "nsw" in flags:
                self.need(here, z3.And(z3.BVMulNoOverflow(a, b, True), z3.BVMulNoUnderflow(a, b)))
            if "nuw" in flags:
                self.need(here, z3.BVMulNoOverflow(a, b, False))
            return a * b
        if op in ("udiv", "sdiv", "urem", "srem"):
            self.need(here, b != 0)
            if op[0] == "s":
                self.need(here, z3.Not(z3.And(a == z3.BitVecVal(1 << (n - 1), n), b == z3.BitVecVal(-1, n))))
            if "exact" in flags:
                self.need(here, (z3.URem(a, b) if op == "udiv" else z3.SRem(a, b)) == 0)
            return {"udiv": z3.UDiv, "sdiv": lambda x, y: x / y, "urem": z3.URem, "srem": z3.SRem}[op](a, b)
        if op in ("shl", "lshr", "ashr"):
            self.need(here, z3.ULT(b, n))
            r = {"shl": a << b, "lshr": z3.LShR(a, b), "ashr": a >> b}[op]
            if "nuw" in flags:
                self.need(here, z3.LShR(r, b) == a)
            if "nsw" in flags:
                self.need(here, (r >> b) == a)
            if "exact" in flags:
                self.need(here, ((z3.LShR(a, b) if op == "lshr" else a >> b) << b) == a)
            return r
        if op == "or" and "disjoint" in flags:
            self.need(here, a & b == 0)
        return {"and": a & b, "or": a | b, "xor": a ^ b}[op]

    def compare(self, how, a, b):
        c = {"eq": a == b, "ne": a != b, "ult": z3.ULT(a, b), "ule": z3.ULE(a, b), "ugt": z3.UGT(a, b), "uge": z3.UGE(a, b),
             "slt": a < b, "sle": a <= b, "sgt": a > b, "sge": a >= b}[how]
        return z3.If(c, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))

    def call(self, here, text):
        m = re.search(r"@(\"[^\"]*\"|[\w.$]+)\(", text)
        if not m:
            raise Unknown("call " + text)
        name = m[1].strip('"')
        deep, i = 1, m.end()
        while deep:
            deep += (text[i] == "(") - (text[i] == ")")
            i += 1
        args = [self.typed(x)[1] for x in split(re.sub(WORDS, "", text[m.end():i - 1])) if not x.startswith("metadata")]
        if name in self.known:
            return self.known[name](self, here, args)
        if name in self.m.functions:
            inner = Run(self.m, name, args, self.memory, self.known).go()
            self.need(here, inner.defined)
            self.trapped = z3.Or(self.trapped, z3.And(here, inner.trapped))
            if self.memory is not None:
                self.memory = z3.If(here, inner.memory, self.memory)
            return inner.value
        base = name.split(".")
        if base[0] != "llvm":
            raise Unknown("call of " + name)
        what = base[1]
        if what in ("lifetime", "assume", "experimental", "dbg"):
            if what == "assume":
                self.need(here, args[0] == 1)
            return None
        if what in ("umin", "umax", "smin", "smax"):
            a, b = args
            return z3.If({"umin": z3.ULT(a, b), "umax": z3.UGT(a, b), "smin": a < b, "smax": a > b}[what], a, b)
        if what == "abs":
            self.need(here, z3.Or(args[1] == 0, args[0] != z3.BitVecVal(1 << (args[0].size() - 1), args[0].size())))
            return z3.If(args[0] < 0, -args[0], args[0])
        if what in ("fshl", "fshr"):
            a, b, c = args
            n = a.size()
            both, c = z3.Concat(a, b), z3.ZeroExt(n, z3.URem(c, z3.BitVecVal(n, n)))
            return z3.Extract(2 * n - 1, n, both << c) if what == "fshl" else z3.Extract(n - 1, 0, z3.LShR(both, c))
        if what in ("ctlz", "cttz"):
            n = args[0].size()
            r = z3.BitVecVal(n, n)
            for k in (range(n) if what == "ctlz" else reversed(range(n))):
                r = z3.If(z3.Extract(k, k, args[0]) == 1, z3.BitVecVal(n - 1 - k if what == "ctlz" else k, n), r)
            self.need(here, z3.Or(args[1] == 0, args[0] != 0))
            return r
        if what == "bswap":
            return z3.Concat(*[z3.Extract(8 * i + 7, 8 * i, args[0]) for i in range(args[0].size() // 8)])
        if what in ("usub", "uadd") and base[2] == "sat":
            a, b = args
            return z3.If(z3.ULT(a, b), z3.BitVecVal(0, a.size()), a - b) if what == "usub" else z3.If(z3.ULT(a + b, a), z3.BitVecVal(-1, a.size()), a + b)
        if base[2:4] == ["with", "overflow"]:
            a, b = args
            signed = what[0] == "s"
            r = {"add": a + b, "sub": a - b, "mul": a * b}[what[1:]]
            fine = {"add": lambda: z3.And(z3.BVAddNoOverflow(a, b, signed), z3.BVAddNoUnderflow(a, b) if signed else True),
                    "sub": lambda: z3.And(z3.BVSubNoOverflow(a, b) if signed else True, z3.BVSubNoUnderflow(a, b, signed)),
                    "mul": lambda: z3.And(z3.BVMulNoOverflow(a, b, signed), z3.BVMulNoUnderflow(a, b) if signed else True)}[what[1:]]()
            return [r, z3.If(fine, z3.BitVecVal(0, 1), z3.BitVecVal(1, 1))]
        if what == "trap":
            self.trapped = z3.Or(self.trapped, here)
            return None
        if what == "memset" or what == "memcpy":
            size = z3.simplify(args[2])
            if not z3.is_bv_value(size):
                raise Unknown("a block of unknown size")
            data = [args[1]] * size.as_long() if what == "memset" else [z3.Select(self.memory, args[1] + i) for i in range(size.as_long())]
            for i, x in enumerate(data):
                self.store(here, args[0] + i, x)
            return None
        raise Unknown("call of " + name)

    def step(self, here, text):
        """The value of one instruction that isn't the end of a block."""
        op, rest = text.split(" ", 1)
        if op in ("tail", "musttail", "notail"):
            return self.step(here, rest)
        if op == "call":
            return self.call(here, rest)
        if op in ("add", "sub", "mul", "udiv", "sdiv", "urem", "srem", "shl", "lshr", "ashr", "and", "or", "xor"):
            flags = []
            while rest.split(" ", 1)[0] in ("nsw", "nuw", "exact", "disjoint"):
                f, rest = rest.split(" ", 1)
                flags.append(f)
            t, rest = take_type(rest)
            a, b = split(rest)
            t = self.m.type(t)
            return self.binary(here, op, flags, self.value(t, a), self.value(t, b))
        if op == "icmp":
            rest = rest.replace("samesign ", "")
            how, rest = rest.split(" ", 1)
            t, rest = take_type(rest)
            a, b = split(rest)
            t = self.m.type(t)
            return self.compare(how, self.value(t, a), self.value(t, b))
        if op == "select":
            c, a, b = [self.typed(x)[1] for x in split(rest)]
            return either(c == 1, a, b)
        if op in ("zext", "sext", "trunc", "ptrtoint", "inttoptr", "bitcast", "freeze"):
            flags = []
            while rest.split(" ", 1)[0] in ("nneg", "nuw", "nsw"):
                f, rest = rest.split(" ", 1)
                flags.append(f)
            what, _, to = rest.partition(" to ")
            _, a = self.typed(what)
            if op == "freeze":
                return a
            n = self.m.bits(self.m.type(to))
            if op == "trunc" or n < a.size():
                r = z3.Extract(n - 1, 0, a)
                if "nuw" in flags:
                    self.need(here, z3.ZeroExt(a.size() - n, r) == a)
                if "nsw" in flags:
                    self.need(here, z3.SignExt(a.size() - n, r) == a)
                return r
            if "nneg" in flags:
                self.need(here, a >= 0)
            return z3.SignExt(n - a.size(), a) if op == "sext" else z3.ZeroExt(n - a.size(), a) if n > a.size() else a
        if op == "extractvalue":
            what, *path = split(rest)
            _, a = self.typed(what)
            for i in path:
                a = a[int(i)]
            return a
        if op == "insertvalue":
            what, new, *path = split(rest)
            _, a = self.typed(what)
            _, b = self.typed(new)

            def put(a, path):
                a = list(a)
                a[path[0]] = put(a[path[0]], path[1:]) if len(path) > 1 else b
                return a
            return put(a, [int(i) for i in path])
        if op == "alloca":
            words = split(rest)
            size = self.m.size(self.m.type(words[0]))
            self.stack -= (size + 31) // 16 * 16
            return z3.BitVecVal(self.stack, 64)
        if op == "getelementptr":
            rest = re.sub(r"^((inbounds|nuw|nusw)\s+)*", "", rest)
            t, *index = split(rest)
            t = self.m.type(t)
            _, at = self.typed(index[0])
            if isinstance(at, Table):
                if t[0] != "array" or len(index) != 3 or not z3.is_true(z3.simplify(self.typed(index[1])[1] == 0)):
                    raise Unknown("this use of a table: " + text)
                return Table(at.name, self.typed(index[2])[1])
            for k, x in enumerate(index[1:]):
                _, i = self.typed(x)
                i = z3.SignExt(64 - i.size(), i) if i.size() < 64 else i
                if k == 0:
                    at = at + i * self.m.size(t)
                elif t[0] == "array":
                    t = t[2]
                    at = at + i * self.m.size(t)
                else:
                    n = z3.simplify(i).as_long()
                    at = at + self.m.offset(t, n)
                    t = t[1][n]
            return at
        if op == "load":
            t, where = split(rest.replace("volatile ", ""))[:2]
            _, at = self.typed(where)
            n = self.m.bits(self.m.type(t))
            if isinstance(at, Table):
                width, numbers = self.m.tables[at.name]
                if width != n:
                    raise Unknown("a part of a table's number")
                self.need(here, z3.ULT(at.index, len(numbers)))
                r = z3.BitVecVal(numbers[-1], n)
                for i, x in enumerate(numbers[:-1]):
                    r = z3.If(at.index == i, z3.BitVecVal(x, n), r)
                return r
            return self.load(at, n)
        if op == "store":
            what, where = split(rest.replace("volatile ", ""))[:2]
            _, v = self.typed(what)
            _, at = self.typed(where)
            self.store(here, at, v)
            return None
        raise Unknown("instruction " + text)

    def go(self):
        head, params, body = self.m.functions[self.name]
        for p, a in zip(params, self.args):
            self.v[p.split()[-1]] = a
        blocks, now = {}, []
        label = f"%{len(params)}"
        first = None
        body = re.sub(r"\n\s+(\]|i\d+ \S+, label)", r" \1", body)          # a switch on one line
        for line in body.split("\n"):
            line = re.sub(r", ![\w.]+ (![\w.]+|!DILocation.*)", "", line.split(" ; ")[0].split(", !dbg")[0].split(", !prof")[0].split(", !tbaa")[0]).rstrip()
            line = re.sub(r"\s*;.*$", "", line)
            line = re.sub(r"\)?\s+#\d+$", lambda m: ")" if m[0].startswith(")") else "", line)
            m = re.match(r"(\"[^\"]*\"|[\w.$-]+):", line)
            if m:
                label = "%" + m[1]
                blocks[label] = now = []
                first = first or label
            elif line.strip() and not line.strip().startswith("#dbg"):
                if first is None:
                    first = label
                    blocks[label] = now
                now.append(line.strip())
        order, state = [], {}

        def visit(b):
            state[b] = 1
            for t in set(re.findall(r"label (%\"[^\"]*\"|%[\w.$-]+)", blocks[b][-1])):
                if state.get(t) == 1:
                    raise Unknown("a loop")
                if t not in state:
                    visit(t)
            state[b] = 2
            order.insert(0, b)
        visit(first)
        reach = {first: z3.BoolVal(True)}
        edges = {}
        returned = None
        for b in order:
            if b != first:
                reach[b] = z3.simplify(z3.Or(*[c for (f, t), c in edges.items() if t == b]))
            here = reach[b]
            merged = {}
            for text in blocks[b][:-1]:
                name, eq, what = text.partition(" = ")
                if not eq or not name.startswith("%"):
                    self.step(here, text)
                    continue
                if what.startswith("phi "):
                    t, rest = take_type(what[4:])
                    t = self.m.type(t)
                    r = None
                    for pair in split(rest):
                        v, f = [x.strip() for x in split(pair[1:-1])]
                        if (f, b) not in edges:
                            continue
                        v = self.value(t, v)
                        c = edges[f, b]
                        r = v if r is None else either(c, v, r)
                    merged[name] = r
                    continue
                if merged:
                    self.v.update(merged)
                    merged = {}
                self.v[name] = self.step(here, what)
            self.v.update(merged)
            end = blocks[b][-1]
            if end.startswith("ret "):
                r = None if end == "ret void" else self.typed(end[4:])[1]
                if returned is None or r is None:
                    returned = r if returned is None else returned
                else:
                    returned = either(here, r, returned)
            elif end.startswith("br i1 "):
                c, yes, no = split(end[3:])
                c = self.typed(c)[1] == 1
                yes, no = yes.split()[1], no.split()[1]
                if yes == no:
                    edges[b, yes] = here
                else:
                    edges[b, yes], edges[b, no] = z3.And(here, c), z3.And(here, z3.Not(c))
            elif end.startswith("br "):
                edges[b, end.split()[2]] = here
            elif end.startswith("switch "):
                m = re.match(r"switch (.*), label (\S+) \[(.*)\]", end)
                t, v = self.typed(m[1])
                rest = here
                for k, to in re.findall(r"i\d+ (-?\w+), label (\S+)", m[3]):
                    c = v == self.value(t, k)
                    old = edges.get((b, to))
                    edges[b, to] = z3.And(here, c) if old is None else z3.Or(old, z3.And(here, c))
                    rest = z3.And(rest, z3.Not(c))
                old = edges.get((b, m[2]))
                edges[b, m[2]] = rest if old is None else z3.Or(old, rest)
            elif end == "unreachable":
                self.need(here, self.trapped)
            else:
                raise Unknown("end " + end)
        return Result(returned, self.defined, self.trapped, self.memory)


def run(module, name, args, memory=None, known=None):
    return Run(module, name, args, memory, known).go()
