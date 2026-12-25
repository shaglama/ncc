#!/bin/sh
# Fetch the test suites and programs that npkcee is tried on, into build/suites. They're
# other people's, under their own licences, and none of them is part of npkcee.
#
#     scripts/suites.sh           what scripts/test.sh needs
#     scripts/suites.sh --more    and the 18 other programs of `tests/projects.sh more` and `large`: 900 MB
set -eu
. "$(dirname "$0")/common.sh"
S=build/suites
one() { say "$3"; fetch_commit "https://github.com/$1.git" "$2" "$S/$3"; }
one c-testsuite/c-testsuite 5c7275656d751de0e68b2d340a95b5681858ed07 c-testsuite
one lua/lua 1ab3208a1fceb12fca8f24ba57d6e13c5bff15e3 lua
one lz4/lz4 ebb370ca83af193212df4dcbadcc5d87bc0de2f0 lz4
one Cyan4973/xxHash e626a72bc2321cd320e953a0ccf1584cad60f363 xxhash
one phoboslab/qoi ffb2d2cb74a1de60819b21b939f7209aa53e91c1 qoi
one sqlite/sqlite 8ed5e7365e6f12f427910188bbf6b254daad2ef6 sqlite
one rui314/chibicc 90d1f7f199cc55b13c7fdb5839d1409806633fdb chibicc
one ozkl/doomgeneric e257a09527062bfb986b6e5e0780839b6cbd5b71 doomgeneric
# The game's data that anybody may copy: Freedoom, taken out of Ubuntu's package and not installed.
if [ ! -f $S/freedoom/freedoom1.wad ]; then
    say freedoom
    mkdir -p $S/freedoom/package
    (cd $S/freedoom/package && apt-get download freedoom 2> /dev/null && dpkg-deb -x freedoom_*.deb . && mv usr/share/games/doom/freedoom1.wad usr/share/doc/freedoom/copyright ..) || say "freedoom can't be had here, so tests/doom.py won't run"
fi
# GCC's, of which only the ones in C are wanted. (GPL: run here, and not copied.)
say gcc-tests
if [ ! -d $S/gcc-tests/.git ]; then
    git clone -q --depth 1 --filter=blob:none --sparse --branch releases/gcc-13.3.0 https://github.com/gcc-mirror/gcc $S/gcc-tests
fi
git -C $S/gcc-tests sparse-checkout set gcc/testsuite/gcc.c-torture gcc/testsuite/gcc.dg/torture         # which has what is in gcc.dg itself too
[ "$(git -C $S/gcc-tests rev-parse HEAD)" = b71f1de6e9cf7181a288c0f39f9b1ef6580cf5c8 ] || die "gcc-tests isn't at GCC 13.3"
if [ "${1:-}" = --more ]; then
    one madler/zlib 3a4e51569cbdf19726935cd308e69d395d051935 zlib
    one facebook/zstd 9943ea1f2693dc150750b9b90ab728544431091d zstd
    one google/brotli eb91887887564007363be8e098a1809bae3967b0 brotli
    one DaveGamble/cJSON 6d9f2443ab071f86e5d9b43025a40929ec41c46c cjson
    one akheron/jansson f45949628af4dedf148f3d806407f44eb17d8872 jansson
    one libexpat/libexpat 434fc83850714c5d9b94dafd0cdb9b81d8a98ab0 expat
    one PCRE2Project/pcre2 4f51bb7a506f8e2c7b89cfe08a8c07c832f5ad50 pcre2
    one pnggroup/libpng cd08bc1a156bbea2a981977936c7405d985a06f6 libpng
    one libtom/libtommath 76f6321cda7a22f344aaa9d58977965f75f2de5f libtommath
    one bellard/quickjs 05ea3cca30c3219fa6fa279ddddad37bb1b6c40f quickjs
    one janet-lang/janet bbe5f8cb38ecb3959efe37f9026ac9b2e04b9f55 janet
    one wren-lang/wren 99d2f0b8fc2686134b32b18166e037639f7e9f2c wren
    one TinyCC/tinycc b7f9029d4683bb6081de7052bc5dbac2eb14c0bd tinycc
    one tcltk/tcl 9b23fd9d778ebdcea0487d9b5b63c5f62cd52347 tcl
    one redis/redis a69622cf98a9dc4a18629b7603360e4e1cab0ed8 redis
    one Mbed-TLS/mbedtls 107ea89daaefb9867ea9121002fbbdf926780e98 mbedtls
    one Mbed-TLS/mbedtls-framework 94599c0e3b5036e086446a51a3f79640f70f22f6 mbedtls-framework
    one python/cpython 2dc476bcb9142cd25d7e1d52392b73a3dcdf1756 cpython
    one git/git 92999a42db1c5f43f330e4f2bca4026b5b81576f git
fi
