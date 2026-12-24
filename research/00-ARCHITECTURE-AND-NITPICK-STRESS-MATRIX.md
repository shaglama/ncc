Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md`

# 00 — Master Compiler Architecture, Arena Memory Model, Frozen 14-Port Catalog & `npkc` Stress-Test Matrix

> **Phase-0 Contract Freeze Rule:**
> Once `WP-05` tags `v0.1.0-ncc-contracts`, all `.npk` types and function signatures in `src/contracts/`, JSON Schemas in `ncc-contracts.schema.json`, and port contracts `PORT-01`..`PORT-14` below are **READ-ONLY** across concurrent Tracks A–H. Any modification requires a numbered Contract Change Request (`CCR-NNN.md`) and green passes on both `python3 -Werror -B check_ncc_plan.py` and `bash phase0-seed/verify_seed.sh`.

## 1. Architectural Philosophy: Matching `npkc`'s Two-Binary Discipline

Inspecting the live self-hosted Nitpick compiler (`src/npkc.npk`, `src/driver/pipeline.npk`, `src/backend/ir/ir_writer.npk`, and `npkg/build.npk`) highlights three foundational laws that make `npkc` deterministic, auditable, and formally verifiable:

1. **Textual LLVM `20.1.8` IR Is the Compiler's Product (`D-206`)**: A compiler front/middle/back end that spawns assemblers or probes `/usr/lib` mid-compilation tangles pure language translation with host OS state.
2. **Byte-Identical Determinism (`D-078`)**: Identical input bytes and flags must produce **byte-identical `.ll` output**—zero iteration over unordered hash buckets, zero pointer-address hashing, and sequential per-function `%t0..%tN` / `bb0..bbN` numbering reset at every function boundary.
3. **Caller-Owned Arena Tables (`pipeline.npk`)**: Because Nitpick enforces deterministic scope-exit RAII without a tracing garbage collector (`D-003`) and forbids cyclic owning pointer graphs, all compiler state lives in flat `List<T>` arenas owned by a top-level `CompileSession` placed by the caller and passed down via typed borrow pointers (`CompileSession->:sess`) and single-word `int32` handle structs (`ExprId`, `TypeId`, `SymId`).

`ncc` adopts this exact architecture across **two cleanly separated Nitpick executables**:

### 1.1 Binary 1: `ncc-core` (`src/ncc_core.npk`) — Pure Deterministic C-to-LLVM-20 Filter
- **Responsibility**: Reads one root `.c` file (resolving `#include` / `#embed` files strictly through an explicit `FileLoader` table), runs ISO C17/C23 Translation Phases 1–7, lowers typed AST -> Mid-Level C IR (`CIR`) -> System V AMD64 (or AAPCS64) ABI-lowered LLVM `20.1.8` opaque-pointer `.ll` (or preprocessed C text under `-E`, or syntax/type validation only under `-fsyntax-only`).
- **I/O & Exit-Code Contract (identical to `npkc` D-076)**:
  - `stdout` (or `-o <out.ll>`): Deterministic LLVM `20.1.8` textual IR (or `-E` preprocessed output).
  - `stderr` (unbuffered `NioMode.Unbuffered`): Structured `NCC-<SUBSYS>-<NNN>` diagnostics (human GCC-compatible `file:line:col: error: [NCC-TYP-014] ...` or `--diag-format=json`).
  - Exit `0`: Clean delivery.
  - Exit `1`: C source error(s) reported; zero `.ll` emitted.
  - Exit `2`: CLI usage or file read/write error.
  - Exit `3`: `func:failsafe` trap — **always an internal compiler defect (ICE) in `ncc-core`, never triggered by malformed or adversarial user C input!**
- **Purity**: `ncc-core` **never** calls `proc_spawn`, **never** probes `/usr/lib/gcc`, and contains **zero `wild` blocks** outside `lib/nio.npk` / `lib/nfs.npk` file reads (`--extra-picky=no-wildx` mandatory).

