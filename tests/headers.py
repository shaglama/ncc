#!/usr/bin/env python3
"""Every header on this machine that Clang can take has to be taken by npkcee too.

    tests/headers.py [PART]            PART k/n: only every n-th of them, from the k-th
"""
import concurrent.futures, os, subprocess, sys

NPKCEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "npkcee")
LEFT_OUT = "/c++", "/llvm", "/clang", "/bits", "/gnu", "/asm"          # another language's, or parts that say not to be included


def taken(compiler, header):
    text = f"#define _GNU_SOURCE 1\n#include <stdio.h>\n#include <stdint.h>\n#include <sys/types.h>\n#include <{header}>\n#include <{header}>\nint x;\n"
    r = subprocess.run([compiler, "-w", "-c", "-x", "c", "-", "-o", "/dev/null"], input=text, capture_output=True, text=True, errors="replace", timeout=100)
    return r.returncode == 0, next((line for line in r.stderr.splitlines() if "error" in line), r.stderr[:200])


def main():
    k, n = map(int, (sys.argv[1] if len(sys.argv) > 1 else "1/1").split("/"))
    headers = set()
    for root in "/usr/include", "/usr/include/x86_64-linux-gnu":
        for folder, _, files in os.walk(root):
            if not any(x in folder for x in LEFT_OUT):
                headers |= {os.path.relpath(f"{folder}/{f}", root) for f in files if f.endswith(".h")}
    headers = sorted(headers)[k - 1::n]
    good = bad = 0
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        for header, (mine, said) in zip(headers, pool.map(lambda h: taken(NPKCEE, h), headers)):
            good += mine
            if not mine and taken("clang-20", header)[0]:
                bad += 1
                print(f"{header}: {said}")
    print(f"{len(headers)} headers: {good} can be included, {bad} only by Clang")
    return bad > 0


sys.exit(main())
