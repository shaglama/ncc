#!/usr/bin/env python3
"""What a debugger sees of a program that npkcee compiled with -g.

    tests/debug.py

For each tests/debug/NAME.c, gdb runs NAME.gdb on the program from npkcee and on the one from
Clang, both at -O0. All that gdb says has to be the same, but for addresses and the
compiler's name. Then every program of tests/run and tests/debug is compiled with -g at
-O0 and -O2: LLVM's checker has to find nothing wrong with the DWARF.
"""
import concurrent.futures, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NPKCEE = os.path.join(HERE, "..", "build", "npkcee")


def run(words, **more):
    return subprocess.run(words, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=100, **more)


def talk(tmp, compiler, source, script):
    out = os.path.join(tmp, os.path.basename(compiler) + "-" + os.path.basename(source)[:-2])
    r = run([compiler, "-g", "-O0", "-w", source, "-o", out, "-lm"])
    if r.returncode:
        return "doesn't compile: " + r.stdout[:500]
    r = run(["gdb", "-batch", "-nx", "-x", script, out], stdin=subprocess.DEVNULL)
    t = re.sub(r"0x[0-9a-f]+", "0x", r.stdout).replace(out, "PROGRAM")
    t = re.sub(r"[^ ]*tests/debug/", "", t)             # Clang shortens some of the paths
    t = re.sub(r"(?m)^(Producer is|\[Inferior|Using host|Compilation directory|Run till).*$", r"\1", t)
    return t


def one_talk(tmp, name):
    source = os.path.join(HERE, "debug", name + ".c")
    script = os.path.join(HERE, "debug", name + ".gdb")
    mine, theirs = (talk(tmp, c, source, script) for c in (NPKCEE, "clang-20"))
    if "Error in sourced command file" in theirs or theirs.count("\n") < 5:
        return f"{name}: gdb's own script doesn't work: {theirs[-200:]}"
    if mine == theirs:
        return ""
    a, b = mine.split("\n"), theirs.split("\n")
    at = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    return f"{name}, line {at + 1} of what gdb says:\n    npkcee:   {a[at:at + 2]}\n    Clang: {b[at:at + 2]}"


def one_check(tmp, source, level):
    out = os.path.join(tmp, os.path.basename(source)[:-2] + level + ".o")
    with open(source) as f:
        options = re.findall(r"/\* npkcee: (.*?) \*/", f.readline())
    r = run([NPKCEE, "-g", level, "-w", "-c", source, "-o", out] + " ".join(options).split())
    if r.returncode:
        return f"{source} {level}: doesn't compile: {r.stdout[:300]}"
    r = run(["llvm-dwarfdump-20", "--verify", out])
    return "" if r.returncode == 0 else f"{source} {level}: {r.stdout[-400:]}"


def variables(out):
    """The functions of an object file, with the variables and parameters that a debugger hears of."""
    found, function = set(), ""
    for entry in run(["llvm-dwarfdump-20", "--debug-info", out]).stdout.split("\n\n"):
        tag = re.search(r"DW_TAG_(\w+)", entry)
        name = re.search(r'DW_AT_name\t\("(.*?)"\)', entry)
        if tag and name and tag[1] == "subprogram":
            function = name[1]
        elif tag and name and tag[1] in ("variable", "formal_parameter"):
            found.add(("" if re.search(r":   DW_TAG", entry) else function, name[1]))        # one that's in nothing has 3 spaces
    return found


def one_list(tmp, source):
    """With -O2 a variable can be gone, but not its name: Clang's list is no longer than npkcee's."""
    told = []
    for compiler in NPKCEE, "clang-20":
        out = os.path.join(tmp, os.path.basename(source)[:-2] + "." + os.path.basename(compiler) + ".names.o")
        if run([compiler, "-g", "-O2", "-w", "-c", source, "-o", out]).returncode:
            return ""                   # it needs options, or something that one of them doesn't have
        told.append(variables(out))
    lost = {x for x in told[1] - told[0] if x[0] and not x[0].startswith("__") and not x[1].startswith("__vla_expr")}       # those are from the compilers' own headers, and what stands outside of functions can be left out
    return f"{source}, -O2: gdb hears nothing of {sorted(lost)[:5]}" if lost else ""


def main():
    names = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, "debug")) if f.endswith(".gdb"))
    sources = [os.path.join(HERE, d, f) for d in ("run", "debug") for f in sorted(os.listdir(os.path.join(HERE, d))) if f.endswith(".c")]
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        jobs = [pool.submit(one_talk, tmp, n) for n in names]
        jobs += [pool.submit(one_check, tmp, s, l) for s in sources for l in ("-O0", "-O2")]
        jobs += [pool.submit(one_list, tmp, s) for s in sources]
        bad = [j.result() for j in jobs if j.result()]
    for b in bad:
        print(b)
    print(f"{len(names)} talks with gdb and {2 * len(sources)} files checked, {len(bad)} wrong")
    return bool(bad)


sys.exit(main())