### 1.2 Binary 2: `ncc` (`driver/ncc.npk`) — Drop-In POSIX / GCC / Clang Toolchain Driver
- **Responsibility**: Drop-in `CC=ncc` replacement for `make`, `CMake`, `configure`, `meson`, and test harnesses (`c-testsuite`, Lua, SQLite, `chibicc`).
- **Pipeline Orchestration** (via `lib/nproc.npk` & `lib/nfs.npk`):
  1. Parses multi-file GCC/Clang CLI flags (`-E`, `-fsyntax-only`, `-emit-llvm`, `-S`, `-c`, `-o`, `-O0`..`-O3`, `-Os`, `-g`, `-I`, `-iquote`, `-isystem`, `-Dname=val`, `-Uname`, `-include`, `-std=c17|c23|gnu17|gnu23`, `-ffreestanding`, `-fno-builtin`, `-fPIC`, `-fPIE`, `-static`, `-shared`, `-Wall`, `-Wextra`, `-Werror`, `-Wno-*`, `-pthread`, `-l<lib>`, `-L<dir>`, `-Wl,<arg>`, `-MMD/-MF/-MT` depfiles, `--target=<triple>`, `--sysroot=<dir>`, `--libc=musl|glibc`, `--nikos-verify`).
  2. For each `.c` translation unit: spawns `ncc-core` -> `.ll`.
  3. At `-O1`/`-O2`/`-O3`/`-Os`: spawns pinned LLVM `20.1.8` `opt -passes='default<O2>' -S` (promoting hoisted `%entry` `alloca`s to SSA via `mem2reg`/`sroa`).
  4. Unless `-E` or `-emit-llvm`: spawns pinned LLVM `20.1.8` `llc` (`-filetype=asm` for `-S`, `-filetype=obj` for `-c`/link, `-relocation-model=pic` for PIE/shared or `static` for `-static`).
  5. Unless `-E`, `-fsyntax-only`, `-S`, or `-c`: discovers host `musl` or `glibc` CRT objects (`Scrt1.o` / `crt1.o`, `crti.o`, `crtbeginS.o`, `crtendS.o`, `crtn.o`) and spawns pinned `ld.lld` `20.1.8`.
  6. Under `--nikos-verify`: forces `-O0 -g` (full DWARF v5 `#dbg_declare` records so `NIKOS` recovers pointer element types under LLVM 20 opaque pointers) and invokes `ikos-pp` + `ikos-analyzer` + `ikos-report -f sarif`.

## 2. End-to-End Compilation Pipeline & Directory Topology

