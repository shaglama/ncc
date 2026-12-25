#!/usr/bin/env python3
"""The `npkcee` command: which files it makes, what it says to make, and what it links.

The rules for make are compared with Clang's; the rest is what gcc and clang do.
"""
import os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPKCEE = ROOT + "/build/npkcee"
bad = []
count = 0
FILES = {
    "a.c": '#include <stdio.h>\n#include "b h.h"\n#include "sub/c.h"\n#include "sub/c.h"\nint other(void);\nint main(void) { return printf("%d\\n", X + other()) < 0; }\n',
    "b h.h": '#include "sub/c.h"\n#define X 1\n', "sub/c.h": "#pragma once\n", "o.c": "int other(void) { return 41; }\n",
    "lib.c": "int other(void) { return 6; }\n", "wrong.c": "int f(void) { return x; }\n",
    "start.S": "#define FORTY 41\n# this isn't a directive\n.globl other\nother: mov $FORTY, %eax\n ret\n.section .note.GNU-stack\n",
    "old.i": "int other(void) { return 3; }\n",
    "threads.c": "#include <pthread.h>\n#include <math.h>\n#include <stdio.h>\nstatic void *f(void *p) { *(double *)p = sqrt(*(double *)p); return p; }\n"
                 "int main(void) { pthread_t t; double d = 16; pthread_create(&t, 0, f, &d); pthread_join(t, 0); printf(\"%g\\n\", d); return 0; }\n"}


