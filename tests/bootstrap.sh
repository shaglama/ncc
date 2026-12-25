#!/bin/bash
# A compiler built by a compiler built by npkcee.
#
#     tests/bootstrap.sh
#
# npkcee builds chibicc, a small C compiler (S1). S1 builds chibicc (S2), and S2 builds it again (S3).
# Clang does the same start: R1, and R1 builds R2. Everything S1, S2 and R1 write must be the same,
# byte for byte: R1 catches a mistake of npkcee's that S1 would hand on to S2 and S3 alike.
set -eu
cd "$(dirname "$0")/.."
N=$PWD/build/npkcee
P=$PWD/build/projects/bootstrap
bad=0
for O in -O0 -O2; do
    mkdir -p "$P$O"
    cp -r build/suites/chibicc/. "$P$O/"
    (
        cd "$P$O"
        first() {       # NAME COMPILER...: chibicc by another compiler
            local to=$1; shift
            mkdir -p $to
            printf '%s\n' *.c | xargs -P 4 -I{} "$@" -std=c11 -w -fno-common -c {} -o $to/{}.o
            "$@" $to/*.o -o chibicc-$to
        }
        next() {        # NAME COMPILER: chibicc by a chibicc
            mkdir -p $1
            printf '%s\n' *.c | xargs -P 4 -I{} ./chibicc-$2 -c {} -o $1/{}.o
            "$N" $1/*.o -o chibicc-$1
        }
        first S1 "$N" $O
        first R1 clang-20 $O
        next S2 S1
        next R2 R1
        next S3 S2
        for f in *.c; do cmp S2/$f.o S3/$f.o; cmp S2/$f.o R2/$f.o; done
        cmp chibicc-S2 chibicc-S3
        echo "chibicc $O: S2, S3 and R2 are the same, $(ls S2/*.o | wc -l) files, $(cat S2/*.o | wc -c) bytes"
    ) || { echo "chibicc $O: FAILS"; bad=1; }
done
exit $bad