```
  foo.c + -I headers + include/ncc/*.h
                 │
                 ▼  [Track A: src/source/ + src/pp/]
     ┌───────────────────────┐
     │ Phases 1–4: SourceMap │  64-bit SourceLoc, logical `\`-`\n` cursor,
     │ & Blue-Paint Cpp      │  corrected Prosser hidesets, #if, #embed
     └───────────┬───────────┘
                 │  List<PpToken> (PORT-05)
                 ▼  [Track B: src/lex/ + src/parse/]
     ┌───────────────────────┐
     │ Phases 5–7: CLexer,   │  1-token lookahead typedef Lexer-Hack,
     │ 4-NS Scopes & Parser  │  4 namespaces, inside-out declarators
     └───────────┬───────────┘
                 │  Untyped AST Arena (PORT-08)
                 ▼  [Track C: src/sema/]
     ┌───────────────────────┐
     │ TypePool, Sema, UAC,  │  Nominal/structural TypePool, record/bitfield
     │ ConstEval & InitAuto  │  layout, UAC, constexpr, Designator Automaton
     └───────────┬───────────┘
                 │  Typed AST + RecordLayouts + GlobalInits (PORT-09)
                 ▼  [Track D: src/cir/]
     ┌───────────────────────┐
     │ Mid-Level C IR (CIR)  │  LValue/RValue split, single-eval `*p++ += y`,
     │ & CFG Lowering        │  short-circuit, switch/goto, hoisted allocas
     └───────────┬───────────┘
                 │  CirModule (PORT-10)
                 ▼  [Track E: src/abi/]
     ┌───────────────────────┐
     │ Target ABI Classifier │  SysV AMD64 eightbyte merger, 6-GP/8-XMM
     │ (SysV AMD64 / AAPCS64)│  atomic rollback, sret/byval, inline va_arg
     └───────────┬───────────┘
                 │  AbiAnnotatedCir (PORT-11)
                 ▼  [Track F: src/emit/]
     ┌───────────────────────┐
     │ Dual-Sink LLVM 20.1.8 │  Opaque `ptr`, @llvm.memcpy, ckd overflow,
     │ Emitter + DWARF v5    │  C11 atomics, #dbg_declare records -> .ll
     └───────────┬───────────┘
                 │  Deterministic .ll (PORT-12)
                 ▼  [Track G: driver/ + include/ncc/]
     ┌───────────────────────┐
     │ opt -> llc -> ld.lld  │  ELF executable / .o / .s  +  NIKOS SARIF
     └───────────────────────┘
```

### 2.1 Peak Memory Budget Calculation (`sqlite3.c` ~250k LOC Single-TU Gate)
Compiling the SQLite 3 amalgamation (`~255,000` physical lines, `~9.1 MiB` raw source, expanding to `~1.8M` preprocessor tokens and `~420,000` AST nodes) in a single process without GC requires disciplined flat-struct sizing:

| Arena Table | Struct Width | `sqlite3.c` Peak Count | Peak RAM | Lifetime Rule |
| :--- | :--- | :--- | :--- | :--- |
| Raw `FileBytes` + `PasteBuf` | `1 B` | `~24 MiB` | `24 MiB` | Retained until `ncc-core` exit (diagnostics/spans). |
| `StringInterner` (`InternTable`) | `24 B` + text | `~85,000` unique syms | `8 MiB` | Open-addressed power-of-two `int32` FNV-1a index. |
| `ExpansionInfo` table | `32 B` | `~350,000` expansions | `11.2 MiB` | Indexed by 31-bit `ExpId` inside `SourceLoc`. |
| `PpToken` stream | `36 B` | `~1,800,000` tokens | `64.8 MiB` | Reclaimed/reset once Phase-7 `CToken` / AST finishes. |
| `CAstNode` + `ExprType` tables | `32 B` + `8 B` | `~450,000` nodes | `18.0 MiB` | Dense `int32` index arrays (0 = `NONE`). |
| `TypePool` + `RecordLayout` | `64 B` | `~25,000` types | `1.6 MiB` | Structural FNV-1a dedup; nominal records in-place. |
| `CirInst` + `CirBlock` (per-TU or per-fn) | `64 B` | Emitted **per-function**! | `< 4.0 MiB` | **Key optimization**: Lower & emit one C function at a time, resetting function-local `CIR` & `IrWriter` sinks between functions! |
| Final `IrWriter` output `.ll` sink | `1 B` | `~48 MiB` textual `.ll` | `48.0 MiB` | Streamed or flushed once at module completion. |
| **Total `ncc-core` Peak RSS** | — | **`sqlite3.c` (`-O0/-O2`)** | **`~180 MiB`** | Strictly `< 384 MiB` hard `cost` gate (`AT-26`). |

> **Per-Function `CIR` Streaming Rule**: Global declarations, `TypePool`, and `ConstantInit` tables persist for the whole translation unit, whereas `CirFunc` and `IrWriter`'s `allocas`/`body` buffers reset at every function boundary (`irw_begin_fn` / `irw_end_fn`). This caps middle-end/backend memory at $O(\text{largest single function})$ rather than $O(\text{entire amalgamation})$.

