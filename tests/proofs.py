#!/usr/bin/env python3
"""What Z3 can prove of npkcee: not for the values that a test happens to try, but for all of them.

    tests/proofs.py [operators] [bits] [floats] [hard] [-j N]

operators  Every operator of C on each pair of its 12 integer types, and each conversion:
           npkcee's code gives what the standard says, wherever the standard says anything.
           The rules are written again here, from C17 6.3.1 and 6.5, and not taken from npkcee.
bits       Bit-fields and packed members: after a write and a read, npkcee's code and Clang's
           leave the same answer and the same bytes in memory.
floats     The arithmetic that npkcee does itself, when it works out constants: `float` and
           `double` numbers compared, and turned into each other and into whole numbers,
           against Z3's own idea of IEEE 754.
hard       The same for adding, multiplying and dividing. Z3 had no answer for one `float`
           addition after 25 minutes, so these are only asked by name. What's known of them
           is what tests/softfloat.py tries, against Clang.

A proof needs z3's Python package. It says something of npkcee's code before LLVM changes it:
LLVM is trusted with the rest.
"""
import argparse, concurrent.futures, os, random, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tests/tools")
import z3
import ir_terms

NPKCEE = ROOT + "/build/npkcee_core"
OPT = "opt-20"
# name, bits, signed, rank
TYPES = [("_Bool", 1, False, 0), ("char", 8, True, 1), ("signed char", 8, True, 1), ("unsigned char", 8, False, 1), ("short", 16, True, 2), ("unsigned short", 16, False, 2),
         ("int", 32, True, 3), ("unsigned", 32, False, 3), ("long", 64, True, 4), ("unsigned long", 64, False, 4), ("long long", 64, True, 5), ("unsigned long long", 64, False, 5)]
WIDE = [("__int128", 128, True, 6), ("unsigned __int128", 128, False, 6)]
INT = TYPES[6]
BINARY = ["+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>", "<", "<=", ">", ">=", "==", "!=", "&&", "||"]


def promoted(t):
    return INT if t[3] < 3 else t


def common(a, b):
    """The usual arithmetic conversions, 6.3.1.8."""
    a, b = promoted(a), promoted(b)
    if a[:3] == b[:3] and a[3] == b[3]:
        return a
    if a[2] == b[2]:
        return a if a[3] > b[3] else b
    u, s = (a, b) if not a[2] else (b, a)
    if u[3] >= s[3]:
        return u
    if s[1] > u[1]:
        return s
    return next(t for t in TYPES + WIDE if t[3] == s[3] and not t[2])


def convert(v, old, new):
    """6.3.1.2 and 6.3.1.3: `v` holds a value of type `old`, in as many bits as that has."""
    if new[1] == 1:
        return z3.If(v == 0, z3.BitVecVal(0, 1), z3.BitVecVal(1, 1))
    if new[1] <= v.size():
        return z3.Extract(new[1] - 1, 0, v)
    n = new[1] - v.size()
    return z3.SignExt(n, v) if old[2] else z3.ZeroExt(n, v)


def one_or_none(c):
    return z3.If(c, z3.BitVecVal(1, 32), z3.BitVecVal(0, 32))