def run(folder, *words):
    r = subprocess.run(words, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr


def fresh():
    folder = tempfile.mkdtemp(prefix="npkcee-command-")
    os.mkdir(folder + "/sub")
    for name, text in FILES.items():
        with open(folder + "/" + name, "w") as f:
            f.write(text)
    return folder


def files_in(folder):
    return sorted(os.path.relpath(os.path.join(d, f), folder) for d, _, fs in os.walk(folder) for f in fs if os.path.relpath(os.path.join(d, f), folder) not in FILES)


def check(what, fine, more=""):
    global count
    count += 1
    if not fine:
        bad.append(f"{what}: {more}")


def rules(text):
    """The rules in it, as make sees them; of the system's headers only that there are some."""
    found = {}
    for line in text.replace("\\\n", " ").split("\n"):
        if ":" in line:
            target, rest = line.split(":", 1)
            words = [w for w in re.split(r"(?<!\\)\s+", rest) if w]
            own = [w for w in words if not w.startswith("/")]
            if not target.startswith("/"):
                found[target.strip()] = (own, len(own) != len(words))
    return found


# What it's made from: the same files with the same rules in them.
for options in ("-M", "-MM", "-MM -MP", "-M -MF x.d", "-MD -c", "-MMD -c", "-MMD -MP -c -o sub/a.o", "-MMD -MF z.d -MT foo -MQ a$b -c", "-MM -MT all", "-MMD -c -MT x.o -MT y.o", "-MD -S", "-MM -o list"):
    told = []
    for compiler in (NPKCEE, "clang-20"):
        folder = fresh()
        code, out, err = run(folder, compiler, *options.split(), "a.c")
        told.append((code, rules(out), {f: rules(open(folder + "/" + f).read()) if f.endswith(".d") or f == "list" else "" for f in files_in(folder)}))
        shutil.rmtree(folder)
    check(options, told[0] == told[1], f"\n  npkcee  {told[0]}\n  Clang   {told[1]}")

# What's made, what it's called, and what the program says.
MADE = [
    ("-c a.c o.c", 0, ["a.o", "o.o"], None), ("-S a.c", 0, ["a.s"], None), ("a.c o.c", 0, ["a.out"], "42"), ("a.c o.c -o p", 0, ["p"], "42"),
    ("-S -emit-llvm o.c", 0, ["o.ll"], None), ("-c -emit-llvm o.c", 0, ["o.bc"], None), ("-c a.c o.c -o x.o", 1, [], None), ("-c wrong.c o.c", 1, ["o.o"], None),
    ("a.c wrong.c", 1, [], None), ("a.c start.S -o p", 0, ["p"], "42"), ("a.c old.i -o p", 0, ["p"], "4"), ("nothing.c", 1, [], None), ("a.c", 1, [], None),
    ("-fsyntax-only a.c", 0, [], None), ("-fsyntax-only wrong.c", 1, [], None), ("-static a.c o.c -o p", 0, ["p"], "42"), ("-no-pie -O2 a.c o.c -o p", 0, ["p"], "42"),
    ("-pthread threads.c -lm -o p", 0, ["p"], "4"), ("-xc old.i a.c -o p", 0, ["p"], "4"), ("--what a.c", 1, [], None), ("-nostdinc -c a.c", 1, [], None),
]
if os.path.exists("/usr/lib/x86_64-linux-musl/crti.o"):
    MADE += [("--target=x86_64-linux-musl a.c o.c -o p", 0, ["p"], "42"), ("--target=x86_64-linux-musl -static -O2 threads.c -lm -o p", 0, ["p"], "4")]
for options, code, files, says in MADE:
    folder = fresh()
    got, out, err = run(folder, NPKCEE, *options.split())
    made = files_in(folder)
    check(options, bool(got) == bool(code) and made == files and (not got or err), f"status {got}, made {made}: {err[:200]}")
    if says is not None and made == files:
        got, out, err = run(folder, "./" + files[0])
        check(options + ", run", (got, out.strip()) == (0, says), f"{got} {out!r}")
    shutil.rmtree(folder)

# What -D gives a macro, and what each -std= and -f takes for granted.
SHOWN = [
    ("-DX", "X", "1"), ("-DX=", "X", ""), ("-DX=a=b", "X", "a=b"), ("-DX(y)=y+y", "X(3)", "3 +3"), ("-DX=1 -UX", "X", "X"), ("-std=c17", "??(", "["), ("-std=gnu17", "??(", "??("),
    ("-std=c23", "??(", "??("), ("-std=c99", "__STDC_VERSION__", "199901L"), ("-std=iso9899:199409", "__STDC_VERSION__", "199409L"), ("-std=c89", "__STDC_VERSION__", "__STDC_VERSION__"),
    ("-std=c23", "__STDC_VERSION__", "202311L"), ("-fPIC", "__PIC__ __pic__ __PIE__", "2 2 __PIE__"), ("-fPIE", "__PIC__ __PIE__", "2 2"),
    ("-fno-pic", "__PIC__ __PIE__", "__PIC__ __PIE__"), ("-fno-PIE", "__PIC__ __PIE__", "__PIC__ __PIE__"), ("-O2", "__OPTIMIZE__ __NO_INLINE__", "1 __NO_INLINE__"), ("-O0", "__OPTIMIZE__", "__OPTIMIZE__"),
]
folder = fresh()
for options, line, says in SHOWN:
    with open(folder + "/shown.c", "w") as f:
        f.write(line + "\n")
    code, out, err = run(folder, NPKCEE, "-E", "-P", *options.split(), "shown.c")
    check(f"{options}: {line}", code == 0 and out.strip() == says, f"{out!r} {err[:200]}")
shutil.rmtree(folder)

# A library, and a program that needs it.
folder = fresh()
for words in ([NPKCEE, "-shared", "-fPIC", "lib.c", "-o", "libother.so"], [NPKCEE, "a.c", "-L.", "-lother", "-Wl,-rpath," + folder, "-o", "p"]):
    code, out, err = run(folder, *words)
    check(" ".join(words[1:]), code == 0, err[:300])
check("a program with a library", run(folder, "./p")[1] == "7\n")
code, out, err = run(folder, NPKCEE, "-E", "-P", "b h.h", "a.c")
check("-E", code == 0 and "printf" in out and "#" not in out, err[:200])
with open(folder + "/s.S", "w") as f:
    f.write('.section .note.GNU-stack,"",@progbits\n a.b.c x..y 1.2 .5.e a.1\n#define M .foo\n#define N(x) -x+x 1.x x.x\n M.x -M N(+) N(-)\n')
code, out, err = run(folder, NPKCEE, "-E", "-P", "s.S")
theirs = run(folder, "clang-20", "-E", "-P", "s.S")[1]
check("-E of assembly", out.split() == theirs.split(), f"{out!r}, and Clang {theirs!r}")
# What -E writes has to be read as the same tokens again, whatever a macro has put beside what.
marks = "+ - & | < > = # / % : * ! ^ . , ; ( ) [ ] { } ~ ? ... -> ++ -- << >> <= >= == != && || += -= *= /= %= &= ^= |= <<= >>= ## <: :> <% %> %: 1 .5 a 0x1p 2e 'c' \"s\" L u8".split()
with open(folder + "/t.c", "w") as f:
    f.write("#define I(x) x\n#define N\n#define C(a, ...) a, ## __VA_ARGS__;a,__VA_ARGS__\nC(1,2) C( 1 , 2 ) C(1) C(1, )\n")
    f.write("".join(f"x I({a}){b} {a}N {b}\n" for a in marks for b in marks if a not in "()," and b not in "(),"))
code, out, err = run(folder, NPKCEE, "-E", "-P", "t.c")
with open(folder + "/t2.c", "w") as f:
    f.write(out)
tokens = [[l.split("\t")[0].replace("unknown", "hashhash") for l in run(folder, "clang-20", "-fsyntax-only", "-Xclang", "-dump-tokens", x)[2].split("\n") if "\t" in l] for x in ("t.c", "t2.c")]
check("-E of marks side by side", code == 0 and len(tokens[0]) > 5000 and tokens[0] == tokens[1], str([(x, y) for x, y in zip(*tokens) if x != y][:3]) + err[:200])
spaced = run(folder, NPKCEE, "-E", "-P", "t.c")[1].split("\n")[0].strip(), run(folder, "clang-20", "-E", "-P", "t.c")[1].split("\n")[0].strip()
check("the spaces of -E", spaced[0] == spaced[1], str(spaced))
# A file whose last line doesn't end, and a line longer than what's shown of it.
with open(folder + "/cut.h", "w") as f:
    f.write("int cut;\n#define CUT 3")
with open(folder + "/long.c", "w") as f:
    f.write('#include "cut.h"\nint x = CUT;' + " " * 200 + "int y = z;" + " " * 200)
code, out, err = run(folder, NPKCEE, "-c", "long.c")
lines = err.split("\n")
check("a long line", lines[0].startswith("long.c:2:221: error: ") and lines[1][lines[2].index("^")] == "z" and len(lines[1]) < 220 and len(lines) == 4, err[:900])
# A program from standard input, and the macros that -dM lists.
def typed(text, *words, cwd=folder):
    r = subprocess.run(words, cwd=cwd, input=text, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr


code, out, err = typed('#include "sub/c.h"\nint main(void) { return __LINE__ + 5; }\n', NPKCEE, "-x", "c", "-", "-o", "from-stdin")
check("-x c -", code == 0 and run(folder, "./from-stdin")[0] == 7, err[:200])
code, out, err = typed("int x = y;\n", NPKCEE, "-c", "-xc", "-", "-o", "no.o")
check("a mistake in -", code == 1 and err.startswith("<stdin>:1:9: error: ") and not os.path.exists(folder + "/no.o"), err[:200])
code, out, err = typed("int x;\n", NPKCEE, "-c", "-")
check("- alone", code == 2 and "-x c" in err, err[:200])
check("-MM -", typed('#include "b h.h"\n', NPKCEE, "-E", "-MM", "-")[1] == typed('#include "b h.h"\n', "clang-20", "-E", "-MM", "-")[1])
macros = """#define a(x, y...) #x y ## x  #y
#define b( x , ... ) __VA_OPT__( (x) , ) x+ +x ## __VA_ARGS__ ## 3 "a  b" /* c */ z
#define c() (1)
#define d -1
#define e
#define f(x) f (x)
#define f2(...) , ## __VA_ARGS__
#define g 1
#undef g
#define A B
"""
told = [sorted(line.rstrip() for line in typed(macros, c, "-E", "-dM", "-")[1].split("\n") if re.match(r"#define ([a-z]\d?|A)\b", line)) for c in (NPKCEE, "clang-20")]
check("-dM", told[0] == told[1] and len(told[0]) == 8, f"\n  npkcee  {told[0]}\n  Clang   {told[1]}")
check("-dM of nothing", "#define __x86_64__ 1\n" in typed("", NPKCEE, "-E", "-dM", "-")[1])
for limit, fine in (("999999999", True), ("1000000000", False), ("", False), ("1x", False), ("0", True)):
    code, out, err = run(folder, NPKCEE, "-c", "o.c", "-ferror-limit=" + limit)
    check("-ferror-limit=" + limit, (code == 0) == fine and (fine or "needs a number" in err), err[:200])
# Every word of a message, a note and where they're from.
for name, text in (("in.h", "int twice;\n"), ("say.h", '#include "in.h"\n#define TWO(x) twice x\nextern char TWO(;)\n'), ("say.c", 'int z;\n#include "say.h"\n')):
    open(folder + "/" + name, "w").write(text)
said = run(folder, NPKCEE, "-c", "say.c")[2]
want = """in a file included from say.c:2:
say.h:3:13: error: "twice" was a "int", and here it's a "char" [NPKCEE-TYP-043]
     3 | extern char TWO(;)
       |             ^
  in what the macro "TWO" stands for
in.h:1:5: note: it was first declared here
     1 | int twice;
       |     ^
"""
check("the words of a message", said == want, "\n" + said)
# How a type is spelled in a message: as Clang spells it, but for what's given here.
types = """int *|const char *const **|int (*)[3]|void (*)(int, char *, ...)|int (*(*)(void))[5]|unsigned long|anon|enum e|_Complex float|int (*)()|const volatile long double *
const int (*const *)[2][3]|struct no_way *|__int128|int *restrict *|_Bool|union u *|int (**)(struct s, float)|int (*)[]|void (*(*)(int))(void)|unsigned char *const *volatile *|const anon *
unsigned short (*(*(*)(int (*)(char)))[2])(long, ...)|signed char|unsigned __int128 *|long long|unsigned long long (*)(unsigned int)|union u|double *restrict volatile *""".replace("\n", "|").split("|")
with open(folder + "/types.c", "w") as f:
    f.write("struct s { int a; }; typedef struct { int z; } anon; enum e { Q }; union u { int x; };\nvoid f(void) {\nstruct s v; struct no_way *n;\n")
    f.write("".join(f"v = *({t} *)0;\n" if "(" not in t else f"v = ({t})0;\n" for t in types) + "}\n")
told = [re.findall(p, run(folder, *c, "-std=gnu17", "-ferror-limit=0", "-c", "types.c", "-o", "no.o")[2]) for c, p in (((NPKCEE,), r' from "(.*?)" to'), (("clang-20",), r"incompatible type '(.*?)'\n"))]
check("types in messages", len(told[0]) == len(types) and told[0] == told[1], str([x for x in zip(types, *told) if x[1] != x[2]]) + str([len(t) for t in told]))
# Which names other libraries can see, as Clang has it.
SEEN = """#pragma GCC visibility push(hidden)
int a = 1; int f(void) { return a; } extern int g(void); __attribute__((visibility("default"))) int shown = 2;
#pragma GCC visibility push(default)
int b = 1; void h(void) { g(); }
#pragma GCC visibility pop
static __attribute__((visibility("hidden"))) int s = 5; int *t = &s;
#pragma GCC visibility pop
int c = 3; __attribute__((visibility("protected"))) int p = 3; extern int e; int n(void) { return e; }
"""
for more in [], ["-fvisibility=hidden"], ["-fvisibility=default"]:
    told = []
    for compiler in NPKCEE, "clang-20":
        typed(SEEN, compiler, "-w", "-fPIC", *more, "-x", "c", "-c", "-", "-o", "seen.o")
        rows = [line.split() for line in run(folder, "readelf", "-sW", "seen.o")[1].splitlines()]
        told.append(sorted((r[7], r[5]) for r in rows if len(r) == 8 and r[4] == "GLOBAL"))
    check("who sees what " + " ".join(more), len(told[0]) >= 11 and told[0] == told[1], str(told))
# What npkcee can't do is refused, and not left out without a word.
for option in ("-m32", "-funsigned-char", "-fshort-enums", "-fexec-charset=latin1", "-mcmodel=large", "-fsanitize=address", "-fprofile-arcs", "-fpack-struct", "-ftrapv"):
    code, _, err = typed("int x;\n", NPKCEE, option, "-x", "c", "-c", "-", "-o", "no.o")
    check(option + " is refused", code != 0 and option in err and not os.path.exists(folder + "/no.o"), err)
for option in ("-fexec-charset=UTF-8", "-mcmodel=small", "-march=native", "-fstack-protector-strong", "-ffunction-sections", "-O9"):
    check(option + " is taken", typed("int x;\n", NPKCEE, option, "-x", "c", "-c", "-", "-o", "yes.o")[0] == 0)
TOP = "int f(int x) { volatile int a[4]; a[x] = 1; return a[0]; }\n"
check("-mno-red-zone", ["sub" in typed(TOP, NPKCEE, "-O2", *o, "-x", "c", "-S", "-", "-o", "-")[1] for o in ([], ["-mno-red-zone"])] == [False, True])
LIKELY = """int g(int);
int a(int x) { if (__builtin_expect_with_probability(x > 3, 1, 0.9)) return g(x); return g(-x) + 1; }
int b(int x) { if (__builtin_expect_with_probability(x > 3, 0, 1)) return g(x); return g(-x) + 1; }
int c(int x) { if (__builtin_expect(x > 3, 0)) return g(x); return g(-x) + 1; }
int d(int x) { switch (__builtin_expect_with_probability(x, 7, 0.75f)) { case 1: return g(2); case 7: return g(3); case 100: return g(4); } return x; }
"""
told = [[line.split(" = ")[1] for line in typed(LIKELY, k, "-O1", "-S", "-emit-llvm", "-x", "c", "-", "-o", "-")[1].splitlines() if '!"branch_weights"' in line] for k in (NPKCEE, "clang-20")]
check("how likely each way is", len(told[0]) == 4 and told[0] == told[1], str(told))
check("--version", run(folder, NPKCEE, "--version")[1].startswith("npkcee"))
check("-dumpmachine", run(folder, NPKCEE, "-dumpmachine")[1] == "x86_64-linux-gnu\n")
shutil.rmtree(folder)

for b in bad:
    print(b)
print(f"{count} checks of the command, {len(bad)} wrong")
sys.exit(len(bad) > 0)
