#!/bin/bash
# Build real programs with ncc and run their own tests.
#
#     tests/projects.sh [NAME...]        qoi xxhash lz4 lua, or all of them
#
# scripts/suites.sh fetches them. Everything goes in build/projects.
set -u
cd "$(dirname "$0")/.."
N=$PWD/build/ncc
S=$PWD/build/suites
bad=0

# compile FOLDER OPTIONS... -- FILE...: each to an object of the same name, four at a time.
compile() {
    local to=$1; shift
    local options=()
    while [ "$1" != -- ]; do options+=("$1"); shift; done
    shift
    mkdir -p "$to"
    printf '%s\n' "$@" | xargs -P 4 -I{} sh -c 'f=$1; to=$2; shift 2; exec "$@" -c "$f" -o "$to/$(basename "$f" .c).o"' - {} "$to" "$N" -w "${options[@]}"
}

passes() {      # NAME WHAT COMMAND...
    local name=$1 what=$2; shift 2
    if "$@" > "$P/log" 2>&1 && grep -q "$what" "$P/log"; then echo "$name: passes"; else echo "$name: FAILS"; tail -5 "$P/log"; bad=1; fi
}

for project in "${@:-qoi xxhash lz4 lua}"; do for name in $project; do for O in -O0 -O2; do
    P=$PWD/build/projects/$name$O
    mkdir -p "$P"
    case $name in
    qoi)        # what's encoded comes back, and the bytes are Clang's
        "$N" -w $O -I$S/qoi tests/projects/qoi_there_and_back.c -o "$P/ncc" &&
        clang-20 -w -O2 -I$S/qoi tests/projects/qoi_there_and_back.c -o "$P/clang" &&
        passes "qoi $O" "^$("$P/clang")\$" "$P/ncc" ;;
    xxhash)
        "$N" -w $O -I$S/xxhash $S/xxhash/tests/sanity_test.c -o "$P/test" && passes "xxhash $O" "OK" "$P/test" ;;
    lz4)
        L=$S/lz4
        compile "$P" $O -I$L/lib -I$L/programs -I$L/tests -DXXH_NAMESPACE=LZ4_ -- $L/lib/*.c $L/tests/{fuzzer,frametest,loremOut}.c $L/programs/lorem.c &&
        "$N" "$P"/{fuzzer,lorem,loremOut,lz4,lz4hc,xxhash}.o -o "$P/fuzzer" &&
        "$N" "$P"/{frametest,lorem,loremOut,lz4,lz4hc,lz4frame,lz4file,xxhash}.o -o "$P/frametest" &&
        passes "lz4 blocks $O" "ratio with dict" "$P/fuzzer" -i100 -s1 &&
        passes "lz4 frames $O" "All tests completed" "$P/frametest" -i500 -s1 ;;
    lua)
        files=$(ls $S/lua/l*.c | grep -v "ltests\|onelua")
        compile "$P" $O -std=gnu99 -DLUA_USE_LINUX -DLUA_COMPAT_5_3 -- $files &&
        "$N" "$P"/l*.o -o "$P/lua" -Wl,-E -lm -ldl &&
        cp -r $S/lua/testes "$P/" &&
        passes "lua $O" "final OK" sh -c 'cd "$1/testes" && ulimit -s unlimited && exec ../lua -e"_U=true" all.lua' - "$P" ;;
    esac || { echo "$name $O: FAILS to build"; bad=1; }
done; done; done
exit $bad