def meaning(op, a, ta, b, tb):
    """What 6.5 says: (value, type, when it's defined)."""
    yes = z3.BoolVal(True)
    if op in ("&&", "||"):
        x, y = a != 0, b != 0
        return one_or_none(z3.And(x, y) if op == "&&" else z3.Or(x, y)), INT, yes
    if op in ("<<", ">>"):
        t, tb2 = promoted(ta), promoted(tb)
        x, y = convert(a, ta, t), convert(b, tb, tb2)
        n = t[1]
        # As long as both, so that the comparison means what it says.
        wide = max(n, tb2[1]) + 1
        by = z3.SignExt(wide - y.size(), y) if tb2[2] else z3.ZeroExt(wide - y.size(), y)
        fine = z3.And(by >= 0, by < n)
        small = z3.Extract(n - 1, 0, by)
        if op == "<<":
            # Of a negative number, or into the sign: undefined in C17, and shifted all the same by GCC, Clang and npkcee.
            return x << small, t, fine
        return (x >> small) if t[2] else z3.LShR(x, small), t, fine
    t = common(ta, tb)
    x, y = convert(a, ta, t), convert(b, tb, t)
    s = t[2]
    if op in ("<", "<=", ">", ">=", "==", "!="):
        c = {"<": x < y if s else z3.ULT(x, y), "<=": x <= y if s else z3.ULE(x, y), ">": x > y if s else z3.UGT(x, y), ">=": x >= y if s else z3.UGE(x, y), "==": x == y, "!=": x != y}[op]
        return one_or_none(c), INT, yes
    n = t[1]
    if op in ("+", "-", "*"):
        # In twice the bits nothing overflows: defined when the value is the same in fewer. For a
        # product that's a question Z3 can't answer, and it has a word of its own for it.
        X, Y = (z3.SignExt(n, x), z3.SignExt(n, y)) if s else (z3.ZeroExt(n, x), z3.ZeroExt(n, y))
        if op == "*":
            fine = z3.And(z3.BVMulNoOverflow(x, y, True), z3.BVMulNoUnderflow(x, y))
            r = x * y
        else:
            whole = X + Y if op == "+" else X - Y
            r = z3.Extract(n - 1, 0, whole)
            fine = z3.SignExt(n, r) == whole
        return r, t, fine if s else yes
    if op in ("/", "%"):
        least = z3.BitVecVal(1 << (n - 1), n)
        fine = z3.And(y != 0, z3.Not(z3.And(x == least, y == -1))) if s else y != 0
        return {"/": x / y if s else z3.UDiv(x, y), "%": z3.SRem(x, y) if s else z3.URem(x, y)}[op], t, fine
    return {"&": x & y, "|": x | y, "^": x ^ y}[op], t, yes


def argument(name, t):
    """As a caller hands it over, and the value it stands for. A _Bool comes as an i1 or an i8 that's 0 or 1."""
    return z3.BitVec(name, t[1])