## 3. Frozen 14-Port Catalog (`PORT-01`..`PORT-14`)

Every work package in `05-MASTER-PARALLEL-EXECUTION-PLAN.md` declares `portsConsumed -> portsProvided` exclusively from this catalog:

| Port ID | Port Name | Single Owner WP | Owned Path | Summary Contract |
| :--- | :--- | :--- | :--- | :--- |
| `PORT-01` | `HandlesAndRules` | `WP-01` | `src/contracts/handles.npk` | 17 distinct single-word handle structs (`FileId`..`CirValId`), slot-`0` `NONE` helpers, D-308 `Rules<int32>` limits. |
| `PORT-02` | `SourceAndTokens` | `WP-01` | `src/contracts/c_tokens.npk` | 64-bit `SourceLoc`, `CSpan`, `ExpansionInfo`, `PpTokKind`, `CPunctKind`, `CKeywordKind`, `PpToken`. |
| `PORT-03` | `DiagCatalog` | `WP-01` | `src/contracts/diag_catalog.npk` | `DiagSeverity`, `DiagSubsystem`, `NccDiagnostic`, exit codes `0..3`, GCC-text & JSON diagnostic renderers. |
| `PORT-04` | `SourceManager` | `WP-06` | `src/source/` | `SourceMap`, Phase 1–2 single-pass `\`-`\n` logical cursor, `#line` table, `#pragma once` `(dev,inode)+sha256` cache, `InternTable`. |
| `PORT-05` | `Preprocessor` | `WP-10` | `src/pp/` | Phase 3–4 `PpEngine`, persistent `HideSetTable`, corrected Prosser blue-paint expander, `#include_next`, `_Pragma`, `#embed`, 64-bit `#if`. |
| `PORT-06` | `CLexer` | `WP-14` | `src/lex/` | Phases 5–7 `PpToken` -> `CToken` converter, UTF-8/`u8`/`u`/`U`/`L` escapes, string concat, integer/float radix & suffix parser. |
| `PORT-07` | `CanonicalTypes` | `WP-02` | `src/contracts/c_types.npk` | `QualType`, `CTypeKind`, `TypeDesc`, `BitFieldSpec`, `MemberLayout`, `RecordLayout`, `integer_rank` (implemented by `WP-19`). |
| `PORT-08` | `CAstAndScopes` | `WP-16` | `src/parse/` | Four-namespace `ScopeTable`, 1-token-lookahead `typedef` Lexer-Hack resolver, inside-out declarator spiral, C17/C23 AST arena. |
| `PORT-09` | `SemanticAnalyzer` | `WP-22` | `src/sema/` | Record/bit-field layout engine, UAC & lvalue decay checker, `_Generic`/`typeof`/`constexpr` evaluator, Designated Initializer Automaton. |
| `PORT-10` | `MidLevelCir` | `WP-02` | `src/contracts/cir.npk` | `CirOp`, `CirTerminator`, `CirInst`, `CirBlock`, `CirLocalSlot` contracts (AST->CIR builder implemented by `WP-26`). |
| `PORT-11` | `TargetAbiClassifier` | `WP-02` | `src/contracts/abi_sysv.npk` | `SysvClass`, `AbiPassMode`, `sysv_merge_classes`, `sysv_allocate_param` contracts (full aggregate/varargs lowerer in `WP-30`). |
| `PORT-12` | `Llvm20Emitter` | `WP-33` | `src/emit/` | Dual-sink deterministic LLVM `20.1.8` opaque-pointer `.ll` writer, bit-field/atomic/`ckd_*` intrinsics, `#dbg_declare` DWARF v5 emitter. |
| `PORT-13` | `FreestandingHeaders` | `WP-37` | `include/ncc/` | 10 compiler-owned freestanding C17/C23 headers (`stddef.h`..`stdckdint.h`) + GNU system-header compatibility builtin table. |
| `PORT-14` | `ToolchainAndOracle` | `WP-40` | `driver/` | `ncc` POSIX/GCC CLI driver (`opt`/`llc`/`ld.lld`, `musl`/`glibc` CRT discovery, `--nikos-verify`) + `tools/oracle/` differential test harnesses (`WP-43`). |

