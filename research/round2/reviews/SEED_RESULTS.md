# Phase-0 seed: measured on the workstation, 2026-12-24 15:44 EST

Compiler: Nitpick main 2165e9ad, npkc sha256/16 3bb3aa68c437f421 (LLVM 20.1.8: llc, opt, ld.lld). The seed is research/phase0-seed as published at ncc commit 4e5bd3c9. Its own verify_seed.sh (which names another machine's paths) was run by hand, step by step, with the same flags:
1. `npkc src/ncc_seed.npk -o ncc_seed.ll --obligations obl --extra-picky=no-wildx --reach reach.txt`: rc 0, no messages. ncc_seed.ll is 133825 bytes; obl/rows.txt has 107 rows.
2. llc -O0, ld.lld -static with npkrt.o: builds; runs rc 0.
3. opt -O2, llc -O2, the same link: builds; runs rc 0. The two runs' output is byte-equal: "ncc phase0-seed: all 6 frozen contract modules & SysV ABI self-tests PASSED".
4. `--emit-smoke-ret42` from both builds: byte-equal, 1167 bytes of LLVM IR.
5. That IR through opt -O2, llc -O2 -relocation-model=pic, linked as a PIE against glibc's CRT: the binary exits 42, as expected.
6. NOT RUN: the NIKOS (IKOS) step, and no verified build (--elide) of the seed.
