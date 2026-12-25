#!/usr/bin/env python3
"""Mistakes put into npkcee on purpose, one at a time, to see whether the tests notice.

    tests/planted.py [COUNT [SEED]] [-j N] [--in FILE] [--only FILE:LINE] [--log FILE]

Each one is a small change somewhere in src/: a `<` that becomes `<=`, a number that's one
more, an `&&` that's an `||`, a condition turned round, a step left out. npkcee is built with
it, and the tests run until one fails. A change that no test notices is printed: either the
tests have a gap, or the change makes no difference to anybody.
"""
import argparse, concurrent.futures, glob, os, queue, random, re, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# What isn't a mistake that a test could see: texts, limits, and what only measures.
SKIP_LINES = re.compile(r"^\s*(//|use |mod:|error:|#\[|pub fixed string|fixed string)|unbounded|exit EXIT|list_init")

SWAPS = [(" < ", " <= "), (" <= ", " < "), (" > ", " >= "), (" >= ", " > "), (" == ", " != "), (" != ", " == "), (" && ", " || "), (" || ", " && "),
         (" + ", " - "), (" - ", " + "), (" * ", " + "), (" / ", " * "), (" % ", " / "), (" & ", " | "), (" | ", " & "), ("true", "false"), ("false", "true"), ("if (", "if (!("),
         ("+= 1i64", "+= 2i64")]


def sites(path):
    """Every change that can be made in a file: (line, column, what's there, what goes in its place)."""
    found = []
    with open(path) as f:
        lines = f.read().split("\n")
    for n, line in enumerate(lines):
        if SKIP_LINES.search(line):
            continue
        code = line.split(" // ")[0]
        # Nothing inside a text.
        plain = re.sub(r"\"(\\.|[^\"\\])*\"|`[^`]*`", lambda m: "\0" * len(m[0]), code)
        for old, new in SWAPS:
            at = plain.find(old)
            while at >= 0:
                if old == "if (":
                    deep, k = 0, at + 3
                    while k < len(plain):
                        deep += {"(": 1, ")": -1}.get(plain[k], 0)
                        if deep == 0:
                            break
                        k += 1
                    if k < len(plain) and (at == 0 or not plain[at - 1].isalnum()):
                        found.append((n, at, code[at:k + 1], "if (!(" + code[at + 4:k + 1] + ")"))
                elif not (old in ("true", "false") and (plain[at - 1:at].isalnum() or plain[at - 1:at] == "_")) and "decreases" not in plain[:at]:
                    found.append((n, at, old, new))
                at = plain.find(old, at + 1)
        for m in re.finditer(r"(?<![\w.])(\d+)(i64|u8|u128)\b", plain):
            if "decreases" in plain[:m.start()]:
                continue
            found.append((n, m.start(), m[0], f"{int(m[1]) + 1}{m[2]}"))
        # A step left out: a call for what it does.
        m = re.match(r"\s*(drop [\w.]+\(.*\);)\s*$", plain)
        if m:
            found.append((n, m.start(1), code[m.start(1):m.end(1)], ";" if False else "{ }"))
    return found


TESTS = [
    ("its own programs", 60, "tests/programs.py -j 1 tests/run/*.c"),
    ("mistakes in C", 60, "tests/errors.py"),
    ("c-testsuite", 150, "tests/programs.py -j 1 build/suites/c-testsuite/tests/single-exec/*.c"),
    ("what variables hold", 60, "tests/data.py 40 -j 1"),
    ("floating constants", 120, "scripts/build.sh tests/tools/softfloat_bits.npk && tests/softfloat.py 2000"),
    ("structs and calls", 60, "tests/abi.py 60 -j 1"),
    ("alignment", 60, "tests/aligned.py 2000"),
    ("vectors", 60, "tests/vectors.py 1000"),
    ("macros", 60, "tests/random_pp.py 60"),
    ("SSE", 60, "tests/sse.py 2"),
    ("ways out", 60, "tests/leaving.py 100"),
    ("type texts", 60, "tests/type_texts.py 500"),
    ("long", 60, "tests/long.py 300"),
    ("operators", 60, "tests/precedence.py 500"),
    ("types", 60, "tests/type_pairs.py 2000"),
    ("random programs", 90, "tests/random_c.py 30 -j 1"),
    ("the debugger", 60, "tests/debug.py"),
    ("the command", 60, "tests/command.py"),
    ("chibicc", 200, "tests/projects.sh chibicc"),
    ("lua", 200, "tests/projects.sh lua"),
    ("GCC's torture tests", 400, "tests/torture.py -j 1 1/4"),
]


