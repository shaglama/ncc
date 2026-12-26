#!/usr/bin/env python3
"""The `npkcee` command: which files it makes, what it says to make, and what it links.

The rules for make are compared with Clang's; the rest is what gcc and clang do.
"""
import datetime, time, os, re, shutil, subprocess, sys, tempfile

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
with open(folder + "/fabs.c", "w") as f:
    f.write('#include <math.h>\n#include <stdio.h>\nint main(int c, char **v) { double d = -1.5 * c; float f = -2.5f * c; long double l = -3.5L * c; printf("%g %g %Lg\\n", fabs(d), fabsf(f), fabsl(l)); }\n')
code, out, err = run(folder, NPKCEE, "-O0", "fabs.c", "-o", "p")
check("fabs without -lm", code == 0 and run(folder, "./p")[1] == "1.5 2.5 3.5\n", err[:300])
code, out, err = run(folder, NPKCEE, "-E", "-P", "b h.h", "a.c")
check("-E", code == 0 and "printf" in out and "#" not in out, err[:200])
with open(folder + "/s.S", "w") as f:
    f.write('.section .note.GNU-stack,"",@progbits\n a.b.c x..y 1.2 .5.e a.1\n#define M .foo\n#define N(x) -x+x 1.x x.x\n M.x -M N(+) N(-)\n'
            '#define E(...) __VA_ARGS__\nE(.size a,\n   .-a;) x\ny E(1\n) z\n')
code, out, err = run(folder, NPKCEE, "-E", "-P", "s.S")
theirs = run(folder, "clang-20", "-E", "-P", "s.S")[1]
check("-E of assembly", out.split() == theirs.split(), f"{out!r}, and Clang {theirs!r}")
check("an argument on two lines, in assembly", " a, .-a; x\n" in out, f"{out!r}")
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
# When it is: now, or when $SOURCE_DATE_EPOCH says.
def dated(epoch):
    env = {k: v for k, v in os.environ.items() if k != "SOURCE_DATE_EPOCH"}
    if epoch is not None:
        env["SOURCE_DATE_EPOCH"] = str(epoch)
    out = subprocess.run([NPKCEE, "-E", "-P", "-"], input="__DATE__ __TIME__", cwd=folder, env=env, capture_output=True, text=True).stdout.replace('"', "")
    return datetime.datetime.strptime(out.strip(), "%b %d %Y %H:%M:%S").replace(tzinfo=datetime.timezone.utc).timestamp(), out


for epoch in 0, 951782399, 951782400, 951868800, 1735689599, 1735689600, 4107542399, 4107542400, 13574563199:
    check(f"the date at {epoch}", dated(epoch)[0] == epoch, dated(epoch)[1])
check("the date's room", dated(951868800)[1].startswith("Mar  1 2000 00:00:00"), dated(951868800)[1])
check("the date now", abs(dated(None)[0] - time.time()) < 60, dated(None)[1])
# -dD keeps the lines that make and forget macros where they were.
kept = [[re.sub(r"/\*.*?\*/|\s", "", line) for line in typed("int before;\n" + macros + "int A = g;\n#define f3(q) \\\n q\nint f3(z);\n", c, "-E", "-dD", "-P", "-")[1].split("\n") if re.match(r"int |#undef g|#define ([a-z]\d?|A)\b", line)] for c in (NPKCEE, "clang-20")]
check("-dD", kept[0] == kept[1] and len(kept[0]) == 14, f"\n  npkcee  {kept[0]}\n  Clang   {kept[1]}")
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
for option in ("-m32", "-fshort-enums", "-fexec-charset=latin1", "-mcmodel=large", "-fsanitize=address", "-fprofile-arcs", "-fpack-struct", "-ftrapv"):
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
# What makefiles and configure scripts ask, wherever it stands among the other options.
for words, wanted in ((["-w", "-dumpmachine", "-O2"], "x86_64-linux-gnu"), (["-O2", "-dumpversion"], "4.2.1"), (["-print-multiarch"], "x86_64-linux-gnu"), (["-print-multi-os-directory"], "../lib"),
                      (["-print-file-name=libc.a"], "/usr/lib/x86_64-linux-gnu/libc.a"), (["-print-file-name=nothing.a"], "nothing.a"), (["-print-prog-name=nothing"], "nothing"), (["-print-sysroot"], "")):
    check(" ".join(words), run(folder, NPKCEE, *words)[:2] == (0, wanted + "\n"), str(run(folder, NPKCEE, *words)))
