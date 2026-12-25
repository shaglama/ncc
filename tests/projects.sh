#!/bin/bash
# Build real programs with npkcee and run their own tests.
#
#     tests/projects.sh [NAME...]        qoi xxhash lz4 lua chibicc sqlite, or all of these
#     tests/projects.sh more             zlib zstd brotli cjson jansson expat pcre2 libpng libtommath
#                                        quickjs janet wren tinycc tcl redis: half an hour
#     tests/projects.sh large            mbedtls cpython git: an hour
#
# scripts/suites.sh fetches them, and with --more the others. Everything goes in build/projects.
set -u
cd "$(dirname "$0")/.."
N=$PWD/build/npkcee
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

# with_cmake NAME WHAT OPTIONS... : builds what's in FOLDER as its CMakeLists.txt says, and runs its tests
with_cmake() {
    local folder=$1 what=$2; shift 2
    (cd "$P" && cmake -DCMAKE_C_COMPILER="$P/cc" -DCMAKE_BUILD_TYPE=Release "$@" "$folder" && make -j4) > "$P/log" 2>&1 &&
    passes "$name $O" "$what" sh -c 'cd "$1" && ctest -j2' - "$P"
}

# What a program's tests count on: signals that aren't ignored, and nothing in the environment.
alone_with_signals() {
    (cd "$1" && shift && exec python3 -c 'import os, signal, sys
for s in signal.SIGINT, signal.SIGHUP, signal.SIGQUIT: signal.signal(s, signal.SIG_DFL)
os.execvpe(sys.argv[1], sys.argv[1:], {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "LANG": "C.UTF-8"})' "$@")
}
NO="NO_CURL=1 NO_EXPAT=1 NO_GETTEXT=1 NO_TCLTK=1 NO_OPENSSL=1"           # what git can do without

copied() { rm -rf "$P/source" && cp -r $S/$name "$P/source"; }

one() {         # NAME -O0 or -O2
    local name=$1 O=$2 bad=0
    P=$PWD/build/projects/$name$O
    mkdir -p "$P"
    # A compiler for others' makefiles: the last -O is the one that counts.
    printf '#!/bin/sh\nexec "%s" -w "$@" %s\n' "$N" $O > "$P/cc" && chmod +x "$P/cc"
    case $name in
    qoi)        # what's encoded comes back, and the bytes are Clang's
        "$N" -w $O -I$S/qoi tests/projects/qoi_there_and_back.c -o "$P/npkcee" &&
        clang-20 -w -O2 -I$S/qoi tests/projects/qoi_there_and_back.c -o "$P/clang" &&
        passes "qoi $O" "^$("$P/clang")\$" "$P/npkcee" ;;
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
    chibicc)    # a C compiler: npkcee builds it, it builds itself, and both have to pass its tests
        cp -r $S/chibicc/. "$P/" &&
        passes "chibicc $O" "stage2/test/vla.exe" make -C "$P" -j4 CC="$N -w $O" test-all ;;
    sqlite)
        "$N" -w $O $with "$Q/sqlite3.c" "$Q/shell.c" -lm -o "$P/sqlite" &&
        passes "sqlite's answers $O" "the same" sh -c '"$1" < tests/projects/sqlite.sql | cmp - "$2" && echo the same' - "$P/sqlite" "$Q/clang.txt" &&
        "$N" -w $O $(sed -n 's/^  \(-DSQLITE_[A-Z0-9_=]*\).*/\1/p' $S/sqlite/main.mk | sort -u | grep -v 'DEBUG\|DEPRECATED') -I"$Q" -I$S/sqlite/ext/recover -I$S/sqlite/test \
            $S/sqlite/test/{fuzzcheck,ossfuzz,fuzzinvariants,vt02}.c $S/sqlite/ext/recover/{sqlite3recover,dbdata}.c $S/sqlite/ext/misc/{percentile,randomjson}.c \
            "$Q/sqlite3.c" -lm -lpthread -o "$P/fuzzcheck" &&
        passes "sqlite's fuzzcheck $O" "0 errors" "$P/fuzzcheck" $S/sqlite/test/fuzzdata{1,2,3,5}.db ;;
    zlib)
        copied && (cd "$P/source" && CC="$P/cc" ./configure --static && make -j4) > "$P/log" 2>&1 &&
        passes "zlib $O" "zlib test OK" make -C "$P/source" test ;;
    zstd)
        copied && make -C "$P/source/tests" -j4 CC="$P/cc" fuzzer zstreamtest > "$P/log" 2>&1 &&
        passes "zstd $O" "300 fuzzer tests completed\|tests completed" sh -c 'cd "$1/source/tests" && ./fuzzer -i300 -s1 && ./zstreamtest -i200 -s1 --newapi' - "$P" ;;
    brotli) with_cmake $S/brotli "100% tests passed" ;;
    jansson) with_cmake $S/jansson "100% tests passed" -DJANSSON_BUILD_DOCS=OFF ;;
    expat) with_cmake $S/expat/expat "100% tests passed" ;;
    pcre2) with_cmake $S/pcre2 "100% tests passed" -DPCRE2_SUPPORT_JIT=OFF -DPCRE2_BUILD_PCRE2_16=ON ;;
    libpng)     # on the zlib that npkcee makes too
        name=zlib copied && (cd "$P/source" && CC="$P/cc" ./configure --static && make -j4 libz.a && cd "$P" &&
            cmake -DCMAKE_C_COMPILER="$P/cc" -DZLIB_INCLUDE_DIR="$P/source" -DZLIB_LIBRARY="$P/source/libz.a" -DPNG_SHARED=OFF $S/libpng && make -j4) > "$P/log" 2>&1 &&
        "$P/cc" -I"$P" -I"$P/source" -I$S/libpng $S/libpng/contrib/libtests/pngvalid.c "$P/libpng.a" "$P/source/libz.a" -lm -o "$P/pngvalid" &&
        passes "libpng $O" "PASS: pngvalid" "$P/pngvalid" --standard ;;
    cjson)
        T=$S/cjson/tests
        for t in misc_tests parse_array parse_hex4 parse_number parse_object parse_string parse_value parse_with_opts print_array print_number print_object print_string print_value cjson_add; do
            "$P/cc" -I$S/cjson -I$T/unity/src -I$T/unity/examples $T/$t.c $T/unity/src/unity.c -lm -o "$P/$t" && (cd $T && "$P/$t") > "$P/$t.txt" || bad=1
        done
        passes "cJSON $O" "^14\$" sh -c 'grep -lx OK "$1"/*.txt | wc -l' - "$P" ;;
    libtommath)
        copied && make -C "$P/source" -j4 CC="$P/cc" test > "$P/log" 2>&1 && passes "LibTomMath $O" "FAIL: [0-9]*/0/0" sh -c 'cd "$1/source" && ./test' - "$P" ;;
    quickjs)
        copied && passes "QuickJS $O" "tests/test_intl.js" make -C "$P/source" -j4 CC="$P/cc" HOST_CC="$P/cc" CONFIG_LTO= test ;;
    janet)
        copied && make -C "$P/source" -j4 CC="$P/cc" HOSTCC="$P/cc" > "$P/log" 2>&1 &&
        passes "Janet $O" "Finished suite test/suite-vm.janet" make -C "$P/source" CC="$P/cc" HOSTCC="$P/cc" test ;;
    wren)
        copied && make -C "$P/source/projects/make" -j4 CC="$P/cc" config=release_64bit > "$P/log" 2>&1 &&
        passes "Wren $O" "tests passed" sh -c 'cd "$1/source" && python3 util/test.py' - "$P" ;;
    tinycc)     # another C compiler. (Its tcctest.c has an asm that LLVM's assembler can't do.)
        copied && (cd "$P/source" && ./configure --cc="$P/cc" && make -j4) > "$P/log" 2>&1 &&
        passes "TinyCC $O" "arg_align_test... success" sh -c 'cd "$1/source/tests" && make tests2-dir && make pp-dir && make vla_test-run && make abitest' - "$P" ;;
    tcl)
        copied && (cd "$P/source/unix" && CC="$P/cc" ./configure && make -j4 tclsh tcltest) > "$P/log" 2>&1 &&
        passes "Tcl $O" "Failed.0\$" env LANG=C.UTF-8 LD_LIBRARY_PATH="$P/source/unix" TCL_LIBRARY="$P/source/library" \
            sh -c 'cd "$1/source/unix" && ./tcltest ../tests/all.tcl -singleproc 0 -tmpdir "$1" -file "string*.test expr*.test list*.test dict.test format.test scan.test reg*.test proc*.test uplevel.test var.test"' - "$P" ;;
    mbedtls)
        copied && rm -rf "$P/source/framework" && cp -r $S/mbedtls-framework "$P/source/framework" && make -C "$P/source" -j4 CC="$P/cc" lib > "$P/log" 2>&1 &&
        passes "Mbed TLS $O" "^PASSED (130 suites, 26960 tests run)" make -C "$P/source" -j4 CC="$P/cc" check ;;
    cpython)    # Python 3.12, and all of its tests but for those that go out to the network, and test_socket, which
                # fails here with GCC's build too. LLVM's code at -O0 needs 14 KB for each call of Python's main loop,
                # Clang's as well, so some tests of deep recursion need more than the usual 8 MB of stack.
        copied && (cd "$P/source" && ./configure CC="$P/cc" && make -j4) > "$P/log" 2>&1 && grep -q "0 failed on import" "$P/log" &&
        passes "CPython $O" "^Result: SUCCESS" alone_with_signals "$P/source" sh -c 'ulimit -s 524288; exec ./python -m test -j3 --timeout 600 -x test_socket' ;;
    git)
        copied && make -C "$P/source" -j4 CC="$P/cc" $NO all > "$P/log" 2>&1 &&
        passes "git $O" "^failed *0\$" sh -c 'cd "$1/t" && make -j4 $2 test; make aggregate-results' - "$P/source" "$NO" ;;
    redis)      # Its tests are run by the Tcl that npkcee made.
        L=$PWD/build/projects/tcl$O/source
        [ -x "$L/unix/tclsh" ] || { echo "redis $O: needs tcl $O, which goes first"; return 1; }
        # The first step writes down how it's built, and would clean what's made before it.
        copied && (cd "$P/source" && make -C src CC="$P/cc" MALLOC=libc persist-settings; cd "$P/source" && make -C deps -j4 CC="$P/cc" CFLAGS="-DHDR_DISABLE_AVX2" hiredis linenoise lua hdr_histogram fpconv xxhash tre croaring &&
            make -C src -j4 CC="$P/cc" MALLOC=libc redis-server redis-cli redis-benchmark) > "$P/log" 2>&1 &&
        passes "Redis $O" "All tests passed without errors" env LD_LIBRARY_PATH="$L/unix" TCL_LIBRARY="$L/library" \
            sh -c 'cd "$1/source" && "$2" tests/test_helper.tcl --clients 2 --single unit/type/string --single unit/type/hash --single unit/type/list --single unit/sort --single unit/scripting' - "$P" "$L/unix/tclsh" ;;
    esac || { echo "$name $O: FAILS to build"; bad=1; }
    return $bad
}

