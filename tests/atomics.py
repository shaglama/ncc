#!/usr/bin/env python3
"""What npkcee promises about atomic work: the same steps, in the same order for other threads, as Clang's code.

    tests/atomics.py [-j N]

No program can show that a promise is too weak: this processor keeps more order than C asks for, and the
optimizer seldom uses what it may. So each kind of atomic work is compiled by both, and the lines of LLVM's
language that do it are compared: what's done, on how many bits, volatile or not, how it's aligned, and in
which order. npkcee may promise more than Clang where the standard leaves the meaning of a call open.
"""
import argparse, concurrent.futures, os, re, subprocess, sys

NPKCEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "npkcee")
ORDERS = ["__ATOMIC_" + x for x in ("RELAXED", "CONSUME", "ACQUIRE", "RELEASE", "ACQ_REL", "SEQ_CST")]
WORDS = r"atomicrmw|cmpxchg|fence|load atomic|store atomic|volatile|singlethread|monotonic|acquire|release|acq_rel|seq_cst|\ba\d+|\bi\d+\b|\badd|\bsub|\band\b|\bor\b|\bxor|\bnand|\bxchg|fadd"


def cases():
    for t in "char", "short", "unsigned", "long", "int *":
        d = f"{t} *p, *q, *r; volatile {t} *vp; {t} v; _Atomic({t}) a; volatile _Atomic({t}) va; _Bool b;"
        for o in ORDERS:
            if o[9:] not in ("RELEASE", "ACQ_REL"):         # no load has those, and no store the next ones
                yield d, f"v = __atomic_load_n(p, {o});"
                yield d, f"__atomic_load(vp, q, {o});"
            if o[9:] not in ("CONSUME", "ACQUIRE", "ACQ_REL"):
                yield d, f"__atomic_store_n(vp, v, {o});"
                yield d, f"__atomic_store(p, q, {o});"
            yield d, f"v = __atomic_exchange_n(p, v, {o});"
            yield d, f"__atomic_exchange(p, q, r, {o});"
            if "*" not in t:
                for f in "add", "sub", "and", "or", "xor", "nand":
                    yield d, f"v = __atomic_fetch_{f}(p, 3, {o});"
                    yield d, f"v = __atomic_{f}_fetch(vp, 3, {o});"
            for other in ORDERS:
                if other[9:] not in ("RELEASE", "ACQ_REL"):
                    yield d, f"b = __atomic_compare_exchange_n(p, q, v, 0, {o}, {other});"
                    yield d, f"b = __atomic_compare_exchange(vp, q, r, 1, {o}, {other});"
        for s in ("a = v;", "v = a;", "va = v;", "v = va;", "__sync_lock_release(p);", "v = __sync_val_compare_and_swap(p, v, v);", "b = __sync_bool_compare_and_swap(p, v, v);"):
            yield d, s
        if "*" not in t:
            for s in ("a += 3;", "v = a++;", "v = --a;", "a |= 5;", "v = a -= 1;", "a &= v;", "a ^= v;", "v = __sync_fetch_and_add(p, 1);", "v = __sync_sub_and_fetch(p, 1);", "v = __sync_fetch_and_nand(p, 1);"):
                yield d, s
    for o in ORDERS:
        yield "", f"__atomic_thread_fence({o});"
        yield "", f"__atomic_signal_fence({o});"
        yield "char *p; int v;", f"v = __atomic_test_and_set(p, {o});"
        if o[9:] not in ("CONSUME", "ACQUIRE", "ACQ_REL"):
            yield "char *p;", f"__atomic_clear(p, {o});"
    yield "", "__sync_synchronize();"
    for s in ("v = atomic_load(&a);", "atomic_store(&a, v);", "v = atomic_fetch_add_explicit(&a, 1, memory_order_release);", "v = atomic_compare_exchange_weak(&a, &v, w);",
              "v = atomic_compare_exchange_strong_explicit(&a, &v, w, memory_order_release, memory_order_relaxed);", "v = atomic_flag_test_and_set(&f);",
              "atomic_flag_clear_explicit(&f, memory_order_release);", "atomic_thread_fence(memory_order_acquire);", "atomic_signal_fence(memory_order_seq_cst);",
              "v = atomic_exchange_explicit(&a, w, memory_order_acq_rel);"):
        yield "#include <stdatomic.h>\natomic_int a; int v, w; atomic_flag f;", s


def steps(compiler, declared, statement):
    r = subprocess.run([compiler, "-w", "-O0", "-S", "-emit-llvm", "-x", "c", "-", "-o", "-"], input=f"{declared}\nvoid work(void) {{\n{statement}\n}}\n", capture_output=True, text=True, timeout=60)
    if r.returncode:
        return ["doesn't compile: " + r.stderr[:200]]
    found = []
    for line in r.stdout.splitlines():
        if re.search(r"\b(atomicrmw|cmpxchg|fence|load atomic|store atomic)\b", line):
            line = re.sub(r"[%@][\w.]+", "", line.split(", !")[0])
            found.append(" ".join(re.findall(WORDS, re.sub(r", align (\d+)", r" a\1", line))))
    return found


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-j", type=int, default=os.cpu_count())
    a = p.parse_args()
    all_of_them = list(cases())
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as pool:
        for (declared, statement), (mine, theirs) in zip(all_of_them, pool.map(lambda c: [steps(x, *c) for x in (NPKCEE, "clang-20")], all_of_them)):
            if mine != theirs or not mine and "RELAXED" not in statement:
                bad += 1
                print(f"{declared.splitlines()[0] if declared else ''} {statement}\n    npkcee: {mine}\n    Clang:  {theirs}")
    print(f"{len(all_of_them)} kinds of atomic work, {bad} promise something else than Clang's")
    return bad > 0


sys.exit(main())