check("-print-libgcc-file-name", os.path.exists(run(folder, NPKCEE, "-print-libgcc-file-name")[1].strip()))
check("-print-prog-name=ld", "LLD 20" in run(folder, run(folder, NPKCEE, "-print-prog-name=ld")[1].strip(), "--version")[1])
check("-print-anything", run(folder, NPKCEE, "-print-anything")[0] != 0)
check("-v and no file", (lambda r: r[0] == 0 and "Target: x86_64-linux-gnu" in r[2])(run(folder, NPKCEE, "-v")))


def put(name, text):
    os.makedirs(os.path.dirname(folder + "/" + name), exist_ok=True)
    with open(folder + "/" + name, "w") as f:
        f.write(text)


def says(what, wanted, *words):
    """That npkcee builds a program from these words, and what it prints. GCC has to agree."""
    for compiler in "gcc", NPKCEE:
        code, _, err = run(folder, compiler, *words, "-o", "said")
        got = run(folder, "./said")[1] if code == 0 else err
        check(f"{what} ({os.path.basename(compiler)})", code == 0 and got == wanted, got[:300])


# -include looks in the folder npkcee is started in first, and -imacros takes only the macros. `@file` has more options.
put("deep/er/first.h", "#define FIRST 6\n")
put("first.h", "#define FIRST 5\n")
put("only.h", "int nothing; int nothing(void);\n#define ONLY \"a b\"\n")
put("deep/er/u.c", """int printf(const char *, ...);
int main(void) { char c = (char)200; printf("%d %d %d %d\\n", c, FIRST, (int)sizeof ONLY, ("\\xff"[0] == 255) + ('\\xff' == 255) + (c == '\\xc8')
#if '\\377' > 0 && defined __CHAR_UNSIGNED__
+ 10
#endif
); return 0; }
""")
put("options", "-O2 -imacros only.h '-include' first.h\n -DNEVER=\"\\\"\" -funsigned-char")
says("-include, -imacros, @file, -funsigned-char", "200 5 4 13\n", "@options", "deep/er/u.c")
says("-fsigned-char", "-56 5 4 1\n", "-imacros", "only.h", "-include", "first.h", "-funsigned-char", "-fsigned-char", "deep/er/u.c")
# A folder that's named twice is looked in once, or #include_next would find the same file again.
put("one/z.h", "int one;\n#include_next <z.h>\n")
put("two/z.h", "int two;\n#include_next <z.h>\n")
put("three/z.h", "int three;\n")
for words in ["-Ione", "-Ione", "-Itwo", "-Ithree"], ["-Itwo", "-Ione", "-I./two/", "-Ithree"], ["-Itwo", "-I" + folder + "/two", "-Ione", "-isystem", "two", "-Ithree"], ["-Ione", "-isystem", "one", "-isystem", "one//", "-isystem", "three"]:
    told = [re.findall("int (\\w+);", typed("#include <z.h>\n", k, *words, "-E", "-P", "-x", "c", "-", "-o", "-")[1]) for k in (NPKCEE, "clang-20")]
    check("folders named twice " + " ".join(words), len(told[0]) > 1 and told[0] == told[1], str(told))
# Where the text is from: each file that's gone into, even if none of its text is written, and where it goes on after it.
def places(cc, *words):
    found = [m.groups()[:3] for m in re.finditer(r'^# (\d+) "(.*?)"( [12])?', run(folder, cc, "-E", *words)[1], re.M)]
    return [(name, line if which == " 2" else "", which) for line, name, which in found if which and not re.search("stdc-predef|features.h|lib/gcc|npkcee", name) and name[0] != "<"]


for name in ("a.c", "b h.h"):
    check(f"-E's lines for {name}", places(NPKCEE, name) == places("gcc", name) != [], str(list(zip(places(NPKCEE, name), places("gcc", name)))[:8]))
with open(folder + "/twice.c", "w") as f:
    f.write('#import "first.h"\n#import "first.h"\n#include "first.h"\nint x = 1\\u00c0;\n')
