#!/usr/bin/env python3
"""Broken C must be refused, with the right message on the right line, and nothing else said.

    tests/errors.py [FILE.c...]         all of tests/errors, if none are named

`/* npkcee: OPTIONS */` at the top of a file gives options. A line's comment `//~ error TYP-101 warning PP-008` says what's to be said there; `TYP-*` is
any message of that part; `//~@2 ...` is about line 2. An error in npkcee's own header or in one
of the system's would be one that wasn't asked for. After an error npkcee goes on, so one file
holds many. With --clang, the lines on which Clang has nothing at all to say are listed.
"""
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    args = sys.argv[1:]
    clang = "--clang" in args
    files = [a for a in args if a != "--clang"] or sorted(glob.glob(ROOT + "/tests/errors/*.c"))
    bad = asked = 0
    for path in files:
        wanted = {}
        for i, line in enumerate(open(path), 1):
            m = re.search(r"//~(?:@(\d+))? (.*)", line)
            if m:
                kind = None
                for word in m.group(2).split():
                    if word in ("error", "warning"):
                        kind = word
                    else:
                        wanted.setdefault(int(m.group(1) or i), []).append((kind, word))
                        asked += 1
        own = re.match(r"/\* npkcee: (.*?) \*/", open(path).readline())
        options = own.group(1).split() if own else []
        r = subprocess.run([ROOT + "/build/npkcee"] + options + ["-ferror-limit=0", "-c", path, "-o", "/dev/null"], capture_output=True, text=True, timeout=60)
        got = {}
        for m in re.finditer(r"^(.*?):(\d+):\d+: (error|fatal error|warning): (.*) \[NPKCEE-(\w+-\d+)\]$", r.stderr, re.M):
            line = int(m[2]) if os.path.abspath(m[1]) == os.path.abspath(path) else 0
            got.setdefault(line, []).append((m[3].replace("fatal ", ""), m[5], m[4]))
        wrong = []
        if r.returncode != 1:
            wrong.append("exit %d and not 1" % r.returncode)
        for line in sorted(set(wanted) | set(got)):
            left = list(got.get(line, []))
            for kind, code in wanted.get(line, []):
                found = next((g for g in left if g[0] == kind and (g[1] == code or code.endswith("*") and g[1].startswith(code[:-1]))), None)
                if found:
                    left.remove(found)
                else:
                    wrong.append("%d: no %s %s" % (line, kind, code))
            wrong += ["%d: %s %s, which isn't asked for: %s" % (line, *g) for g in left]
        if clang:
            r = subprocess.run(["clang-20", "-std=gnu17"] + options + ["-pedantic", "-Wall", "-ferror-limit=0", "-fsyntax-only", path], capture_output=True, text=True)
            said = {int(m[1]) for m in re.finditer(r"^%s:(\d+):\d+: (?:fatal )?(?:error|warning)" % re.escape(path), r.stderr, re.M)}
            print("%s: Clang says nothing on lines %s" % (os.path.basename(path), sorted(set(wanted) - said)))
        if wrong:
            bad += 1
            print("%s:\n    %s" % (os.path.relpath(path, ROOT), "\n    ".join(wrong)))
    print("%d files with %d mistakes: %d files go wrong" % (len(files), asked, bad))
    sys.exit(1 if bad else 0)


main()
