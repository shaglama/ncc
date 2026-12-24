Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — The Nitpick C Compiler (Clean-Room ISO C17 + Targeted C23 in Nitpick, Experimental)
Target Path: `gemini-workspace/gemini-build/ncc/README.md`

# `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick (`Master Blueprint`) (round 2)

Revised from round 1 (Gemini 4 Carbon) by Claude Opus 5.6 after two independent reviews; see the revision log at the end.

Nitpick started life in mid-2026 as a C prototype (`v0.78.3`) before bootstrapping into a zero-C-runtime, self-hosted systems programming language designed for formal verification (`npkc` + `runtime/npkrt.ll` + pinned LLVM `20.1.8` + Z3 + `NIKOS`). **`ncc` (*The Nitpick C Compiler*)** closes the loop: a clean-room, **experimental** **ISO C17 (`ISO/IEC 9899:2018`) + targeted C23 (`ISO/IEC 9899:2024`)** compiler written **100% in Nitpick**, compiled with `--extra-picky=no-wildx`. That flag bans executable memory only (`nitpick/meta/specs/SAFETY_ARCHITECTURE.md:134`); separately, `ncc-core` is to contain no `wild` outside the vendored Nitpick libraries and `src/source/file_identity.npk`. Nitpick describes itself as experimental, with known open compiler faults (`nitpick/README.md:3-15`), so `ncc` treats it as a pinned input (first pin: commit `2165e9ad`).