## 4. Deliberate `npkc` / Z3 / NIKOS Stress-Test Matrix

Because `ncc` is also a multi-round compiler verification vehicle for Nitpick itself, each `ncc` subsystem is designed to stress specific Nitpick language features and formal verification passes:

| Nitpick (`npkc`) Feature Under Test | How `ncc` Exercises It at Scale | Expected Compiler / Prover Bug Classes Caught |
| :--- | :--- | :--- |
| **`Rules<T>` + `limit<r_*>` + D-308 Vacant Values + Z3 `limit-subsume`** | `r_arena_idx`, `r_align_field` (`0..4096`) -> `r_align_nonzero` (`1..4096`), `r_bit_width` (`0..128`), `r_sysv_gp_avail` (`0..6`), `r_sysv_xmm_avail` (`0..8`) across thousands of layout/ABI calls. | Subsumption SMT encoding edge cases, compound-assignment write-point checks, borrow-through-pointer (`T->`) field rule enforcement. |
| **`while (...) decreases (...)` Total Termination Proofs** | Mandatory `decreases` clauses on Phase-2 splice loops, `SourceLoc` macro-expansion chain walks, declarator spiral unrolling, composite-type recursion, and `sysv_classify` field walks. | Off-by-one `DecreasesViolated` SMT obligations, signed `int64` subtraction overflow in variant expressions. |
| **`requires` / `ensures` / `old(...)` Function Contracts & `--elide`** | Pre/post-conditions on `SourceLoc` packing, `InternTable` growth (`ensures result.index >= 1i32`), `SysvRegBudget` monotonicity (`ensures budget.avail_gp <= old(budget.avail_gp)`), cross-checked with and without `--elide nitpick.obligations`. | Unsound `llvm.assume` lowering under `--elide` (`-O0` vs `opt -O2` divergence!). |
| **Exhaustive `pick` over Large Tagged Enums (`50+` variants)** | `CKeywordKind` (`56` variants), `CPunctKind` (`49` variants), `CirOp` (`48` variants), `CTypeKind` (`28` variants). | `exhaust.npk` coverage bitset scaling, LLVM `switch` emission on wide enums, register pressure in large `pick` bodies. |
| **Second-Class Lexical Borrows (`T->`, `@x`) & `move(...)` Ownership** | `CompileSession->` passed through deep mutually-calling recursive-descent parser functions (`parse_expr`, `parse_decl`, `parse_stmt`, `parse_initializer`) while mutating `List<T>` arenas. | False-positive alias/escape rejections (`escape.npk`, `alias.npk`), dangling-view hazards on `List<T>` reallocation. |
| **`NITPICK-REACH-002` `failsafe` & Zero-Trap User Input Guarantee** | `ncc-core` enforces an architectural invariant: **fuzzing `ncc-core` with 100,000 malformed/mutated C files must produce `0` exit-code-`3` `failsafe` traps** (every C error returns structured `Result` / `DiagList` exit `1`). | Unexpected `IntOverflow` (e.g., C constant folding `INT64_MIN / -1` or huge array `sizeof` `uint64` multiplication overflowing Nitpick signed arithmetic!), `OutOfBounds`, or `CastRange` traps. |
| **`NPK_HEAP_STATS` Deterministic Allocator Cost Gate** | Compiling `sqlite3.c` (~250k LOC) under `npkg`'s `cost` stage tracking exact allocation counts, peak live bytes, and zero `WildLeak` at exit. | Quadratic string/list reallocations, subtle leaks on early-return error paths. |
