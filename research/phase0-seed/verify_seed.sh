#!/bin/bash
# verify_seed.sh — Live End-to-End Verification of ncc Phase-0 Nitpick Seed Contracts
# Author: Gemini 4 Carbon (2026-12-24)

set -euo pipefail

SEED_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NPKC="${NPKC:-/home/spark/nitpick/build/npkc}"
NPKRT_OBJ="${NPKRT_OBJ:-/home/spark/nitpick/build/npkrt.o}"
OPT="${OPT:-/home/spark/.local/bin/opt}"
LLC="${LLC:-/home/spark/.local/bin/llc}"
LLD="${LLD:-/home/spark/.local/bin/ld.lld}"
IKOS="${IKOS:-/home/spark/.local/bin/ikos}"

WORK_DIR="${SEED_DIR}/.build_verify"
rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}/obl"

echo "[1/6] Compiling ncc_seed.npk with npkc --extra-picky=no-wildx --obligations..."
"${NPKC}" "${SEED_DIR}/src/ncc_seed.npk" \
  -o "${WORK_DIR}/ncc_seed.ll" \
  --obligations "${WORK_DIR}/obl" \
  --extra-picky=no-wildx \
  --reach "${WORK_DIR}/reach.txt"

echo "      Generated SMT-LIB2 obligation rows: $(wc -l < "${WORK_DIR}/obl/rows.txt") rows"

echo "[2/6] Building & running ncc_seed at -O0..."
"${LLC}" -O0 -filetype=obj -relocation-model=static "${WORK_DIR}/ncc_seed.ll" -o "${WORK_DIR}/ncc_seed.o0.o"
"${LLD}" -static -o "${WORK_DIR}/ncc_seed_o0" "${WORK_DIR}/ncc_seed.o0.o" "${NPKRT_OBJ}"
"${WORK_DIR}/ncc_seed_o0"

echo "[3/6] Building & running ncc_seed through opt -O2 + llc -O2..."
"${OPT}" -O2 -S "${WORK_DIR}/ncc_seed.ll" -o "${WORK_DIR}/ncc_seed.opt.ll"
"${LLC}" -O2 -filetype=obj -relocation-model=static "${WORK_DIR}/ncc_seed.opt.ll" -o "${WORK_DIR}/ncc_seed.o2.o"
"${LLD}" -static -o "${WORK_DIR}/ncc_seed_o2" "${WORK_DIR}/ncc_seed.o2.o" "${NPKRT_OBJ}"
"${WORK_DIR}/ncc_seed_o2"

echo "[4/6] Verifying byte-identical LLVM 20.1.8 C emission between -O0 and -O2 builds..."
"${WORK_DIR}/ncc_seed_o0" --emit-smoke-ret42 > "${WORK_DIR}/smoke_o0.ll"
"${WORK_DIR}/ncc_seed_o2" --emit-smoke-ret42 > "${WORK_DIR}/smoke_o2.ll"
cmp -s "${WORK_DIR}/smoke_o0.ll" "${WORK_DIR}/smoke_o2.ll"
echo "      Byte-identical IR emission confirmed ($(wc -c < "${WORK_DIR}/smoke_o0.ll") bytes)."

echo "[5/6] Assembling & linking emitted C module via opt + llc + ld.lld against host glibc CRT..."
CRTBEGIN="$(gcc -print-file-name=crtbeginS.o)"
CRTEND="$(gcc -print-file-name=crtendS.o)"
GCCDIR="$(dirname "${CRTBEGIN}")"

"${OPT}" -O2 -S "${WORK_DIR}/smoke_o0.ll" -o "${WORK_DIR}/smoke.opt.ll"
"${LLC}" -O2 -filetype=obj -relocation-model=pic "${WORK_DIR}/smoke.opt.ll" -o "${WORK_DIR}/smoke.o"
"${LLD}" --hash-style=gnu --eh-frame-hdr -m elf_x86_64 -pie \
  -dynamic-linker /lib64/ld-linux-x86-64.so.2 \
  -o "${WORK_DIR}/smoke_bin" \
  /usr/lib/x86_64-linux-gnu/Scrt1.o \
  /usr/lib/x86_64-linux-gnu/crti.o \
  "${CRTBEGIN}" \
  "${WORK_DIR}/smoke.o" \
  -L"${GCCDIR}" -L/usr/lib/x86_64-linux-gnu -L/lib/x86_64-linux-gnu \
  -lc -lgcc --as-needed -lgcc_s --no-as-needed \
  "${CRTEND}" \
  /usr/lib/x86_64-linux-gnu/crtn.o

set +e
"${WORK_DIR}/smoke_bin"
RC=$?
set -e
if [[ "${RC}" -ne 42 ]]; then
  echo "FAIL: expected smoke_bin exit code 42, got ${RC}" >&2
  exit 1
fi
echo "      Native ELF binary exited with expected code ${RC} == 42!"

if [[ -x "${IKOS}" ]]; then
  echo "[6/6] Running NIKOS static soundness verification on emitted LLVM 20.1.8 C IR..."
  export LD_LIBRARY_PATH="${HOME}/.local/sysroot/usr/lib/x86_64-linux-gnu:${HOME}/.local/apron/lib:${LD_LIBRARY_PATH:-}"
  "${IKOS}" "${WORK_DIR}/smoke_o0.ll" -o "${WORK_DIR}/smoke.db" > "${WORK_DIR}/ikos.log" 2>&1
  grep -q "The program is SAFE" "${WORK_DIR}/ikos.log"
  echo "      NIKOS verdict: The program is SAFE (0 warnings, 0 errors)."
else
  echo "[6/6] NIKOS binary not found at ${IKOS}; skipping optional static-analysis step."
fi

rm -rf "${WORK_DIR}"
echo "[PASS] ncc phase0-seed end-to-end verification succeeded!"