Beyond the full-circle meta-joke—using Nitpick to compile C, and ultimately compiling a C compiler (`chibicc`, `tcc`, or Nitpick's own archived C prototype) with `ncc`—this project is engineered as a **multi-round compiler, prover, and static-analyzer stress test** for `npkc`, Z3 obligation elision (`--elide`), `NPK_HEAP_STATS` memory budgets (compiling the ~250k-LOC `sqlite3.c` amalgamation in a single pass), and `NIKOS` (`--nikos-verify`).

This directory holds the complete specification suite, machine-checkable JSON Schema & TOML contracts, an **8-track zero-collision multi-agent execution plan** (**51 work packages, `WP-00`..`WP-50`**: the 48 of round 1, plus `WP-48` for soft float, `WP-49` for labels as values and `WP-50` for extended inline asm), and a **live `npkc`-compiled `phase0-seed/`** from which any worker agent (`agy`, `codex`, `muse`, `grok`, local ThinkStation P920 `Ollama`, or blind `Claude` audit) can start Stage 0 whenever you pull the trigger. The contracts are not frozen yet: Stage 0 must first add the missing contract modules and pass the freeze rule in `05` before the parallel tracks start.

## 1. Blueprint Manifest & Reading Order

| File | Scope & Engineering Purpose |
| :--- | :--- |
| [`00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md`](./00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md) | Two-binary architecture (`ncc-core` deterministic `.ll` filter vs `ncc` POSIX/GCC/Clang CLI driver), caller-owned zero-pointer arena memory model (`sqlite3.c` `< 384 MiB` RSS budget), frozen **14-Port Catalog (`PORT-01`..`PORT-14`)**, and the **`npkc` / Z3 / NIKOS Language Stress-Test Matrix**. |
| [`01-FRONTEND-PREPROCESSOR-AND-LEXER-SPEC.md`](./01-FRONTEND-PREPROCESSOR-AND-LEXER-SPEC.md) | ISO C17/C23 Translation Phases 1–6: 64-bit `SourceLoc` physical/virtual encoding (no search to find the file, no 2 GiB macro overflow), single-pass backslash-newline logical cursor, **corrected Dave Prosser Blue-Paint macro engine** (fixing both `HS(name) ∩ HS(rparen)` and `lhs ∩ rhs` `##` paste bugs), `__VA_OPT__`, `#embed` `EmbedBlob` fast-path, 64-bit `#if` evaluator, and Phase 5–6 string/escape rules. |
| [`02-PARSER-TYPESYSTEM-AND-INITIALIZER-SPEC.md`](./02-PARSER-TYPESYSTEM-AND-INITIALIZER-SPEC.md) | Phase 7 Parser & Sema: 1-token-lookahead `typedef` Lexer-Hack discipline, four independent C identifier namespaces, inside-out declarator spiral, C17 vs C23 `()` prototype semantics, structural-vs-nominal `TypePool`, Integer Promotions & Usual Arithmetic Conversions, `_Generic`, `typeof`, `constexpr`, `<stdckdint.h>`, **Designated Initializer Cursor Automaton**, and **Top 12 Real-World C Header/Corpus Traps**. |
| [`03-CIR-SYSV-ABI-AND-LLVM20-LOWERING-SPEC.md`](./03-CIR-SYSV-ABI-AND-LLVM20-LOWERING-SPEC.md) | Mid-Level C IR (`CIR`), full **System V AMD64 psABI eightbyte classifier** (with atomic 6-GP / 8-XMM register rollback, `sret`, `byval`, and 24-byte `va_list` inline `va_arg`) + AAPCS64 boundary, **LLVM `20.1.8` opaque-pointer (`ptr`) & `#dbg_declare` DWARF v5 emission**, 10 freestanding headers, `musl`/`glibc` `ld.lld` link commands (only a `glibc` PIE link has a recorded run, on the seed), and the `--nikos-verify` static-analysis bridge. |
| [`04-VERIFICATION-ORACLES-AND-TARGET-LADDER.md`](./04-VERIFICATION-ORACLES-AND-TARGET-LADDER.md) | 300+ `chibicc`-style micro-step tests (`M0`..`M4`), `c-testsuite` (`220/220`), subsetted `gcc.c-torture/execute`, **Bidirectional `ncc` <-> `clang-20`/`gcc-12` Cross-ABI Link Oracle**, 4-stage UBSan-filtered **CSmith & YARPGen** differential fuzzer, and the **6-Rung Real-World Trophy Ladder** (by rung number: QOI/xxHash/LZ4 -> `c-testsuite` -> Lua 5.4 -> SQLite 3 (with `musl` or `glibc` as the libc) -> `chibicc`/`tcc` Meta-Bootstrap -> `doomgeneric`). |
| [`05-MASTER-PARALLEL-EXECUTION-PLAN.md`](./05-MASTER-PARALLEL-EXECUTION-PLAN.md) | Staged 6-milestone roadmap (`Stage 0`..`Stage 5`), **8 zero-collision directory tracks (`Tracks A`..`H`)**, **51 mechanical work packages (`WP-00`..`WP-50`)**, including the round-2 additions (`WP-48` soft float, `WP-49` labels as values, `WP-50` extended inline asm), with December 2026 model-tier routing (`TIER-H`, `TIER-M`, `TIER-S`), the **30 acceptance gates (`AT-01`..`AT-30`)** (the Stage 1 system-header check from finding C5 is part of `AT-19`), and explicit descope rules. |
| [`ncc-contracts.schema.json`](./ncc-contracts.schema.json) | Draft 2020-12 JSON Schema validating `ncc` structured diagnostics, Cross-ABI Link Oracle manifests, workspace test-suite configs, and `--nikos-verify` verdicts. |
| [`ncc-workspace.toml`](./ncc-workspace.toml) | Reference TOML 1.0 workspace & toolchain configuration (`llvm = "20.1.8"`, target triples, default libc, resource limits, and oracle seed budgets). |
| [`check_ncc_plan.py`](./check_ncc_plan.py) | Zero-dependency Python 3.11+ deterministic verifier checking Draft 2020-12 schemas, positive/negative wire fixtures, TOML parsing, the work-package catalog, stage order of port dependencies (a round-2 addition), zero concurrent file collisions, 14-port referential integrity, the acceptance gates, and `.npk` Phase-0 seed contract parity under `python3 -Werror -B`. |
| [`phase0-seed/`](./phase0-seed/PHASE0-DISPATCH-BRIEF.md) | Live `npkc`-compiled Phase-0 Nitpick seed (`nitpick.toml`, `src/contracts/*.npk`, `src/ncc_seed.npk`, `verify_seed.sh`), compiled with `npkc --extra-picky=no-wildx` and run through `opt`/`llc`/`ld.lld` `20.1.8` and the glibc CRT. The `NIKOS` step and a verified (`--elide`) build have no recorded run yet (see §2). |

## 2. One-Command Verification (Offline)

```bash
# 1. Verify cross-document contracts, JSON Schema, TOML, WP/Port/AT DAG, and .npk seed parity:
python3 -Werror -B check_ncc_plan.py

# 2. Compile & execute the Phase-0 Nitpick seed against live npkc + LLVM 20.1.8 + ld.lld + NIKOS:
bash phase0-seed/verify_seed.sh
```

**What has been run.** On 2026-12-24 the steps of the round-1 `verify_seed.sh` were run by hand, except the `NIKOS` step, with Nitpick commit `2165e9ad` (`SEED_RESULTS.md`):
- The seed compiled with no messages, and its self-tests passed at `-O0` and `-O2`.
- Both builds emitted byte-identical LLVM IR, and the program linked from that IR exited `42`.
- The compiler emitted 107 proof obligation rows. No verified (`--elide`) build was run, and no solver result is recorded for any row.
- The `NIKOS` step was not run. `AT-03` stays open until that step is recorded with its log.

The recorded results do not include a run of `check_ncc_plan.py`. The round-1 script's default tool paths name another machine; set `NPKC`, `NPKRT_OBJ`, `OPT`, `LLC`, `LLD` and `IKOS` to your own.

## Revision log (round 2)

| Finding | Status | Where it went, and the reason if not fully applied |
| :--- | :--- | :--- |
| N1, C2 (ruling 1) | APPLIED | §1, `check_ncc_plan.py` row: the stage-order check on port dependencies. The README states no stage membership, so nothing else changed. |
| N2, C3 (ruling 2) | APPLIED | Introduction, third paragraph: workers can start Stage 0 from the seed, but the contracts are not frozen until the missing modules are added and the freeze rule is met. The port count stays at 14, because the new modules use existing port IDs. |
| N6 (ruling 7) | APPLIED | Introduction: "Z3 22-kind obligation elision" is now "Z3 obligation elision", "formally verifiable" is now "designed for formal verification", and "machine-checked" is now "machine-checkable". §1, `03` and `phase0-seed/` rows: only recorded runs are claimed. §2: "Today" removed from the heading, and a record of what was and was not run added. |
| N10, C16 (ruling 3) | APPLIED | Introduction and §1, `05` row: `WP-48` (soft float) added to the work-package description. |
| N11 (rulings 6 and 7) | APPLIED | Introduction, first paragraph: "production-grade" is now "experimental", and the Nitpick pin `2165e9ad` is stated. Header `Project` line: "High-Assurance" removed and "Experimental" added. |
| N12 | APPLIED | Introduction, first paragraph: "100% in safe, `--extra-picky=no-wildx` Nitpick" now says what the flag bans, and gives the separate rule on `wild` for `ncc-core`. |
| N15, C20 (ruling 9) | APPLIED | §1, `01` row: "no binary search" is now "no search to find the file". The README does not state the Csmith seed counts, so that part needed no change here. |
| C4 (ruling 4) | PARTLY APPLIED | Introduction and §1, `05` row: the packages for labels as values and extended inline asm are listed. The finding's question about `musl` in Rung 4 belongs to `04`; see the open questions. |
| C5 | APPLIED | §1, `05` row: the new Stage 1 system-header check is named as part of `AT-19`. |
| C15 | APPLIED | §1, `03` row: the `musl` link commands are no longer called verified. |
| C21 (ladder order) | PARTLY APPLIED | §1, `04` row: the ladder is now labelled "by rung number". It was not reordered, because ruling 1 places Rung 1 in Stage 2 and Rung 2 (`c-testsuite`) in Stage 3, and the suggested order would run `c-testsuite` before the Rung 1 libraries. |

## Open questions (round 2)

1. **SETTLED by `05`: 51 packages; `WP-49` is labels as values, `WP-50` is inline asm.** Original question: The rulings fix only `WP-48`. They require packages for labels as values and extended inline asm but give no IDs. Once `05` sets them, the introduction, the `05` row and `EXPECTED_WP_COUNT` in the checker should all state the same total.
2. **SETTLED by `05`: it is part of `AT-19`.** Original question: C5 adds a Stage 1 gate without a number. If `05` numbers it `AT-31` or folds it into an existing gate, update the `05` row here and `EXPECTED_AT_COUNT` in the checker.
3. **UNSURE: ladder order.** C21's suggested running order conflicts with the stage placement of Rungs 1 and 2 in ruling 1. The arbiter should confirm that the rung order stands.
4. **SETTLED by `04`: `musl` is only a libc to link against.** Original question: C4 asks for either a pass command for `musl` or its removal as a build target. If `04` makes it only a libc to link against, delete "`musl` &" from the ladder in the `04` row.
5. **SETTLED: the row now describes the file as it is.** Original question: It mentions CRT search paths and `[[test]]` suites, but the round-1 file contains neither. No finding covers this, so the text is unchanged. Either the file or the row should be corrected.