[ "$*" = large ] && set -- mbedtls cpython git
[ "$*" = more ] && set -- zlib zstd brotli cjson jansson expat pcre2 libpng libtommath quickjs janet wren tinycc tcl redis
for name in ${@:-qoi xxhash lz4 lua chibicc sqlite}; do
    if [ $name = sqlite ]; then     # what both of its builds need
        Q=$PWD/build/projects/sqlite-source
        mkdir -p "$Q"
        if [ ! -f "$Q/shell.c" ]; then      # its one big file, which its own scripts put together
            (cd "$Q" && $S/sqlite/configure --disable-tcl && make sqlite3.c shell.c) > "$Q/log" 2>&1
        fi
        with="-DSQLITE_ENABLE_FTS5 -DSQLITE_ENABLE_RTREE -DSQLITE_ENABLE_MATH_FUNCTIONS -DSQLITE_ENABLE_DBSTAT_VTAB -DSQLITE_ENABLE_DESERIALIZE"
        [ -f "$Q/clang.txt" ] || { clang-20 -w -O1 $with "$Q/sqlite3.c" "$Q/shell.c" -lm -o "$Q/clang" && "$Q/clang" < tests/projects/sqlite.sql > "$Q/clang.txt"; }
    fi
    one $name -O0 & first=$!
    one $name -O2 || bad=1
    wait $first || bad=1
done
exit $bad