def functions_of(source, compiler, more=()):
    """The module, with the variables on the stack turned into values and nothing else done."""
    with tempfile.TemporaryDirectory() as tmp:
        with open(tmp + "/p.c", "w") as f:
            f.write(source)
        r = subprocess.run(compiler + [tmp + "/p.c", "-o", tmp + "/p.ll"], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("this doesn't compile: " + (r.stderr + r.stdout)[:1000])
        r = subprocess.run([OPT, "-S", "-passes=" + ",".join(["sroa", "simplifycfg"] + list(more)), tmp + "/p.ll", "-o", "-"], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("LLVM refuses it: " + r.stderr[:1000])
        return ir_terms.Module(r.stdout)


def ask(claim, assume, seconds=60, logic="QF_BV"):
    """None when `claim` holds whenever `assume` does, and otherwise a case or a word for it."""
    s = z3.SolverFor(logic)
    s.set("timeout", seconds * 1000)
    s.add(assume, z3.Not(claim))
    r = s.check()
    if r == z3.unsat:
        return None
    return str(s.model())[:300] if r == z3.sat else "no answer in time"


def in_registers(module, name, args):
    """A narrow argument comes in as many bits as the function says."""
    params = module.functions[name][1]
    given = []
    for p, (v, t) in zip(params, args):
        n = module.bits(module.type(p.split()[0]))
        given.append(v if n == v.size() else (z3.SignExt if t[2] else z3.ZeroExt)(n - v.size(), v))
    return given


# --- operators ---------------------------------------------------------------------------------------------------

def operator_cases():
    """(name, C, what it means): each a function of one or two integers."""
    cases = []
    both = TYPES + WIDE
    for i, ta in enumerate(both):
        for j, tb in enumerate(both):
            if ta[1] == 128 or tb[1] == 128:
                chosen = [op for op in BINARY if op not in "*/%"] if j % 5 == 0 or i % 5 == 0 or ta == tb else ["+", "<", "=="]
            else:
                chosen = BINARY
            for k, op in enumerate(chosen):
                cases.append((f"b{i}_{j}_{k}", ta, op, tb))
        for k, op in enumerate(["-", "~", "!", "+"]):
            cases.append((f"u{i}_{k}", ta, op, None))
        for j, tb in enumerate(both):
            cases.append((f"c{i}_{j}", ta, "cast", tb))
        for k, op in enumerate(["+=", "-=", "*=", "<<=", "&=", "++", "--", "x++"]):
            if ta[1] < 128:
                cases.append((f"a{i}_{k}", ta, op, TYPES[(5 * i + 3 * k) % 12]))
    return cases


def c_of(case):
    name, ta, op, tb = case
    if op == "cast":
        return f"{tb[0]} {name}({ta[0]} a) {{ return a; }}"
    if tb is None:
        return f"__typeof__({op}({ta[0]})0) {name}({ta[0]} a) {{ return {op}a; }}"
    if op in ("++", "--"):
        return f"{ta[0]} {name}({ta[0]} a) {{ {op}a; return a; }}"
    if op == "x++":
        return f"{ta[0]} {name}({ta[0]} a) {{ {ta[0]} b = a++; return a == b; }}"
    if op[-1] == "=" and op not in ("<=", ">=", "==", "!="):
        return f"{ta[0]} {name}({ta[0]} a, {tb[0]} b) {{ a {op} b; return a; }}"
    return f"__typeof__(({ta[0]})1 {op} ({tb[0]})1) {name}({ta[0]} a, {tb[0]} b) {{ return a {op} b; }}"


def prove_operator(module, case):
    name, ta, op, tb = case
    a = argument("a", ta)
    args = [(a, ta)]
    if op == "cast":
        want, tr, fine = convert(a, ta, tb), tb, z3.BoolVal(True)
    elif tb is None:
        t = promoted(ta)
        x = convert(a, ta, t)
        least = z3.BitVecVal(1 << (t[1] - 1), t[1])
        want, tr, fine = {"-": (-x, t, x != least if t[2] else z3.BoolVal(True)), "~": (~x, t, z3.BoolVal(True)), "+": (x, t, z3.BoolVal(True)),
                          "!": (one_or_none(a == 0), INT, z3.BoolVal(True))}[op]
    elif op in ("++", "--", "x++"):
        r, t, fine = meaning("-" if op == "--" else "+", a, ta, z3.BitVecVal(1, 32), INT)
        want, tr = convert(r, t, ta), ta
        if op == "x++":
            want = convert(one_or_none(want == a), INT, ta)
    else:
        b = argument("b", tb)
        args.append((b, tb))
        if op[-1] == "=" and op not in ("<=", ">=", "==", "!="):
            r, t, fine = meaning(op[:-1], a, ta, b, tb)
            want, tr = convert(r, t, ta), ta
        else:
            want, tr, fine = meaning(op, a, ta, b, tb)
    got = ir_terms.run(module, name, in_registers(module, name, args))
    value = got.value
    # What's returned in a wider register has to be the value all the way up, as the ABI wants it.
    full = want if value.size() == want.size() else (z3.SignExt if tr[2] else z3.ZeroExt)(value.size() - want.size(), want) if value.size() > want.size() else None
    if full is None:
        return f"it returns {value.size()} bits, and {tr[0]} has {want.size()}"
    # Two questions, since each is easier alone.
    return ask(got.defined, fine) or ask(value == full, fine)


def part_of_operators(k, n):
    z3.main_ctx()
    cases = operator_cases()[k::n]
    module = functions_of("\n".join(map(c_of, cases)), [NPKCEE, "-w"])
    bad = []
    for c in cases:
        try:
            why = prove_operator(module, c)
        except ir_terms.Unknown as e:
            why = f"the proof doesn't know {e}"
        if why:
            bad.append(f"{c_of(c)}: {why}")
    return len(cases), bad


# --- bit-fields --------------------------------------------------------------------------------------------------

def record(r, n):
    """A struct with bit-fields, and the names of its members with their types."""
    members, lines = [], []
    for i in range(r.randint(2, 7)):
        t = r.choice(TYPES)
        if r.random() < .75:
            width = r.randint(1, t[1])
            lines.append(f"{t[0]} m{i} : {width};")
            if r.random() < .15:
                lines.append(f"{t[0]} : {r.choice([0, 1, 5]) if t[1] > 5 else 0};")
        else:
            lines.append(f"{t[0]} m{i};")
        members.append((f"m{i}", t))
    packed = "__attribute__((packed)) " if r.random() < .35 else ""
    return f"{r.choice(['struct', 'struct', 'struct', 'union'])} {packed}S{n} {{ {' '.join(lines)} }}", members


def bits_cases(k, n):
    r = random.Random(1000 + k)
    source, cases = [], []
    for i in range(max(1, 240 // n)):
        text, members = record(r, i)
        kind = text.split()[0] + f" S{i}"
        source.append(text + ";")
        # A plain _Bool has a 0 or a 1 in it, or reading it means nothing.
        bools = [m for m, t in members if t[1] == 1 and f" {m};" in text]
        for m in bools:
            source.append(f"void *f{i}{m}_at({kind} *p) {{ return &p->{m}; }}")
        for m, t in members:
            f = f"f{i}{m}"
            other, u = r.choice(members)
            op = r.choice(["=", "+=", "-=", "^=", "|=", "<<=", "&="])
            by = "1" if op == "<<=" else "v"
            source += [f"{t[0]} {f}_get({kind} *p) {{ return p->{m}; }}", f"int {f}_test({kind} *p) {{ return p->{m} ? 5 : 9; }}",
                       f"{t[0]} {f}_put({kind} *p, {t[0]} v) {{ return p->{m} = v; }}", f"{t[0]} {f}_change({kind} *p, {t[0]} v) {{ return p->{m} {op} {by}; }}",
                       f"{t[0]} {f}_step({kind} *p) {{ return p->{m}++; }}", f"void {f}_move({kind} *p) {{ p->{m} = p->{other}; }}"]
            cases += [(f + what, t if what in ("_put", "_change") else None, [f"f{i}{b}_at" for b in bools]) for what in ("_get", "_test", "_put", "_change", "_step", "_move")]
    return "\n".join(source), cases


def part_of_bits(k, n):
    source, cases = bits_cases(k, n)
    mine = functions_of(source, [NPKCEE, "-w", "-fwrapv"])
    theirs = functions_of(source, ["clang-20", "-w", "-fwrapv", "-S", "-emit-llvm", "-O0", "-Xclang", "-disable-O0-optnone"])
    memory = z3.Array("memory", z3.BitVecSort(64), z3.BitVecSort(8))
    p, q = z3.BitVecs("p q", 64)
    # Any address, but not so near the end that the struct goes round, nor on the function's own stack.
    where = z3.And(z3.ULT(p, 1 << 47), z3.ULT(q, 1 << 47))
    bad = []
    for name, t, bools in cases:
        sound = [z3.ULE(z3.Select(memory, ir_terms.run(theirs, b, [p], memory).value), 1) for b in bools]
        args = [(p, WIDE[1])] + ([(argument("v", t), t)] if t else [])
        try:
            a, b = (ir_terms.run(m, name, in_registers(m, name, args), memory) for m in (mine, theirs))
            claim = z3.And(a.defined, z3.Select(a.memory, q) == z3.Select(b.memory, q))
            if a.value is not None:
                # A _Bool comes back in a register as 0 or 1: Clang says that of one bit, and npkcee of eight.
                x, y = (z3.ZeroExt(8 - v.size(), v) if v.size() < 8 else v for v in (a.value, b.value))
                claim = z3.And(claim, x == y)
            why = ask(claim, z3.And(where, b.defined, *sound), logic="QF_ABV")
        except ir_terms.Unknown as e:
            why = f"the proof doesn't know {e}"
        if why:
            bad.append(next(x for x in source.split("\n") if f" {name}(" in x) + " " + next(x for x in source.split("\n") if x.split("{")[0].split()[-1:] == ["S" + name[1:].split("m")[0]] and "(" not in x.split("{")[0].replace("((packed))", "")) + ": " + why)
    return len(cases), bad


# --- floating point ---------------------------------------------------------------------------------------------------

def floats_module():
    with tempfile.TemporaryDirectory() as tmp:
        for words in ([ROOT + "/.nitpick/build/npkc", ROOT + "/tests/tools/softfloat_proofs.npk", "-o", tmp + "/s.ll", "--extra-picky=no-wildx"], [OPT, "-O2", "-S", tmp + "/s.ll", "-o", tmp + "/o.ll"]):
            r = subprocess.run(words, capture_output=True, text=True, cwd=ROOT)
            if r.returncode:
                raise SystemExit("the functions to prove don't compile: " + (r.stdout + r.stderr)[:1000])
        with open(tmp + "/o.ll") as f:
            return ir_terms.Module(f.read())


def traps(run, here, args):
    run.trapped = z3.Or(run.trapped, here)


# What Nitpick's runtime does in these: nothing that the result depends on, and stopping.
RUNTIME = {"npk_chain_reset": lambda run, here, args: None, "npk_trap": traps}


def float_cases():
    """name -> (bits of each argument, what the result has to be, and when that's asked)."""
    F, D, near = z3.Float32(), z3.Float64(), z3.RNE()
    asf, asd = (lambda v: z3.fpBVToFP(v, F)), (lambda v: z3.fpBVToFP(v, D))

    def order(x, y):
        return z3.If(z3.Or(z3.fpIsNaN(x), z3.fpIsNaN(y)), z3.BitVecVal(3, 64), z3.If(z3.fpLT(x, y), z3.BitVecVal(0, 64), z3.If(z3.fpEQ(x, y), z3.BitVecVal(1, 64), z3.BitVecVal(2, 64))))
    always = lambda *a: z3.BoolVal(True)
    whole = lambda neg, v: z3.If(neg == 1, -z3.ZeroExt(64, v), z3.ZeroExt(64, v))
    return {
        "add32": ([32, 32], lambda r, a, b: asf(r) == z3.fpAdd(near, asf(a), asf(b)), always),
        "mul32": ([32, 32], lambda r, a, b: asf(r) == z3.fpMul(near, asf(a), asf(b)), always),
        "div32": ([32, 32], lambda r, a, b: asf(r) == z3.fpDiv(near, asf(a), asf(b)), always),
        "add64": ([64, 64], lambda r, a, b: asd(r) == z3.fpAdd(near, asd(a), asd(b)), always),
        "compare32": ([32, 32], lambda r, a, b: r == order(asf(a), asf(b)), always),
        "compare64": ([64, 64], lambda r, a, b: r == order(asd(a), asd(b)), always),
        "narrower": ([64], lambda r, a: asf(r) == z3.fpFPToFP(near, asd(a), F), always),
        "wider": ([32], lambda r, a: asd(r) == z3.fpFPToFP(near, asf(a), D), always),
        # There's no -0 among the whole numbers.
        "from_long": ([64, 8], lambda r, a, neg: asd(r) == z3.fpSignedToFP(near, whole(neg, a), D), lambda a, neg: z3.And(z3.ULE(neg, 1), a != 0)),
        "from_long32": ([64, 8], lambda r, a, neg: asf(r) == z3.fpSignedToFP(near, whole(neg, a), F), lambda a, neg: z3.And(z3.ULE(neg, 1), a != 0)),
        "to_long": ([64], lambda r, a: r == z3.fpToSBV(z3.RTZ(), asd(a), z3.BitVecSort(64)),
                    lambda a: z3.And(z3.fpLT(asd(a), z3.FPVal(2.0 ** 63, D)), z3.fpGEQ(asd(a), z3.FPVal(-2.0 ** 63, D)))),
        "there_and_back": ([64], lambda r, a: r == a, always),
        # An x87 number can be written in ways that no instruction makes, with the wrong first bit.
        "there_and_back80": ([128], lambda r, a: r == a, lambda a: z3.And(z3.ULT(a, 1 << 80), (z3.Extract(63, 63, a) == 1) == (z3.Extract(78, 64, a) != 0))),
    }


HARD = ("add32", "add64", "mul32", "div32")


def part_of_floats(k, n, hard=False):
    cases = sorted(x for x in float_cases().items() if (x[0] in HARD) == hard)[k::n]
    bad = []
    if cases:
        module = floats_module()
    for name, (sizes, claim, when) in cases:
        args = [z3.BitVec(f"a{i}", b) for i, b in enumerate(sizes)]
        try:
            got = ir_terms.run(module, "npk.softfloat_proofs." + name, args, known=RUNTIME)
            # A Nitpick function gives a value and an error's number, and these never fail.
            why = ask(z3.And(got.defined, z3.Not(got.trapped)), when(*args), 1200) or ask(claim(got.value[0], *args), when(*args), 1200, "QF_BVFP")
        except ir_terms.Unknown as e:
            why = f"the proof doesn't know {e}"
        if why:
            bad.append(f"{name}: {why}")
    return len(cases), bad


def part_of_hard(k, n):
    return part_of_floats(k, n, True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("what", nargs="*")
    p.add_argument("-j", type=int, default=os.cpu_count())
    a = p.parse_args()
    parts = {"operators": part_of_operators, "bits": part_of_bits, "floats": part_of_floats, "hard": part_of_hard}
    bad = 0
    with concurrent.futures.ProcessPoolExecutor(a.j) as pool:
        for name in a.what or [p for p in parts if p != "hard"]:
            pieces = 4 * a.j
            count, wrong = 0, []
            for n, b in pool.map(parts[name], range(pieces), [pieces] * pieces):
                count += n
                wrong += b
            for w in wrong[:20]:
                print(w)
            print(f"{name}: {count} questions, {count - len(wrong)} proved, {len(wrong)} not")
            bad += len(wrong)
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
