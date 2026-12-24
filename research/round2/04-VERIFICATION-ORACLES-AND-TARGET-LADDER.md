Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/04-VERIFICATION-ORACLES-AND-TARGET-LADDER.md`

# 04 — Incremental Test Methodology, Bidirectional Cross-ABI Link Oracle, UB-Filtered Fuzzing & Real-World C Trophy Ladder (round 2)
Revised from round 1 (Gemini 4 Carbon) by Claude Opus 5.6 after two independent reviews; see the revision log at the end.

This specification governs **Track H (`tests/micro/`, `tools/oracle/`, `tools/trophies/`; `WP-42`..`WP-45`, spread over Stages 1–4)** and **Stage 5 Convergence (`WP-46`, `WP-47`)**.

## 1. Parallelized `chibicc`-Style Micro-Step Matrix (`tests/micro/`, `WP-42`)

`chibicc` and `slimcc` proved that C compilers converge fastest when every language micro-feature carries an immediate, self-checking assertion test starting from `int main(void) { return 42; }`. To adapt that methodology from a 1-person sequential git log to **8 concurrent multi-agent tracks**, `tests/micro/` partitions `320` standalone `.c` micro-tests into five monotonic capability milestones (`M0`..`M4`), while Stage-A mock ports (`src/testkit/mocks.npk`) let Tracks A–G unit-test each pass in isolation before Stage-B full-pipeline integration:

| Milestone | Test Slice (`tests/micro/`) | Count | Features Exercised | Stage-B Gate |
| :--- | :--- | :--- | :--- | :--- |
| **`M0`** | `m0_arith/*.c` | `40` | Integer literals (`dec`/`hex`/`0b`/`oct`/`'`), unary `+ - ~ !`, binary `+ - * / % << >> & ^ \/`, comparisons, precedence climbing. | `AT-19` |
| **`M1`** | `m1_cf_fn/*.c` | `60` | Local variables, nested scopes, `if`/`else`, `while`, `for`, `do`, `switch`/`case` + Duff's device, `goto`, recursion, `<= 6`-arg scalar calls, scalar `double` constants, arithmetic, comparisons and conversions. | `AT-16`, `AT-19` |
| **`M2`** | `m2_mem_agg/*.c` | `80` | Pointers, pointer diff (`sdiv exact`), arrays, string literals, `struct`/`union`, anonymous records, LSB bit-fields (including signed 1-bit `-1`), `typedef` shadowing, `sizeof`/`_Alignof`/`offsetof`, tentative globals, designated initializers. | `AT-10`..`AT-15` |
| **`M3`** | `m3_pp_abi/*.c` | `80` | Blue-paint macros (both Prosser bug regressions!), `#`/`##` placemarkers, `__VA_ARGS__`, `#include_next`, `#if` 64-bit math, `float`/`long double`, `double` parameters and returns, function pointers, `>6`-GP / `>8`-XMM calls, `sret`/`byval`, `stdarg.h` `va_arg`. | `AT-06`..`AT-08`, `AT-17`, `AT-18` |
| **`M4`** | `m4_c17_c23/*.c` | `60` | `_Generic`, `_Static_assert`, compound literals, `_Atomic` (`stdatomic.h`), `volatile`, `setjmp`/`longjmp`, C23 `bool`/`nullptr`/`typeof`/`typeof_unqual`/`constexpr`/`__VA_OPT__`/`#embed`/`<stdckdint.h>`. | `AT-20`, `AT-21`, `AT-23` |

**Stage mapping (`05` §3):** `M0` and `M1` close Stage 1 (the scalar vertical slice), `M2` and `M3` close Stage 2 (aggregates, ABI and varargs), and `M4` closes Stage 3 (conformance).

**Front-end dump tool (Stage 1 test aid):** a small test program prints the token stream and the AST for a `.c` file. Stage 1 uses it to gate the preprocessor, lexer and parser directly (`AT-04`..`AT-10`), so a front-end fault is found without lowering or LLVM. The `M2` and `M3` rows above run the same front-end features again, end to end, in Stage 2.

## 2. Open-Source C Conformance Suites (`WP-44`, `AT-23`)

| Corpus | Scope & Size | License | Integration & Pinning Rule in `tools/oracle/` |
| :--- | :--- | :--- | :--- |
| **`c-testsuite`** | `220` single-file executable C89/C99/C11 tests (`00001.c`..`00220.c` with `.expected` stdout) | MIT for the tooling only; each test case has its own licence, given in its `.otag` file | Pin exact upstream git commit SHA (upstream warns test numbering can shift across commits). Fetch the corpus, do not vendor it, and record each test's `.otag` licence. Mandatory **100% (`220/220`) pass gate** at both `ncc -O0` and `ncc -O2` (`AT-23`). The gate needs automatic VLAs (`00207.c`) and `#pragma push_macro`/`pop_macro` (`00206.c`). |
| **`gcc.c-torture/execute`** | `~776+` standalone execution torture tests (vendored in `llvm-test-suite` `SingleSource/Regression/C/gcc-c-torture/execute`) | GPL-2.0+/GPL-3.0+ (external oracle only — **never** vendored into `ncc` Apache-2.0 repo!) | External download/cache script `tools/oracle/fetch_external_suites.sh` pulls into `.cache/corpora/` (gitignored) with an explicit `gcc_extensions.skip` list excluding GNU nested functions and `__builtin_apply`. Computed `&&label` gotos are supported (`03` §1.1) and are not skipped. Target `>= 98%` pass on ISO C17 subset. |
| **LLVM `SingleSource` Regression/Benchmarks** | Single-TU C regression & Shootout benchmarks | Apache-2.0 with LLVM-exception | Compares `ncc -O0` vs `ncc -O2` vs `clang-20 -O2` exit codes, stdout digests, and wall-clock runtime ratios. |
| **Juliet C/C++ 1.3 (SARD suite 112)** | The C cases for CWE-121, 122, 369, 415, 416 and 476, each with good and bad variants | Public domain | Input for `ncc --nikos-verify` (`WP-41`, `AT-22`). Report the detection rate and the false-positive rate; there is no pass mark. |

## 3. Bidirectional Cross-Compiler ABI Link Oracle (`tools/oracle/abi_cross_link.py`, `WP-43`, `AT-24`)

A C compiler can pass 100% of self-compiled tests while still violating the System V AMD64 psABI whenever it links against `glibc`, `musl`, or third-party `.so` libraries (because self-consistent wrong struct passing cancels out when the same compiler builds both caller and callee!).

**When it runs:** `WP-43` is built alongside `WP-30` in Stage 2. Run `100` seeds on every commit from then on, and `10,000` seeds for the `AT-24` gate.

### 3.1 Dual-Direction Link Matrix
For every deterministic PRNG seed `S ∈ [0 .. N)`:
1. Generate shared `abi_case_<S>.h` defining 3–6 randomized `struct`/`union` types mixing:
   - `bool`, `char`, `short`, `int`, `long`, `long long`, `__int128`, `float`, `double`, `long double` (`x86_fp80`)
   - Nested aggregates, `1..63`-bit signed/unsigned/`_Bool` bit-fields, zero-width `: 0` fields, `_Alignas(16|32)`, and `__attribute__((packed))`
   - `_Static_assert` invariants generated from reference `clang-20` layout dump (`sizeof`, `_Alignof`, `offsetof`).
2. Generate `caller_<S>.c` and `callee_<S>.c` testing:
   - Boundary parameter lists straddling the `6 GP` (`%rdi..%r9`) and `8 XMM` (`%xmm0..%xmm7`) exhaustion cutoffs (specifically testing atomic rollback where a `{ long, double }` parameter at `avail_gp == 0, avail_xmm == 3` spills to `byval` stack while a subsequent `double` argument still claims `%xmm5`!).
   - Return values across `1..8 B` (`INTEGER` / `SSE`), `9..16 B` (`{ i64, double }`, `{ <2 x float>, i64 }`), and `> 16 B` (`sret` hidden `%rdi` consuming 1 GP register!).
   - Variadic functions `(int tag, ...)` reading mixed structs, floats, `align 16` `__int128` values, `long double` values, and structs containing a `long double` via `va_arg(ap, T)`. The two `long double` cases must be read from `overflow_arg_area` (`03` §2.4, `AT-18`).
   - **Sentinel Guard Buffers**: Surround `sret` destination structs on the caller stack with `0xDEADBEEFCAFEBABE` canary words to catch 1-7 byte over-stores on 3B/5B/13B odd-sized struct coercions!
3. Compile, link, and execute **both cross-compiler directions**:
   - **Direction A**: `clang-20 -O2 -c caller.c` + `ncc -O2 -c callee.c` -> `ld.lld` -> run & assert FNV-1a state hash matches `clang-20 + clang-20`.
   - **Direction B**: `ncc -O2 -c caller.c` + `clang-20 -O2 -c callee.c` -> `ld.lld` -> run & assert FNV-1a state hash matches `clang-20 + clang-20`.
   - **Direction C**: Repeat against `gcc-12 -O2`.
4. **Automatic Delta-Debugging Shrinker**: On any mismatch, `abi_cross_link.py` bisects fields and parameters down to a minimal `< 25`-line reproducer and writes it to `tests/abi_regressions/seed_<S>_min.c`.

## 4. 4-Stage UB-Filtered Differential Fuzzing & Zero-ICE Fuzz Gate (`WP-44`, `AT-25`, `AT-28`)

### 4.1 CSmith & YARPGen Miscompilation Pipeline (`tools/oracle/csmith_diff.py`)
**Seed counts:** `10,000` seeds are the release gate (`AT-25`). `100,000` seeds run as a nightly soak, which is not a gate.

1. **Stage 1 — Generation**: Invoke `csmith --no-volatiles` (and volatile-enabled sweeps) or `yarpgen --std=c`.
2. **Stage 2 — Mandatory Undefined-Behavior Filter**:
   - Compile with `clang-20 -O0 -g -w -fsanitize=undefined,address -fno-sanitize-recover=all`. Also compile, without sanitizers, with `clang-20 -O0 -w` and `gcc-12 -O0 -w`.
   - Execute each build under a `2.0s` wall-clock timeout. **Discard the seed** only on a UBSan/ASan report, a timeout, or a disagreement between `clang-20 -O0` and `gcc-12 -O0`, so C undefined behavior is much less likely to trigger false-positive diffs. A compile warning never discards a seed.
   - *(Secondary Soundness Filter)*: On surviving mismatch candidates, run `ncc --nikos-verify` (`ikos`) to rule out path-sensitive uninitialized/signed-overflow UB missed by single-input dynamic execution.
3. **Stage 3 — 3-Way Differential Execution**:
   - `clang-20 -O0` -> `(exit_ref, stdout_sha256_ref)`
   - `ncc -O0` -> `(exit_ncc0, stdout_sha256_ncc0)`
   - `ncc -O2` -> `(exit_ncc2, stdout_sha256_ncc2)`
   - Any divergence triggers automatic `cvise` / `creduce` minimization.

### 4.2 Adversarial Malformed-C Zero-ICE Fuzz Gate (`AT-28`)
Because `ncc-core` is written in Nitpick with `func:failsafe` exiting `3` on any unhandled runtime trap (`IntOverflow`, `OutOfBounds`, `DivByZero`, `DivOverflow`, `LimitViolated`, `DecreasesViolated`, `ShiftRange`, `StackExhausted`), we turn C fuzzing into a **direct stress test of Nitpick's run-time checks**:
- Mutate valid C files (bit flips, token deletions, 10,000-deep nested parentheses/macros, `18446744073709551615ULL * 999999999ULL` array bounds, `-9223372036854775808LL / -1LL` `#if` and `constexpr` expressions).
- **Hard Invariant (`AT-28`)**: Across `100,000` adversarial/malformed inputs, `ncc-core` must exit `0` or `1` (enforcing explicit caps with clean `NCC-*` errors: `MAX_PARSE_DEPTH` and `MAX_TREE_DEPTH`, both set by the measurement in §4.3 rule 2; `MAX_INCLUDE_DEPTH = 200`; `MAX_MACRO_EXPANSION_STEPS`, a command-line flag with default `50_000_000`; and a macro nesting-depth limit) and achieve **`0` exit-code-`3` `failsafe` traps**, and `peak_live` (from `NPK_HEAP_STATS`) must stay below the documented cap for every input. The rules in §4.3 are what make this invariant reachable.

### 4.3 Rules that keep user input away from traps
These rules bind every `ncc-core` work package. `AT-28` tests them.
1. **Tree height.** Every AST node stores its height, computed when the node is built. A node taller than `MAX_TREE_DEPTH` is refused with an `NCC-SYN` error, however it was parsed. Any pass that must accept taller trees uses an explicit work list. (A parse-depth cap alone is not enough: `1+1+1+…` parses in a loop but builds a tree as tall as the input.)
2. **Stack budget.** For each recursive group (parser, sema, constant evaluation, lowering), CI multiplies the `-O0` frame sizes on the largest cycle by the permitted depth. The total must stay below 4 MiB of the 8 MiB main stack (MEMORY_REFERENCE §5; an overflow traps `StackExhausted`). Set `MAX_PARSE_DEPTH` and `MAX_TREE_DEPTH` from that measurement, not from a guess.
3. **Heap budget.** Caps on total source bytes, tokens, expansions, AST nodes, types and output bytes are checked before each append. Passing one is a normal `NCC-*` error and exit 1.
4. **Limited fields.** A value computed from C source is range-checked and diagnosed before it is written to a `limit<…>` field or passed to a `limit<…>` parameter. (A refused value traps `LimitViolated`: VERIFICATION_REFERENCE §7c, `limit` and `limit-subsume` rows.)
5. **Loops.** If input can reach a loop's cap, the cap is in the loop condition and is handled after the loop. A cap that appears only in `decreases` is allowed only for an internal invariant (CONTROL_REFERENCE §2.1, "A cap on a loop's trips").

### 4.4 Soft-Float Bit-for-Bit Oracle (`WP-48`, Stage 1)
`src/sema/softfloat.npk` converts and folds floating constants on Nitpick's wide integers and uses no Nitpick float type. Its gate compares the result bit for bit with `clang-20` on at least `1,000,000` strings, including random, halfway and subnormal cases. Any difference fails the gate.

## 5. Symmetric 6-Rung Real-World C Trophy Ladder (`tools/trophies/`, `WP-45`)

Rung numbers are identifiers, not a strict run order. Rung 1 belongs to Stage 2 and Rung 2 to Stage 3 (`05` §3). Within Rung 1, run QOI before xxHash and LZ4. Among the later targets, run the small ones first, because their failures are easier to locate: `chibicc` (Rung 5), Lua (Rung 3), SQLite (Rung 4), `tcc` (Rung 5), then DOOM (Rung 6).

| Rung & Target | Approx. LOC | License | Key C17 / System Features Required | Target libc | Exact Verification Command & Pass Metric | Primary Compiler / ABI Traps Tested |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Single-Header Libs (`qoi.h`, `xxHash`, `lz4.c`)** | `~0.6k`–`4.5k` LOC each | MIT (`qoi`), BSD-2-Clause (`xxhash`/`lz4` libs) | `<stdint.h>`, `<stdlib.h>`, `<string.h>`, `static inline`, `__builtin_bswap*`, compound literals, macro pasting, extended inline `asm` with a `"+r"` operand (xxHash's `XXH_COMPILER_GUARD` under `__GNUC__`) | `musl` and `glibc` | `CC=ncc`: QOI PNG<->QOI round-trip bit-exact; `xxhsum` test vectors `0` diff; `lz4` unit & round-trip suite exit `0` (`AT-21`). | Unaligned `memcpy` idiom optimization, `static inline` dead-fn pruning, 64-bit unsigned shifts/rotates. |
| **2. `c-testsuite` + Freestanding Utils** | `220` single-TU tests (`~8k` LOC) | Per test, in each `.otag` file (`c-testsuite`'s MIT licence covers its tooling only) | Full ISO C99/C11 core grammar, preprocessor hidesets, incomplete structs, bit-fields, function pointers, automatic VLAs (`00207.c`), `#pragma push_macro`/`pop_macro` (`00206.c`) | `freestanding` + `musl`/`glibc` | `tools/oracle/run_c_testsuite.py --cc ./build/ncc` -> **`220/220` (`100%`)** at `-O0` and `-O2` (`AT-23`). |Prosser hideset edge cases, `typedef` shadowing, bit-field integer promotions, tentative definitions. |
| **3. Lua 5.4 (`5.4.7+`)** | `~30,000` LOC pure ISO C | MIT | `<setjmp.h>` (`setjmp`/`longjmp`), `<math.h>`, `strtod`, `<stdarg.h>`, 100-case VM `switch`, labels as values (`ljumptab.h` uses `&&label` and `goto *` under `__GNUC__`), unions, FP `NaN`/`-0.0` | `musl` or `glibc` (`-lm`) | `make CC=ncc MYCFLAGS="-O2"` -> `./lua -e"_U=true" all.lua` prints **`"final OK"`** with exit `0` (`AT-27`). | Missing `returns_twice` on `setjmp` clobbering locals at `-O2`; IEEE-754 `-0.0` / `NaN` `fcmp une` semantics. |
| **4. `musl` (`1.2.5`) & SQLite 3 (`sqlite3.c`)** (`musl` is a libc to link against here, not a program `ncc` must compile) | `musl`: `~85k` LOC; `sqlite3.c`: `~255k` LOC single TU | MIT (`musl`), Public Domain (`sqlite3.c`) | Massive single-TU arenas, progressive tentative array completion, `<pthread.h>`, `<fcntl.h>`, `<unistd.h>`, complex constant tables, `__sync_synchronize()` | `glibc` or `musl` (`-lpthread -ldl -lm`) | `ncc -O2 -c sqlite3.c` succeeds (for the `ncc-core` process, `peak_live` from `NPK_HEAP_STATS` **and** maximum RSS measured by the harness as `ru_maxrss` are each `< 384 MiB`; `< 5s` front-half) + `speedtest1` & integrity suite exit `0` (`AT-26`). | `SourceLoc` 32-bit overflow, $O(n^2)$ intern/macro/tentative-def scans, `__asm__("sym")` 64-bit file-offset redirects. |
| **5. Meta-Bootstrap Trophy (`chibicc` / `tcc` / C Prototype)** | `chibicc`: `~10k` LOC C11; `tcc`: `~45k` LOC C99 | MIT (`chibicc`), LGPL-2.1 (`tcc`), Apache-2.0 (`nitpick-prototype`) | SysV struct-by-value `<=16B` & `>16B`, `x86_fp80` `long double`, `va_list`, designated initializers, POSIX file/proc headers | `musl` or `glibc` | **`npkc` builds `ncc` -> `ncc` builds `chibicc` as `S1` -> `S1` builds `chibicc` as `S2` -> `S2` builds `chibicc` as `S3`.** Also build `R1` with `clang-20`, and `R2` with `R1`. Pass if every object file of `S2` and `S3` is byte-identical, the objects of `S2` and `R2` are byte-identical, and the `chibicc` test suite passes with `S1` and `S2`. Use identical relative paths and flags for all builds (`AT-29`). | A subtle SysV 2-register struct return mismatch or `x86_fp80` calling-convention bug in `ncc` can change what `S1` emits. The `S2` against `R2` comparison catches it even when the miscompiled chain still reaches a fixed point. (`S1` itself is never compared with `S2`: `S1` is `ncc`/LLVM machine code and `S2` is `chibicc`'s own.) |
| **6. Visual Trophy: `doomgeneric` (Headless / SDL)** | `~45,000` LOC C | GPL-2.0 (external test target) | `__attribute__((packed))` WAD structs, signed `char` math, fixed-point 16.16 (`-fwrapv`), function-pointer state tables | `glibc` or `musl` | Build `doomgeneric` with `CC="ncc -O2 -fwrapv"` + headless 320x200 PPM dumper -> frame 120 SHA-256 matches `clang-20 -O2 -fwrapv`. | Packed struct unaligned loads, signed overflow `nsw` UB without `-fwrapv`, `enum` packing expectations. |

## Revision log (round 2)

Each status covers this document's share of the finding. Parts that belong to other documents are left to their revisers.

| Finding | Status | Where it went | Reason or note |
| :--- | :--- | :--- | :--- |
| Ruling 1 (N1, C2) | APPLIED | Scope line; §1, "Stage mapping" and "Front-end dump tool"; §3, "When it runs"; §5 introduction | Round 1 placed `WP-42`..`WP-47` in Stage 5. The packages now follow C2's partition. |
| Ruling 3 (N10, C16) | APPLIED | New §4.4 | Uses the ruling's 1,000,000 strings, not N10's 100,000. See the open question on doubles in `M1`. |
| Ruling 4 (C4) | APPLIED | §2 torture-suite row; §5 Rungs 1, 3 and 4 | Computed gotos leave the skip list. For musl, I took C4's second option (a libc to link against only); see the open questions. |
| Ruling 5 (C7) | APPLIED | §2 `c-testsuite` row; §5 Rung 2 | The `220/220` gate stands. The VLA and pragma features it needs are now listed. |
| Ruling 7 (N6) | APPLIED | §4.2, first paragraph | N6 does not list this line. Fuzzing was called a "direct formal-verification stress test"; it is a run-time test, so the claim is narrowed. |
| Ruling 8 (N4) | APPLIED | New §4.3; §4.2 hard invariant | The guessed `MAX_PARSE_DEPTH = 512` is replaced by a measured value. |
| Ruling 8 (N5) | APPLIED | §4.2 trap list | `CastRange` becomes `ShiftRange`, and `DivOverflow` is added. Checked in TYPE_REFERENCE (lines 72–80) and in the VERIFICATION_REFERENCE obligation catalogue. |
| N8 | APPLIED | §4.2 hard invariant (`AT-28`); §5 Rung 4 (`AT-26`) | The `WildLeak` check is replaced by a `peak_live` cap. It runs only on exit 0 and ignores managed storage (MEMORY_REFERENCE §"The `<wild-live>` registry"). |
| Ruling 9 (C20, N15) | APPLIED | §4.1, "Seed counts" | The `AT-04` wording is not in this document. |
| C6 | APPLIED | §5 Rung 5, command and traps columns | The traps text also relied on comparing stage 1 with stage 2, so it was corrected. |
| C10 | APPLIED | §3.1 item 2, variadic bullet | The cross-link oracle now covers the cases added to `AT-18`. |
| C20 | APPLIED | §2 `c-testsuite` and Juliet rows; §4.1 Stage 2; §4.2 macro limit; §5 Rung 2 licence | `gcc` is written as `gcc-12`, the version this document already uses. "Never triggers" false positives was softened, because the filter is not complete. |
| C21 | PARTLY APPLIED | §3, "When it runs"; §5 introduction | The early ABI oracle and most of the run order are applied. Moving `c-testsuite` ahead of xxHash and LZ4 is not, because Ruling 1 puts Rung 1 in Stage 2 and Rung 2 in Stage 3. Rungs were not renumbered. Effort estimates belong in `05`. |

No finding was REJECTED: every passage the reviews quote from this document is in round 1 as quoted.

## Open questions (round 2)

1. **SETTLED by ruling 3: yes, and the §1 table now says so.** Original question: Ruling 3 says they are. Ruling 1 limits Stage 1 to integer and pointer scalars, and the §1 table lists `float`/`double` under `M3`. I left the table unchanged. `WP-48` is in Stage 1 either way.
2. **SETTLED by `05`: `WP-45` is labelled Stage 2, and its Rung 1 scripts land there.** Original question: Ruling 1 puts Rung 1 in Stage 2, but its harness is part of `WP-45`, which is in Stage 4. `WP-45` may need a Stage 2 part, as `WP-44` has a Stage 3 part.
3. **UNSURE: should `ncc` ever have to compile musl itself?** From memory, not checked, some of musl's x86-64 math files use inline-asm constraints outside C4's supported list (such as `x` and `t`). If so, they would be rejected with `NCC-SYN-091`. That is why Rung 4 treats musl only as a libc to link against.
4. **UNSURE: what is the `peak_live` cap for `AT-28`?** Neither the reviews nor the rulings give a number. It should follow from the caps in §4.3 rule 3.
5. **UNSURE: does `NPK_HEAP_STATS` print when a program exits 1?** BUILD_REFERENCE says it prints "at exit", but the `cost` stage it describes requires exit 0. `AT-28` needs the figure on exit 1, so test this on the seed. If it doesn't print, use `ru_maxrss` for those inputs.
6. **UNSURE: what are the pass metrics for `tcc` and the archived C prototype in Rung 5?** Round 1 gave a command only for `chibicc`, and C6 corrects only that one.
7. **UNSURE: what is the macro nesting-depth limit?** C20 asks for one but gives no value.