said = run(folder, NPKCEE, "-E", "-P", "twice.c")
check("#import", said[0] == 0 and said[1].count("before") <= 1 and "1\\u00c0" in said[1], said[2])
check("## in assembly", typed("#define T(n) .text.##n\nT(a)\n", NPKCEE, "-E", "-P", "-x", "assembler-with-cpp", "-")[1].strip() == ".text.a")
said = [typed("extern inline int f(void) { return 1; }\nint g(void) { return f(); }\nint f(void) { return 2; }\n", NPKCEE, *words, "-c", "-x", "c", "-", "-o", "g.o")[0] for words in (["-fgnu89-inline", "-std=gnu99"], ["-std=gnu99", "-fgnu89-inline"], ["-std=gnu99"])]
check("-fgnu89-inline", said == [0, 0, 1], str(said))
with open(folder + "/versions.c", "w") as f:
    f.write('__attribute__((symver("f@V_1"))) int old(void) { return 1; }\n__attribute__((__symver__("f@@V_2"))) int new(void) { return 2; }\n')
with open(folder + "/versions.map", "w") as f:
    f.write("V_1 { global: f; g; local: *; };\nV_2 { } V_1;\n")
said = run(folder, NPKCEE, "-shared", "-fPIC", "versions.c", "-Wl,--version-script=versions.map", "-o", "versions.so")
check("symver, and a version for what isn't there", said[0] == 0 and {"f@V_1", "f@@V_2"} <= set(run(folder, "nm", "-D", "versions.so")[1].split()), said[2])
# A function that's an error to call is one only if a call is left when the optimizer is done.
marked = 'void bad(void) __attribute__((error("no such size"))), meh(void) __attribute__((__warning__("rather not")));\nvoid f(int n) { if (sizeof n != %d) bad(); if (n) meh(); }\n'
said = [typed(marked % n, NPKCEE, *words, "-c", "-x", "c", "-", "-o", "marked.o") for n, *words in ((4, "-O2"), (4, "-O2", "-w"), (8, "-O2"), (4, "-O0"))]
check('error("...")', [x[0] for x in said] == [0, 0, 1, 0] and ["rather not" in x[2] for x in said] == [True, False, True, False] and "no such size" in said[2][2], str(said))
check("-E and a header", "#define FIRST 5\n" in run(folder, NPKCEE, "-E", "-dM", "first.h")[1] and run(folder, NPKCEE, "-c", "first.h")[0] != 0)
# Started by its name from here, whatever $PWD says.
os.symlink(NPKCEE + "_core", folder + "/npkcee_core"); shutil.copy(NPKCEE, folder + "/npkcee"); put("bare.c", "int bare;\n")
check("./npkcee", run(folder, "env", "PWD=/", "./npkcee", "-c", "bare.c")[0] == 0)
# GCC's long names.
put("long.c", "int printf(const char *, ...); int main(void) { return printf(\"%ld %d %d\\n\", __STDC_VERSION__, N, __OPTIMIZE__) < 0; }\n")
says("long names", "199901 4 1\n", "--std=gnu99", "--define-macro=N=4", "--optimize=2", "--include-directory=.", "--all-warnings", "--no-warnings", "--static", "long.c", "--debug")
check("--compile --output=", run(folder, NPKCEE, "--compile", "-DN=1", "--optimize", "long.c", "--output=long-out.o")[0] == 0 and os.path.exists(folder + "/long-out.o"))
check("--compiles", run(folder, NPKCEE, "--compiles", "long.c")[0] != 0)
check("-w --version", "npkcee" in run(folder, NPKCEE, "-w", "--version")[1])
# Ways to link, and what's for the linker.
put("g.c", "int g(void) { return 7; }\n")
put("m.c", "int printf(const char *, ...); int g(void);\nint main(void) { return printf(\"%d\\n\", g()) < 0; }\n")
for c in "g", "m":
    check(f"-c {c}.c", run(folder, NPKCEE, "-c", c + ".c")[0] == 0)
check("-r", run(folder, NPKCEE, "-r", "g.o", "m.o", "-o", "both.o")[0] == 0)
for words in ["-static-pie"], ["-static"], ["-static-libgcc", "-z", "now", "-u", "main"]:
    says("both, with " + " ".join(words), "7\n", *words, "both.o")
