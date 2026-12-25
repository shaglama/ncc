#!/bin/bash
# All of ncc's tests, or a shorter round of them.
#
#     scripts/test.sh            what every commit passes: a few minutes
#     scripts/test.sh --long     the real programs, more random ones and the whole of the torture tests too
#
# scripts/suites.sh fetches what isn't ncc's own, once.
set -u
cd "$(dirname "$0")/.."
long=no
[ "${1:-}" = --long ] && long=yes
[ -d build/suites ] || { echo "run scripts/suites.sh first"; exit 2; }
bad=0
step() {
    local name=$1; shift
    local from=$SECONDS
    echo "== $name"
    "$@" || { bad=1; echo "== $name FAILS"; }
    echo "   $((SECONDS - from)) s"
}
pick() { [ $long = yes ] && echo $2 || echo $1; }

step "build" scripts/build.sh src/ncc_core.npk &&
step "build the command" scripts/build.sh src/ncc.npk &&
step "build the number tests" scripts/build.sh tests/tools/softfloat_bits.npk || exit 1
step "ncc's own programs" tests/programs.py tests/run/*.c
step "the command" tests/command.py
step "mistakes in C" tests/errors.py
step "limits" tests/limits.py
step "damaged C" tests/malformed.py $(pick 1000 20000)
step "c-testsuite" tests/programs.py build/suites/c-testsuite/tests/single-exec/*.c
step "floating constants, against Clang" tests/softfloat.py $(pick 20000 1000000)
step "structs and calls, against Clang" tests/abi.py $(pick 200 10000)
step "structs and calls, against GCC" tests/abi.py $(pick 50 1000) 5000 --other gcc
step "sums with complex numbers, against Clang" tests/complex.py $(pick 2000 40000)
step "macros and #if, against Clang and GCC" tests/random_pp.py $(pick 100 1000)
step "types beside types, against Clang" tests/type_pairs.py $(pick 3000 40000)
step "SSE and SSE2, against Clang" tests/sse.py $(pick 4 30)
step "work with vectors, against Clang" tests/vectors.py $(pick 2000 40000)
step "how far things are promised to be aligned, against Clang" tests/aligned.py $(pick 2000 20000)
step "what gdb sees, against Clang" tests/debug.py
step "what variables hold, against Clang" tests/data.py $(pick 200 5000)
if python3 -c "import z3" 2> /dev/null; then step "proofs, for all values" tests/proofs.py $(pick operators "operators bits floats"); else echo "== no proofs without z3's Python package"; fi
step "random programs" tests/random_c.py $(pick 100 3000)
step "a compiler that builds itself" tests/bootstrap.sh
if [ $long = yes ]; then
    step "real programs" tests/projects.sh
    [ -e build/nikos/bin/ikos-analyzer ] && step "NIKOS on ncc's code" tests/nikos.py
    step "DOOM's pictures, against Clang" tests/doom.py
    step "programs by Csmith" tests/csmith.py 200
    step "GCC's torture tests" tests/torture.py
fi
[ $bad = 0 ] && echo "All of them pass." || echo "Something FAILS."
exit $bad
