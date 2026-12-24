Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — The Nitpick C Compiler (Clean-Room ISO C17 + Targeted C23 in High-Assurance Nitpick)
Target Path: `gemini-workspace/gemini-build/ncc/README.md`

# `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick (`Master Blueprint`)

Nitpick started life in mid-2026 as a C prototype (`v0.78.3`) before bootstrapping into a zero-C-runtime, self-hosted, formally verifiable systems programming language (`npkc` + `runtime/npkrt.ll` + pinned LLVM `20.1.8` + Z3 + `NIKOS`). **`ncc` (*The Nitpick C Compiler*)** closes the loop: a clean-room, production-grade **ISO C17 (`ISO/IEC 9899:2018`) + targeted C23 (`ISO/IEC 9899:2024`)** compiler written **100% in safe, `--extra-picky=no-wildx` Nitpick**.

Beyond the full-circle meta-joke—using Nitpick to compile C, and ultimately compiling a C compiler (`chibicc`, `tcc`, or Nitpick's own archived C prototype) with `ncc`—this project is engineered as a **multi-round compiler, prover, and static-analyzer stress test** for `npkc`, Z3 22-kind obligation elision (`--elide`), `NPK_HEAP_STATS` memory budgets (compiling the ~250k-LOC `sqlite3.c` amalgamation in a single pass), and `NIKOS` (`--nikos-verify`).

This directory holds the complete specification suite, machine-checked JSON Schema & TOML contracts, a **48-work-package (`WP-00`..`WP-47`), 8-track zero-collision multi-agent execution plan**, and a **live `npkc`-compiled `phase0-seed/`** ready for any worker agent (`agy`, `codex`, `muse`, `grok`, local ThinkStation P920 `Ollama`, or blind `Claude` audit) to pick up mechanically whenever you pull the trigger.

## 1. Blueprint Manifest & Reading Order

| File | Scope & Engineering Purpose |
| :--- | :--- |
| [`00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md`](./00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md) | Two-binary architecture (`ncc-core` deterministic `.ll` filter vs `ncc` POSIX/GCC/Clang CLI driver), caller-owned zero-pointer arena memory model (`sqlite3.c` `< 384 MiB` RSS budget), frozen **14-Port Catalog (`PORT-01`..`PORT-14`)**, and the **`npkc` / Z3 / NIKOS Language Stress-Test Matrix**. |
| [`01-FRONTEND-PREPROCESSOR-AND-LEXER-SPEC.md`](./01-FRONTEND-PREPROCESSOR-AND-LEXER-SPEC.md) | ISO C17/C23 Translation Phases 1–6: 64-bit `SourceLoc` physical/virtual encoding (no binary search, no 2 GiB macro overflow), single-pass backslash-newline logical cursor, **corrected Dave Prosser Blue-Paint macro engine** (fixing both `HS(name) ∩ HS(rparen)` and `lhs ∩ rhs` `##` paste bugs), `__VA_OPT__`, `#embed` `EmbedBlob` fast-path, 64-bit `#if` evaluator, and Phase 5–6 string/escape rules. |
| [`02-PARSER-TYPESYSTEM-AND-INITIALIZER-SPEC.md`](./02-PARSER-TYPESYSTEM-AND-INITIALIZER-SPEC.md) | Phase 7 Parser & Sema: 1-token-lookahead `typedef` Lexer-Hack discipline, four independent C identifier namespaces, inside-out declarator spiral, C17 vs C23 `()` prototype semantics, structural-vs-nominal `TypePool`, Integer Promotions & Usual Arithmetic Conversions, `_Generic`, `typeof`, `constexpr`, `<stdckdint.h>`, **Designated Initializer Cursor Automaton**, and **Top 12 Real-World C Header/Corpus Traps**. |
| [`03-CIR-SYSV-ABI-AND-LLVM20-LOWERING-SPEC.md`](./03-CIR-SYSV-ABI-AND-LLVM20-LOWERING-SPEC.md) | Mid-Level C IR (`CIR`), full **System V AMD64 psABI eightbyte classifier** (with atomic 6-GP / 8-XMM register rollback, `sret`, `byval`, and 24-byte `va_list` inline `va_arg`) + AAPCS64 boundary, **LLVM `20.1.8` opaque-pointer (`ptr`) & `#dbg_declare` DWARF v5 emission**, 10 freestanding headers, empirically verified `musl`/`glibc` `ld.lld` link commands, and the `--nikos-verify` static-analysis bridge. |
| [`04-VERIFICATION-ORACLES-AND-TARGET-LADDER.md`](./04-VERIFICATION-ORACLES-AND-TARGET-LADDER.md) | 300+ `chibicc`-style micro-step tests (`M0`..`M4`), `c-testsuite` (`220/220`), subsetted `gcc.c-torture/execute`, **Bidirectional `ncc` <-> `clang-20`/`gcc-12` Cross-ABI Link Oracle**, 4-stage UBSan-filtered **CSmith & YARPGen** differential fuzzer, and the **6-Rung Real-World Trophy Ladder** (QOI/xxHash/LZ4 -> `c-testsuite` -> Lua 5.4 -> `musl` & SQLite 3 -> `chibicc`/`tcc` Meta-Bootstrap -> `doomgeneric`). |
| [`05-MASTER-PARALLEL-EXECUTION-PLAN.md`](./05-MASTER-PARALLEL-EXECUTION-PLAN.md) | Staged 6-milestone roadmap (`Stage 0`..`Stage 5`), **8 zero-collision directory tracks (`Tracks A`..`H`)**, **48 mechanical work packages (`WP-00`..`WP-47`)** with December 2026 model-tier routing (`TIER-H`, `TIER-M`, `TIER-S`), **30 acceptance gates (`AT-01`..`AT-30`)**, and explicit descope rules. |
| [`ncc-contracts.schema.json`](./ncc-contracts.schema.json) | Draft 2020-12 JSON Schema validating `ncc` structured diagnostics, Cross-ABI Link Oracle manifests, workspace test-suite configs, and `--nikos-verify` verdicts. |
| [`ncc-workspace.toml`](./ncc-workspace.toml) | Reference TOML 1.0 workspace & toolchain configuration (`llvm = "20.1.8"`, target triples, CRT search paths, `[[test]]` suites, and fuzzing budgets). |
| [`check_ncc_plan.py`](./check_ncc_plan.py) | Zero-dependency Python 3.11+ deterministic verifier checking Draft 2020-12 schemas, positive/negative wire fixtures, TOML parsing, 48 WPs, zero concurrent file collisions, 14-port referential integrity, 30 acceptance gates, and `.npk` Phase-0 seed contract parity under `python3 -Werror -B`. |
| [`phase0-seed/`](./phase0-seed/PHASE0-DISPATCH-BRIEF.md) | Live `npkc`-compiled Phase-0 Nitpick seed (`nitpick.toml`, `src/contracts/*.npk`, `src/ncc_seed.npk`, `verify_seed.sh`) verified end-to-end against `npkc --extra-picky=no-wildx`, `opt`/`llc`/`ld.lld` `20.1.8`, glibc CRT, and `NIKOS`. |

## 2. One-Command Verification (Runs Offline Today)

```bash
# 1. Verify cross-document contracts, JSON Schema, TOML, WP/Port/AT DAG, and .npk seed parity:
python3 -Werror -B check_ncc_plan.py

# 2. Compile & execute the Phase-0 Nitpick seed against live npkc + LLVM 20.1.8 + ld.lld + NIKOS:
bash phase0-seed/verify_seed.sh
```