check("a static program that can be anywhere", run(folder, NPKCEE, "-static-pie", "both.o", "-o", "sp")[0] == 0 and "DYN" in run(folder, "readelf", "-h", "sp")[1] and "INTERP" not in run(folder, "readelf", "-l", "sp")[1])
# A library of the program's own goes before the system's of the same name.
check("a library called libm", run(folder, "ar", "rcs", "libm.a", "g.o")[0] == 0)
says("-L. -lm", "7\n", "m.o", "-L.", "-lm")
run(folder, NPKCEE, "-Wp,-MMD,rule.d,-DX=1", "-c", "g.c")
check("-Wp,-MMD,FILE", rules(open(folder + "/rule.d").read()).get("g.o") == (["g.c"], False))
# What makes a program harder to misuse: the same as in Clang's code, wherever Clang puts it.
HARD = """#include <string.h>
int g(char *); int f(int n) { char a[64]; g(a); return a[n & 63]; } int h(int x) { return x + 1; } int big(void) { char a[40000]; return g(a); }
int at_nothing(int *p) { int v = *p; return p ? v : 9; }
int (*fp)(int) = h; int nothing(const char *s) { return strlen("abc") + (s != 0); }
"""
for words in ["-fstack-protector"], ["-fstack-protector-strong"], ["-fstack-protector-all"], ["-fcf-protection"], ["-fcf-protection=branch"], ["-fcf-protection=none"], ["-fstack-clash-protection"], ["-fno-delete-null-pointer-checks"], \
        ["-fstack-protector-all", "-fno-stack-protector"], ["-fno-builtin-strlen"]:
    told = []
    for k in NPKCEE, "clang-20":
        text = typed(HARD, k, "-O2", "-fno-stack-protector", *words, "-x", "c", "-S", "-", "-o", "-")[1].replace(".addrsig_sym __stack_chk_fail", "")
        told.append([text.count(w) for w in ("endbr64", "__stack_chk_fail", "$4096", "testq", "strlen")])
    check("protection " + " ".join(words), told[0] == told[1], str(told))
# Signed numbers go round when they're asked to, whichever way that's said.
ROUND = "int f(int x) { return x + 1 > x; }\n"
for words, goes in (["-fwrapv"], True), (["-fno-strict-overflow"], True), (["-fwrapv", "-fno-wrapv"], False), ([], False):
    check("overflow " + " ".join(words), ("$1, %eax" not in typed(ROUND, NPKCEE, "-O2", *words, "-x", "c", "-S", "-", "-o", "-")[1]) == goes)
# At -O0 a few bytes are cleared with no call, and what isn't optimized is still quick.
few = "struct s { int a[9]; } g; void f(void) { struct s v = {{1}}; g = v; }\n"
check("a few bytes cleared", [typed(few.replace("9", n), NPKCEE, "-O0", "-x", "c", "-S", "-", "-o", "-")[1].count("memset") for n in ("9", "16", "17")] == [0, 0, 1])
sizes = [len(re.findall(r"\n\s+(?!\.)\w", typed("int f(int *a, int n) { int s = 0; for (int i = 0; i < n; i++) s += a[i] * 7; return s; }\n", NPKCEE, o, "-x", "c", "-S", "-", "-o", "-")[1])) for o in ("-O2", "-Os", "-Oz")]
check("-Os and -Oz are smaller", sizes[0] > sizes[1] >= sizes[2], str(sizes))
check("__OPTIMIZE_SIZE__", ["1" in typed("__OPTIMIZE_SIZE__\n", NPKCEE, o, "-E", "-P", "-x", "c", "-", "-o", "-")[1] for o in ("-O2", "-Os", "-Oz")] == [False, True, True])
# The C library's checks of lengths stop a program that writes past the end.
put("past.c", '#include <string.h>\n#include <stdlib.h>\nint main(int n, char **v) { char a[4]; strcpy(a, v[1]); return a[0] == 0; }\n')
check("_FORTIFY_SOURCE", run(folder, NPKCEE, "-O2", "-D_FORTIFY_SOURCE=2", "past.c", "-o", "past")[0] == 0 and [run(folder, "./past", w)[0] for w in ("abc", "abcdefgh")] == [0, -6])
shutil.rmtree(folder)

for b in bad:
    print(b)
print(f"{count} checks of the command, {len(bad)} wrong")
sys.exit(len(bad) > 0)
