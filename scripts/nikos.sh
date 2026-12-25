#!/bin/bash
# Fetches NIKOS, a static analyser, and builds it in build/nikos. That takes about 20 minutes.
#
# On Ubuntu it wants: cmake g++ llvm-20-dev libgmp-dev libtbb-dev libedit-dev libzstd-dev
# libsqlite3-dev nlohmann-json3-dev and Boost's libboost-dev, -filesystem-, -thread- and
# -test-dev. Nothing is installed: `npkcee --nikos-verify` needs build/nikos/bin on the PATH.
set -eu
cd "$(dirname "$0")/.."
COMMIT=7014a1a71976349e7aad54a0c324dc41f3858630
N=$PWD/build/nikos
mkdir -p "$N/bin"
if [ ! -d "$N/src" ]; then
    git clone -q https://github.com/alternative-intelligence-cp/nikos.git "$N/src.new"
    git -C "$N/src.new" checkout -q $COMMIT
    mv "$N/src.new" "$N/src"
fi
cmake -S "$N/src" -B "$N/build" -DCMAKE_BUILD_TYPE=Release -DLLVM_CONFIG_EXECUTABLE=/usr/lib/llvm-20/bin/llvm-config > "$N/cmake.txt" 2>&1 || { tail -20 "$N/cmake.txt"; exit 1; }
make -C "$N/build" -j"${JOBS:-2}" ikos-pp ikos-analyzer ikos-import > "$N/make.txt" 2>&1 || { tail -20 "$N/make.txt"; exit 1; }
ln -sf "$N/build/frontend/llvm/ikos-pp" "$N/build/frontend/llvm/ikos-import" "$N/build/analyzer/ikos-analyzer" "$N/bin/"
# Its report is a Python program that wants a file which installing it would write.
rm -rf "$N/python"
cp -r "$N/src/analyzer/python" "$N/python"
python3 - "$N" <<'END'
import re, sys
n = sys.argv[1]
known = {"PACKAGE_VERSION": "nikos", "GIT_HEAD_DIRTY": "False", "HAS_APRON": "False", "CMAKE_INSTALL_PREFIX": n, "SRC_DIR": n + "/src"}
with open(n + "/python/ikos/settings.py.in") as f:
    text = f.read()
with open(n + "/python/ikos/settings.py", "w") as f:
    f.write(re.sub(r"@(\w+)@", lambda m: known.get(m[1], ""), text))
END
printf '#!/bin/sh\nPYTHONPATH="%s/python" exec python3 "%s/build/analyzer/script/ikos-report" "$@"\n' "$N" "$N" > "$N/bin/ikos-report"
chmod +x "$N/bin/ikos-report"
echo "NIKOS is in $N/bin"
