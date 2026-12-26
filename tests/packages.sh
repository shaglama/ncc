#!/bin/bash
# Build programs from Ubuntu's source packages with npkcee, and run their own tests.
#
#     tests/packages.sh [--with COMPILER] [-O0 | -O2] [NAME...]       those named, or all of them: some hours
#
# It needs Ubuntu, `deb-src` lines for apt, and what the programs are built with: autoconf,
# automake, bison, cmake and Perl. Nothing is installed: `apt-get source` puts the text in
# build/packages, and it stays there. With `--with gcc` you see which failures aren't
# npkcee's. tests/packages_known.txt has what's known of each.
set -u
cd "$(dirname "$0")/.."
ALL="bash busybox bzip2 coreutils curl dash diffutils e2fsprogs file findutils flac flex freetype giflib gmp grep gzip haproxy jq less libgcrypt20
     libjpeg-turbo libogg libsodium libunistring libvorbis libwebp libxml2 m4 mawk musl nettle nginx ocaml openssl opus patch perl
     php8.3 postgresql-16 rsync ruby3.2 sed strace tar tiff util-linux vim xz-utils zsh"
compiler=$PWD/build/npkcee O=-O2 names=
while [ $# -gt 0 ]; do
    case $1 in --with) compiler=$2; shift ;; -O*) O=$1 ;; *) names="$names $1" ;; esac
    shift
done
B=$PWD/build/packages
export LC_ALL=C.UTF-8 FORCE_UNSAFE_CONFIGURE=1 MAKEFLAGS=
bad=0

one() {
    local name=$1 P=$B/$1.${O#-}.$(basename "$compiler") goal=check wants= options=(--disable-nls --disable-dependency-tracking) make=(MAKEINFO=true)
    [ -d "$B/source/$name" ] || { mkdir -p "$B/source/$name" && (cd "$B/source/$name" && apt-get source "$name" > log 2>&1); }
    rm -rf "$P"; mkdir -p "$P"
    cp -r "$(ls -d "$B/source/$name"/*/ | head -1)" "$P/source" && cd "$P/source" || return 1
    find . -exec touch -h -d 2020-01-01 {} +                # so that nothing seems older than what it's made from
    printf '#!/bin/sh\nexec "%s" -w "$@" %s\n' "$compiler" "$O" > "$P/cc" && chmod +x "$P/cc"
    # One file of libgcrypt has to be built without optimizing, and it says so itself. The others get their -O2 from it.
    [ $name = libgcrypt20 ] && sed -i "s/ $O\$//" "$P/cc"
    export CC=$P/cc
    # Debian leaves some documentation out, which makefiles look for.
    case $name in
    gmp) mkdir -p doc; printf 'all check install clean:\n' > doc/Makefile.in; options+=(--disable-assembly --disable-shared) ;;
    curl) options=(--without-ssl --disable-shared); goal= ;;
    vim) options=(--with-features=huge --disable-gui --without-x); goal= ;;
    musl) options=(--prefix="$P/installed"); goal= ;;
    freetype) options=(--without-harfbuzz --without-bzip2 --without-png --without-zlib --without-brotli); goal= ;;
    postgresql-16) options=(--without-readline --without-icu --without-zlib) ;;
    ruby3.2) options=(--disable-install-doc --disable-yjit); goal=btest ;;
    bash) options=(--without-bash-malloc); goal=test ;;
    less|ocaml) goal= ;;
    strace) options=(--enable-mpers=no); goal= ;;
    zsh) options=(--with-tcsetpgrp) ;;
    php8.3) goal=test; export NO_INTERACTION=1 ;;
    esac
    # Some have no `configure` yet, and dash's doesn't know of what Debian added.
    [ -x configure ] && [ $name != dash ] || [ ! -f configure.ac ] || autoreconf -fi > "$P/reconfigured" 2>&1
    case $name in
    perl) ./Configure -des -Dcc="$CC" -Doptimize=$O -Dld="$CC"; goal=test_harness ;;
    openssl) ./Configure linux-x86_64 no-asm no-shared; goal=test ;;
    busybox) command make defconfig && sed -i 's/CONFIG_TC=y/# CONFIG_TC is not set/' .config; make+=(CC="$CC" HOSTCC=gcc SKIP_STRIP=y) ;;
    bzip2) make+=(CC="$CC"); goal=test ;;
    haproxy) make+=(TARGET=linux-glibc CC="$CC"); goal= ;;
    nginx) ./configure --with-cc="$CC" --without-http_rewrite_module --without-http_gzip_module --with-cc-opt=-w; goal= ;;
    libjpeg-turbo) cmake -DCMAKE_C_COMPILER="$CC" -DWITH_SIMD=0 -G"Unix Makefiles" .; goal=test ;;
    *) ./configure "${options[@]}" ;;
    esac > "$P/configured" 2>&1
    command make -j4 "${make[@]}" > "$P/made" 2>&1 || { echo "$name $O: FAILS to build"; return 1; }
    [ -z "$goal" ] && { echo "$name $O: builds"; return 0; }
    if [ $name = postgresql-16 ]; then      # its server doesn't run for root
        [ "$(id -u)" = 0 ] && { chown -R nobody "$P"; wants="setpriv --reuid=65534 --regid=65534 --clear-groups env HOME=/tmp"; }
        goal="-C src/test/regress check"
    fi
    if $wants make -k "${make[@]}" $goal > "$P/tested" 2>&1 < /dev/null; then echo "$name $O: passes"; else echo "$name $O: something FAILS in its tests: $P/tested"; return 1; fi
}

for name in ${names:-$ALL}; do (one "$name") || bad=1; done
exit $bad
