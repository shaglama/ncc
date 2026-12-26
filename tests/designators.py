#!/usr/bin/env python3
"""Random structs, unions and arrays that start with values for designators, against Clang and GCC.

    tests/designators.py [COUNT [SEED]]

Each program has six types, and for each a variable of the whole program and one on the stack, whose
bytes it shows. C17 6.7.9 says which value counts when there are two for a place, and that a union has
only the member that was named last. Programs with a value that there's no place for are left out, and
so is a difference that GCC and Clang have between them: padding, mostly.
"""
import concurrent.futures, os, random, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NPKCEE = ROOT + "/build/npkcee"


def program(seed):
    r = random.Random(seed)
    names = (f"m{i}" for i in range(10 ** 6))
    values = 0

    def made(depth):
        k = r.random()
        if depth == 0 or k < .35:
            return ["leaf", r.choice(["int", "char", "short", "long long", "unsigned char"])]
        if k < .5:
            return ["array", made(depth - 1), r.randint(1, 3)]
        members = []
        for _ in range(r.randint(1, 3)):
            m = made(depth - 1)
            members.append((None if m[0] in ("struct", "union") and r.random() < .3 else next(names), m))
        return [r.choice(["struct", "union", "union"]), members]

    def written(t, name):
        if t[0] == "leaf":
            return f"{t[1]} {name}"
        if t[0] == "array":
            return written(t[1], f"{name}[{t[2]}]")
        return f"{t[0]} {{ " + " ".join(written(m, n or "") + ";" for n, m in t[1]) + f" }} {name}"

    def way_in(t):
        """A designator, and what it goes to."""
        way = ""
        while t[0] != "leaf" and not (way and r.random() < .12):
            if t[0] == "array":
                way, t = way + f"[{r.randrange(t[2])}]", t[1]
                continue
            name, t = r.choice(t[1])
            while name is None:
                name, t = r.choice(t[1])
            way += "." + name
        return way, t

    def value(t):
        nonlocal values
        values += 1
        if t[0] == "leaf":
            return str(values % 120 + 1)
        inside = [t[1]] * t[2] if t[0] == "array" else [m for _, m in t[1]][:1 if t[0] == "union" else 9]
        return "{" + ", ".join(value(m) for m in inside[:r.randint(1, len(inside))]) + "}"

    out = ["int printf(const char *, ...);", 'static void show(const void *p, int n) { const unsigned char *c = p; for (int i = 0; i < n; i++) printf("%02x", c[i]); printf("\\n"); }']
    body = []
    for v in range(6):
        t = made(3)
        while t[0] == "leaf":
            t = made(3)
        given = []
        for _ in range(r.randint(1, 5)):
            way, to = way_in(t)
            given.append(f"{way} = {value(to)}")
            if r.random() < .08:
                given.append(value(["leaf"]))
        given = ", ".join(given)
        out += ["typedef " + written(t, f"T{v}") + ";", f"T{v} g{v} = {{ {given} }};"]
        body.append(f"    {{ T{v} a = {{ {given} }}; show(&a, sizeof a); show(&g{v}, sizeof a); }}")
    return "\n".join(out + ["int main(void) {"] + body + ["    return 0;", "}"]) + "\n"


def one(work):
    seed, folder = work
    path = f"{folder}/{seed}"
    with open(path + ".c", "w") as f:
        f.write(program(seed))
    if subprocess.run(["clang-20", "-Wno-everything", "-Werror=excess-initializers", "-fsyntax-only", path + ".c"], capture_output=True).returncode:
        return seed, None
    said = []
    for compiler in (NPKCEE, "clang-20", "gcc"):
        r = subprocess.run([compiler, "-w", path + ".c", "-o", path], capture_output=True, text=True)
        said.append(subprocess.run([path], capture_output=True, text=True).stdout.split("\n") if r.returncode == 0 else [r.stderr[:300]] * 13)
    wrong = [i for i in range(12) if said[0][i] not in (said[1][i], said[2][i])]
    return seed, [f"variable {i // 2}: npkcee {said[0][i]}, Clang {said[1][i]}, GCC {said[2][i]}" for i in wrong]


def main():
    count, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 200, int(sys.argv[2]) if len(sys.argv) > 2 else 1
    folder = tempfile.mkdtemp(prefix="npkcee-designators-")
    wrong = tried = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for s, found in pool.map(one, [(k, folder) for k in range(seed, seed + count)]):
            tried += found is not None
            if found:
                wrong += 1
                print(f"{s}: {found[0]}")
    shutil.rmtree(folder)
    print(f"{tried} programs with designators, {wrong} wrong")
    return wrong > 0 or tried == 0


sys.exit(main())
