#!/bin/sh
# Fetch the test suites and programs that ncc is tried on, into build/suites. They're
# other people's, under their own licences, and none of them is part of ncc.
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
# GCC's, of which only the torture tests are wanted. (GPL: run here, and not copied.)
say gcc-tests
if [ ! -d $S/gcc-tests/.git ]; then
    git clone -q --depth 1 --filter=blob:none --sparse --branch releases/gcc-13.3.0 https://github.com/gcc-mirror/gcc $S/gcc-tests
    git -C $S/gcc-tests sparse-checkout set gcc/testsuite/gcc.c-torture
fi
[ "$(git -C $S/gcc-tests rev-parse HEAD)" = b71f1de6e9cf7181a288c0f39f9b1ef6580cf5c8 ] || die "gcc-tests isn't at GCC 13.3"
