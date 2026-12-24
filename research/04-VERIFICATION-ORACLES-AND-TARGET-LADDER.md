Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/04-VERIFICATION-ORACLES-AND-TARGET-LADDER.md`

# 04 — Incremental Test Methodology, Bidirectional Cross-ABI Link Oracle, UB-Filtered Fuzzing & Real-World C Trophy Ladder

This specification governs **Track H (`tests/micro/`, `tools/oracle/`, `tools/trophies/`)** and **Stage 5 Convergence (`WP-42`..`WP-47`)**.

## 1. Parallelized `chibicc`-Style Micro-Step Matrix (`tests/micro/`, `WP-42`)

`chibicc` and `slimcc` proved that C compilers converge fastest when every language micro-feature carries an immediate, self-checking assertion test starting from `int main(void) { return 42; }`. To adapt that methodology from a 1-person sequential git log to **8 concurrent multi-agent tracks**, `tests/micro/` partitions `320` standalone `.c` micro-tests into five monotonic capability milestones (`M0`..`M4`), while Stage-A mock ports (`src/testkit/mocks.npk`) let Tracks A–G unit-test each pass in isolation before Stage-B full-pipeline integration:

| Milestone | Test Slice (`tests/micro/`) | Count | Features Exercised | Stage-B Gate |
| :--- | :--- | :--- | :--- | :--- |
| **`M0`** | `m0_arith/*.c` | `40` | Integer literals (`dec`/`hex`/`0b`/`oct`/`'`), unary `+ - ~ !`, binary `+ - * / % << >> & ^ \/`, comparisons, precedence climbing. | `AT-19` |
| **`M1`** | `m1_cf_fn/*.c` | `60` | Local variables, nested scopes, `if`/`else`, `while`, `for`, `do`, `switch`/`case` + Duff's device, `goto`, recursion, `<= 6`-arg scalar calls. | `AT-16`, `AT-19` |
| **`M2`** | `m2_mem_agg/*.c` | `80` | Pointers, pointer diff (`sdiv exact`), arrays, string literals, `struct`/`union`, anonymous records, LSB bit-fields (including signed 1-bit `-1`), `typedef` shadowing, `sizeof`/`_Alignof`/`offsetof`, tentative globals, designated initializers. | `AT-10`..`AT-15` |
| **`M3`** | `m3_pp_abi/*.c` | `80` | Blue-paint macros (both Prosser bug regressions!), `#`/`##` placemarkers, `__VA_ARGS__`, `#include_next`, `#if` 64-bit math, `float`/`double`/`long double`, function pointers, `>6`-GP / `>8`-XMM calls, `sret`/`byval`, `stdarg.h` `va_arg`. | `AT-06`..`AT-08`, `AT-17`, `AT-18` |
| **`M4`** | `m4_c17_c23/*.c` | `60` | `_Generic`, `_Static_assert`, compound literals, `_Atomic` (`stdatomic.h`), `volatile`, `setjmp`/`longjmp`, C23 `bool`/`nullptr`/`typeof`/`typeof_unqual`/`constexpr`/`__VA_OPT__`/`#embed`/`<stdckdint.h>`. | `AT-20`, `AT-21`, `AT-23` |

## 2. Open-Source C Conformance Suites (`WP-44`, `AT-23`)

| Corpus | Scope & Size | License | Integration & Pinning Rule in `tools/oracle/` |
| :--- | :--- | :--- | :--- |
| **`c-testsuite`** | `220` single-file executable C89/C99/C11 tests (`00001.c`..`00220.c` with `.expected` stdout) | Permissive (`LICENSE` / `LICENSE-tests` in upstream repo) | Pin exact upstream git commit SHA (upstream warns test numbering can shift across commits). Mandatory **100% (`220/220`) pass gate** at both `ncc -O0` and `ncc -O2` (`AT-23`). |
| **`gcc.c-torture/execute`** | `~776+` standalone execution torture tests (vendored in `llvm-test-suite` `SingleSource/Regression/C/gcc-c-torture/execute`) | GPL-2.0+/GPL-3.0+ (external oracle only — **never** vendored into `ncc` Apache-2.0 repo!) | External download/cache script `tools/oracle/fetch_external_suites.sh` pulls into `.cache/corpora/` (gitignored) with an explicit `gcc_extensions.skip` list excluding GNU nested functions, computed `&&label` gotos, and `__builtin_apply`. Target `>= 98%` pass on ISO C17 subset. |
| **LLVM `SingleSource` Regression/Benchmarks** | Single-TU C regression & Shootout benchmarks | Apache-2.0 with LLVM-exception | Compares `ncc -O0` vs `ncc -O2` vs `clang-20 -O2` exit codes, stdout digests, and wall-clock runtime ratios. |

## 3. Bidirectional Cross-Compiler ABI Link Oracle (`tools/oracle/abi_cross_link.py`, `WP-43`, `AT-24`)

A C compiler can pass 100% of self-compiled tests while still violating the System V AMD64 psABI whenever it links against `glibc`, `musl`, or third-party `.so` libraries (because self-consistent wrong struct passing cancels out when the same compiler builds both caller and callee!).

### 3.1 Dual-Direction Link Matrix
For every deterministic PRNG seed `S ∈ [0 .. N)`:
1. Generate shared `abi_case_<S>.h` defining 3–6 randomized `struct`/`union` types mixing:
   - `bool`, `char`, `short`, `int`, `long`, `long long`, `__int128`, `float`, `double`, `long double` (`x86_fp80`)
   - Nested aggregates, `1..63`-bit signed/unsigned/`_Bool` bit-fields, zero-width `: 0` fields, `_Alignas(16|32)`, and `__attribute__((packed))`
   - `_Static_assert` invariants generated from reference `clang-20` layout dump (`sizeof`, `_Alignof`, `offsetof`).
2. Generate `caller_<S>.c` and `callee_<S>.c` testing:
   - Boundary parameter lists straddling the `6 GP` (`%rdi..%r9`) and `8 XMM` (`%xmm0..%xmm7`) exhaustion cutoffs (specifically testing atomic rollback where a `{ long, double }` parameter at `avail_gp == 0, avail_xmm == 3` spills to `byval` stack while a subsequent `double` argument still claims `%xmm5`!).
   - Return values across `1..8 B` (`INTEGER` / `SSE`), `9..16 B` (`{ i64, double }`, `{ <2 x float>, i64 }`), and `> 16 B` (`sret` hidden `%rdi` consuming 1 GP register!).
   - Variadic functions `(int tag, ...)` reading mixed structs, floats, and `align 16` `__int128` values via `va_arg(ap, T)`.
   - **Sentinel Guard Buffers**: Surround `sret` destination structs on the caller stack with `0xDEADBEEFCAFEBABE` canary words to catch 1-7 byte over-stores on 3B/5B/13B odd-sized struct coercions!
3. Compile, link, and execute **both cross-compiler directions**:
   - **Direction A**: `clang-20 -O2 -c caller.c` + `ncc -O2 -c callee.c` -> `ld.lld` -> run & assert FNV-1a state hash matches `clang-20 + clang-20`.
   - **Direction B**: `ncc -O2 -c caller.c` + `clang-20 -O2 -c callee.c` -> `ld.lld` -> run & assert FNV-1a state hash matches `clang-20 + clang-20`.
   - **Direction C**: Repeat against `gcc-12 -O2`.
4. **Automatic Delta-Debugging Shrinker**: On any mismatch, `abi_cross_link.py` bisects fields and parameters down to a minimal `< 25`-line reproducer and writes it to `tests/abi_regressions/seed_<S>_min.c`.

## 4. 4-Stage UB-Filtered Differential Fuzzing & Zero-ICE Fuzz Gate (`WP-44`, `AT-25`, `AT-28`)

### 4.1 CSmith & YARPGen Miscompilation Pipeline (`tools/oracle/csmith_diff.py`)
1. **Stage 1 — Generation**: Invoke `csmith --no-volatiles` (and volatile-enabled sweeps) or `yarpgen --std=c`.
2. **Stage 2 — Mandatory Undefined-Behavior Filter**:
   - Compile with `clang-20 -O0 -g -fsanitize=undefined,address -fno-sanitize-recover=all -Werror=uninitialized -Werror=return-type`.
   - Execute under a `2.0s` wall-clock timeout. Any compile warning, non-zero exit, timeout, or UBSan/ASan trap **discards the seed** so C undefined behavior never triggers false-positive diffs.
   - *(Secondary Soundness Filter)*: On surviving mismatch candidates, run `ncc --nikos-verify` (`ikos`) to rule out path-sensitive uninitialized/signed-overflow UB missed by single-input dynamic execution.
3. **Stage 3 — 3-Way Differential Execution**:
   - `clang-20 -O0` -> `(exit_ref, stdout_sha256_ref)`
   - `ncc -O0` -> `(exit_ncc0, stdout_sha256_ncc0)`
   - `ncc -O2` -> `(exit_ncc2, stdout_sha256_ncc2)`
   - Any divergence triggers automatic `cvise` / `creduce` minimization.

### 4.2 Adversarial Malformed-C Zero-ICE Fuzz Gate (`AT-28`)
Because `ncc-core` is written in Nitpick with `func:failsafe` exiting `3` on any unhandled runtime trap (`IntOverflow`, `OutOfBounds`, `DivByZero`, `LimitViolated`, `DecreasesViolated`, `CastRange`, `StackExhausted`), we turn C fuzzing into a **direct formal-verification stress test of Nitpick**:
- Mutate valid C files (bit flips, token deletions, 10,000-deep nested parentheses/macros, `18446744073709551615ULL * 999999999ULL` array bounds, `-9223372036854775808LL / -1LL` `#if` and `constexpr` expressions).
- **Hard Invariant (`AT-28`)**: Across `100,000` adversarial/malformed inputs, `ncc-core` must exit `0` or `1` ( enforcing explicit parser/macro recursion caps e.g. `MAX_PARSE_DEPTH = 512`, `MAX_INCLUDE_DEPTH = 200`, `MAX_MACRO_EXPANSION_STEPS = 1_000_000` with clean `NCC-*` errors) and achieve **`0` exit-code-`3` `failsafe` traps and `0` `WildLeak` reports!**

## 5. Symmetric 6-Rung Real-World C Trophy Ladder (`tools/trophies/`, `WP-45`)

| Rung & Target | Approx. LOC | License | Key C17 / System Features Required | Target libc | Exact Verification Command & Pass Metric | Primary Compiler / ABI Traps Tested |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Single-Header Libs (`qoi.h`, `xxHash`, `lz4.c`)** | `~0.6k`–`4.5k` LOC each | MIT (`qoi`), BSD-2-Clause (`xxhash`/`lz4` libs) | `<stdint.h>`, `<stdlib.h>`, `<string.h>`, `static inline`, `__builtin_bswap*`, compound literals, macro pasting | `musl` or `glibc` | `CC=ncc`: QOI PNG<->QOI round-trip bit-exact; `xxhsum` test vectors `0` diff; `lz4` unit & round-trip suite exit `0` (`AT-21`). | Unaligned `memcpy` idiom optimization, `static inline` dead-fn pruning, 64-bit unsigned shifts/rotates. |
| **2. `c-testsuite` + Freestanding Utils** | `220` single-TU tests (`~8k` LOC) | Permissive (`c-testsuite` license) | Full ISO C99/C11 core grammar, preprocessor hidesets, incomplete structs, bit-fields, function pointers | `freestanding` + `musl`/`glibc` | `tools/oracle/run_c_testsuite.py --cc ./build/ncc` -> **`220/220` (`100%`)** at `-O0` and `-O2` (`AT-23`). |Prosser hideset edge cases, `typedef` shadowing, bit-field integer promotions, tentative definitions. |
| **3. Lua 5.4 (`5.4.7+`)** | `~30,000` LOC pure ISO C | MIT | `<setjmp.h>` (`setjmp`/`longjmp`), `<math.h>`, `strtod`, `<stdarg.h>`, 100-case VM `switch`, unions, FP `NaN`/`-0.0` | `musl` or `glibc` (`-lm`) | `make CC=ncc MYCFLAGS="-O2"` -> `./lua -e"_U=true" all.lua` prints **`"final OK"`** with exit `0` (`AT-27`). | Missing `returns_twice` on `setjmp` clobbering locals at `-O2`; IEEE-754 `-0.0` / `NaN` `fcmp une` semantics. |
| **4. `musl` (`1.2.5`) & SQLite 3 (`sqlite3.c`)** | `musl`: `~85k` LOC; `sqlite3.c`: `~255k` LOC single TU | MIT (`musl`), Public Domain (`sqlite3.c`) | Massive single-TU arenas, progressive tentative array completion, `<pthread.h>`, `<fcntl.h>`, `<unistd.h>`, complex constant tables | `glibc` or `musl` (`-lpthread -ldl -lm`) | `ncc -O2 -c sqlite3.c` (`< 384 MiB` RSS, `< 5s` front-half) + `speedtest1` & integrity suite exit `0` (`AT-26`). | `SourceLoc` 32-bit overflow, $O(n^2)$ intern/macro/tentative-def scans, `__asm__("sym")` 64-bit file-offset redirects. |
| **5. Meta-Bootstrap Trophy (`chibicc` / `tcc` / C Prototype)** | `chibicc`: `~10k` LOC C11; `tcc`: `~45k` LOC C99 | MIT (`chibicc`), LGPL-2.1 (`tcc`), Apache-2.0 (`nitpick-prototype`) | SysV struct-by-value `<=16B` & `>16B`, `x86_fp80` `long double`, `va_list`, designated initializers, POSIX file/proc headers | `musl` or `glibc` | **`npkc` builds `ncc` -> `ncc` compiles `chibicc` (`stage1`) -> `stage1` compiles `chibicc` (`stage2`) -> `make test` passes 100% & `cmp stage1 stage2`** (`AT-29`)! | Any subtle SysV 2-register struct return mismatch or `x86_fp80` calling-convention bug surfaces immediately between stage1 & stage2! |
| **6. Visual Trophy: `doomgeneric` (Headless / SDL)** | `~45,000` LOC C | GPL-2.0 (external test target) | `__attribute__((packed))` WAD structs, signed `char` math, fixed-point 16.16 (`-fwrapv`), function-pointer state tables | `glibc` or `musl` | Build `doomgeneric` with `CC="ncc -O2 -fwrapv"` + headless 320x200 PPM dumper -> frame 120 SHA-256 matches `clang-20 -O2 -fwrapv`. | Packed struct unaligned loads, signed overflow `nsw` UB without `-fwrapv`, `enum` packing expectations. |