def make_room(tmp, k):
    """A copy of what the tests need, with nothing in it that another copy writes to."""
    room = f"{tmp}/{k}"
    os.makedirs(room + "/build")
    for d in ("src", "tests", "include", "scripts"):
        shutil.copytree(f"{ROOT}/{d}", f"{room}/{d}", ignore=shutil.ignore_patterns("__pycache__"))
    os.symlink(ROOT + "/.nitpick", room + "/.nitpick")
    os.symlink(ROOT + "/build/suites", room + "/build/suites")
    shutil.copy(ROOT + "/build/npkcee", room + "/build/npkcee")
    return room


def run(command, room, limit):
    p = subprocess.Popen(command, cwd=room, shell=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, executable="/bin/bash")
    try:
        out, _ = p.communicate(timeout=limit)
        return p.returncode, out.decode(errors="replace")
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, 9)
        p.communicate()
        return "too long", ""


def build(room):
    return run("ulimit -v 12000000; .nitpick/build/npkc src/npkcee_core.npk -o build/c.ll --extra-picky=no-wildx && llc-20 -O1 -filetype=obj -relocation-model=static build/c.ll -o build/c.o"
               " && ld.lld-20 -static -o build/npkcee_core build/c.o .nitpick/build/npkrt.o", room, 200)


def one(rooms, where):
    path, (n, at, old, new) = where
    room = rooms.get()
    name = f"{path}:{n + 1}"
    try:
        full = f"{room}/{path}"
        with open(full) as f:
            before = f.read()
        lines = before.split("\n")
        assert lines[n][at:at + len(old)] == old, (name, old)
        lines[n] = lines[n][:at] + new + lines[n][at + len(old):]
        with open(full, "w") as f:
            f.write("\n".join(lines))
        code, out = build(room)
        verdict, how = "survives", ""
        if code:
            verdict = "refused by Nitpick"
        else:
            for test, limit, command in TESTS:
                code, out = run("ulimit -v 40000000; " + command, room, limit)
                if code:
                    verdict, how = "noticed", test
                    break
        with open(full, "w") as f:
            f.write(before)
        for d in glob.glob(room + "/build/projects"):
            shutil.rmtree(d, ignore_errors=True)
        return verdict, how, name, old, new, lines[n].strip()
    finally:
        rooms.put(room)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("count", type=int, nargs="?", default=20)
    p.add_argument("seed", type=int, nargs="?", default=1)
    p.add_argument("-j", type=int, default=max(1, os.cpu_count() - 1))
    p.add_argument("--in", dest="only", default="")
    p.add_argument("--log")
    a = p.parse_args()
    everything = [(os.path.relpath(f, ROOT), s) for f in sorted(glob.glob(ROOT + "/src/**/*.npk", recursive=True)) if not f.endswith("src/npkcee.npk") and a.only in f for s in sites(f)]
    chosen = random.Random(a.seed).sample(everything, min(a.count, len(everything)))
    count = {}
    log = open(a.log, "a") if a.log else None
    tmp = tempfile.mkdtemp(prefix="npkcee-planted-")
    rooms = queue.Queue()
    for k in range(a.j):
        rooms.put(make_room(tmp, k))
    try:
        with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
            for done in concurrent.futures.as_completed([pool.submit(one, rooms, w) for w in chosen]):
                verdict, how, name, old, new, line = done.result()
                count[verdict] = count.get(verdict, 0) + 1
                text = f"{verdict}{' by ' + how if how else ''}: {name}: {old.strip()!r} -> {new.strip()!r}: {line[:160]}"
                if verdict == "survives":
                    print(text, flush=True)
                if log:
                    log.write(text + "\n")
                    log.flush()
    finally:
        shutil.rmtree(tmp)
    real = count.get("noticed", 0) + count.get("survives", 0)
    print(f"{len(chosen)} mistakes of {len(everything)} that could be made: " + ", ".join(f"{n} {v}" for v, n in sorted(count.items())) + (f"; the tests noticed {100 * count.get('noticed', 0) / real:.1f} % of those that built" if real else ""))


if __name__ == "__main__":
    main()
