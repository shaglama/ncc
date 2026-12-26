#!/bin/bash
# All of npkcee's tests, or a shorter round of them.
#
#     scripts/test.sh            what every commit passes: a few minutes
#     scripts/test.sh --long     the real programs, more random ones and the whole of the torture tests too
#
# scripts/suites.sh fetches what isn't npkcee's own, once.
set -u
cd "$(dirname "$0")/.."
long=no
[ "${1:-}" = --long ] && long=yes
[ -d build/suites ] || { echo "run scripts/suites.sh first"; exit 2; }
out=$(mktemp -d)
bad=0
steps=0
# Three at a time, and what each says is shown when it ends.
step() {
    while [ "$(jobs -rp | wc -l)" -ge 3 ]; do wait -n; done
    steps=$((steps + 1))
    alone "$@" &
}
alone() {
    local name=$1 said=$out/$steps; shift
    local from=$SECONDS
    { echo "== $name"; "$@" || { touch "$out/bad"; echo "== $name FAILS"; }; echo "   $((SECONDS - from)) s"; } > "$said" 2>&1
    cat "$said"
}
pick() { [ $long = yes ] && echo $2 || echo $1; }

alone "build" scripts/build.sh src/npkcee_core.npk
alone "build the command" scripts/build.sh src/npkcee.npk
alone "build the number tests" scripts/build.sh tests/tools/softfloat_bits.npk
[ -e "$out/bad" ] && { rm -r "$out"; exit 1; }
step "npkcee's own programs" tests/programs.py tests/run/*.c
step "the command" tests/command.py
step "mistakes in C" tests/errors.py
step "programs of one line, against Clang and GCC" tests/lines.py
step "the headers on this machine" tests/headers.py $(pick 1/40 1/1)
step "limits" tests/limits.py
step "damaged C" tests/malformed.py $(pick 1000 20000)
step "c-testsuite" tests/programs.py build/suites/c-testsuite/tests/single-exec/*.c
step "floating constants, against Clang" tests/softfloat.py $(pick 20000 1000000)
step "structs and calls, against Clang" tests/abi.py $(pick 200 10000)
step "structs and calls, against GCC" tests/abi.py $(pick 50 1000) 5000 --other gcc
step "bit-fields without a name in calls" tests/unnamed.py
step "sums with complex numbers, against Clang" tests/complex.py $(pick 2000 40000)
step "macros and #if, against Clang and GCC" tests/random_pp.py $(pick 100 1000)
step "types in messages, against Clang" tests/type_texts.py $(pick 1000 10000)
step "what GCC only compiles" tests/compiles.py $(pick 1/12 1/1)
step "what GCC takes and refuses" tests/diagnoses.py $(pick 1/25 1/1)
step "long programs that programs write" tests/long.py $(pick 3000 20000)
step "what atomic work promises, against Clang" tests/atomics.py
step "what accesses to memory promise" tests/accesses.py 500
step "what asm asks for" tests/asm_words.py 500
step "which names a file has" tests/linkage.py 200
step "which operator goes first, against Clang" tests/precedence.py $(pick 1000 5000)
step "types beside types, against Clang" tests/type_pairs.py $(pick 3000 40000)
step "every operator between every two types of number, against Clang" tests/number_pairs.py $(pick 1 6)
step "volatile things that nothing shows, against Clang and GCC" tests/unseen.py
step "rounding in four ways, against Clang" tests/number_pairs.py $(pick 2 20) 1 rounds
step "the values of bit-fields, against Clang" tests/bitfields.py
step "structs that are packed and aligned, against Clang and GCC" tests/layouts.py $(pick 400 10000)
step "MMX, SSE and AES, against Clang" tests/sse.py $(pick 4 30)
step "every way out of a block, against Clang and GCC" tests/leaving.py $(pick 150 1500)
step "work with vectors, against Clang" tests/vectors.py $(pick 2000 40000)
step "how far things are promised to be aligned, against Clang" tests/aligned.py $(pick 2000 20000)
step "what gdb sees, against Clang" tests/debug.py
step "what variables hold, against Clang" tests/data.py $(pick 200 5000)
if python3 -c "import z3" 2> /dev/null; then step "proofs, for all values" tests/proofs.py $(pick operators "operators bits floats"); else echo "== no proofs without z3's Python package"; fi
step "random programs" tests/random_c.py $(pick 100 3000)
step "random structs, unions and arrays, against Clang and GCC" tests/shapes.py $(pick 60 2000)
step "designators, against Clang and GCC" tests/designators.py $(pick 200 5000)
step "a compiler that builds itself" tests/bootstrap.sh
if [ $long = yes ]; then
    step "real programs" tests/projects.sh
    [ -e build/nikos/bin/ikos-analyzer ] && step "NIKOS on npkcee's code" tests/nikos.py
    step "DOOM's pictures, against Clang" tests/doom.py
    step "programs by Csmith" tests/csmith.py 200
    step "GCC's torture tests" tests/torture.py
fi
wait
[ -e "$out/bad" ] && bad=1
rm -r "$out"
[ $bad = 0 ] && echo "All of them pass." || echo "Something FAILS."
exit $bad
