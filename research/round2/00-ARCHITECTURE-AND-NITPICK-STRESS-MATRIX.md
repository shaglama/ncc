Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/00-ARCHITECTURE-AND-NITPICK-STRESS-MATRIX.md`

# 00 — Master Compiler Architecture, Arena Memory Model, Frozen 14-Port Catalog & `npkc` Stress-Test Matrix (round 2)
Revised from round 1 (Gemini 4 Carbon) by Claude Opus 5.6 after two independent reviews; see the revision log at the end.

> **Phase-0 Contract Freeze Rule:**
> Once `WP-05` tags `v0.1.0-ncc-contracts`, all `.npk` types and function signatures in `src/contracts/`, JSON Schemas in `ncc-contracts.schema.json`, and port contracts `PORT-01`..`PORT-14` below are **READ-ONLY** across concurrent Tracks A–H. Any modification requires a numbered Contract Change Request (`CCR-NNN.md`) and green passes on both `python3 -Werror -B check_ncc_plan.py` and `bash phase0-seed/verify_seed.sh`.
>
> **Before the tag:** every Stage-0 contract module named in §3 exists and compiles, and one engineer has carried `int main(void){return 1+2;}` and one struct-returning function through every contract by hand.

## 1. Architectural Philosophy: Matching `npkc`'s Two-Binary Discipline

Inspecting the live self-hosted Nitpick compiler (`src/npkc.npk`, `src/driver/pipeline.npk`, `src/backend/ir/ir_writer.npk`, and `npkg/build.npk`) highlights three foundational laws that make `npkc` deterministic, auditable, and designed for formal verification (a design goal, "not yet a guarantee": Nitpick `README.md:14–15`). Round 2 adds a fourth law, which Nitpick's borrow rules require of `ncc`:

1. **Textual LLVM `20.1.8` IR Is the Compiler's Product (`D-067`)**: A compiler front/middle/back end that spawns assemblers or probes `/usr/lib` mid-compilation tangles pure language translation with host OS state.
2. **Byte-Identical Determinism (`D-078`)**: Identical input bytes and flags must produce **byte-identical `.ll` output**—zero iteration over unordered hash buckets, zero pointer-address hashing, and sequential per-function `%t0..%tN` / `bb0..bbN` numbering reset at every function boundary.
3. **Caller-Owned Arena Tables (`pipeline.npk`)**: Because Nitpick enforces deterministic scope-exit RAII without a tracing garbage collector (`D-003`) and forbids cyclic owning pointer graphs, all compiler state lives in flat `List<T>` arenas owned by a top-level `CompileSession` placed by the caller and passed down via typed borrow pointers (`CompileSession->:sess`) and single-word `int32` handle structs (`ExprId`, `TypeId`, `SymId`).
4. **Handles across calls, views only in leaf code.** Session state stores handles, offsets and lengths, never a view, slice or element pointer. A cursor is `(FileId, byte offset)`. Code re-indexes the arena after any call that could append to it. A view of source text or a list element may live only inside a block that calls nothing that takes `CompileSession->`. Pass exactly one `CompileSession->` down the call tree, and do not also pass a pointer to one of its fields. An identifier is interned from its byte range before the next token is read. *(Why: a view freezes its root while it is live, so `list_push` on the viewed list is refused with `NITPICK-BORROW-015` (MEMORY_REFERENCE:348–358). The checker does not see every case: "two pointer bindings that alias one storage are two roots, and a claim through one is not seen from the other" (VERIFICATION_REFERENCE:254–255).)*

**Integer rules.**
1. Hashes use the wrapping operators, because plain `+ - *` trap on overflow (OP_REFERENCE:125–130): `h = (h ^ b) *% 1099511628211u64;` (not compiled yet).
2. No code narrows an `int64` count or offset to `int32` with a bare `=>!`, which truncates "without checking" (OP_REFERENCE:417). One helper, `arena_index`, checks the value against `2147483647i64`, reports an `NCC-*` "input too large" error if it fails, and only then casts.

`ncc` adopts this exact architecture across **two cleanly separated Nitpick executables**.

**Build layout.** Nitpick builds one executable per manifest (BUILD_REFERENCE:69–71), so `ncc` has two build roots: `nitpick.toml` (`entry = "src/ncc_core.npk"`) and `driver/nitpick.toml` (`entry = "ncc.npk"`). `scripts/build.sh` calls `npkc`, `opt`, `llc` and `ld.lld` directly for both, and is the build of record until `npkg` is shown to build a project other than Nitpick. Nitpick itself is a pinned input (first pin `2165e9ad`). Because a `[dependencies]` entry binds nothing today (BUILD_REFERENCE:181–184), `third_party/nitpick-lib/` holds unmodified copies of `nio.npk`, `nfs.npk`, `nproc.npk`, `nsys.npk` and `nhash.npk` from that commit, pinned by SHA-256, and all imports use relative paths. `05` holds the work-package details.

### 1.1 Binary 1: `ncc-core` (`src/ncc_core.npk`) — Pure Deterministic C-to-LLVM-20 Filter
- **Responsibility**: Reads one root `.c` file (resolving `#include` / `#embed` files strictly through an explicit `FileLoader` table), runs ISO C17/C23 Translation Phases 1–7, lowers typed AST -> Mid-Level C IR (`CIR`) -> System V AMD64 (or AAPCS64) ABI-lowered LLVM `20.1.8` opaque-pointer `.ll` (or preprocessed C text under `-E`, or syntax/type validation only under `-fsyntax-only`).
- **I/O & Exit-Code Contract**:
  - `stdout` (or `-o <out.ll>`): Deterministic LLVM `20.1.8` textual IR (or `-E` preprocessed output).
  - `stderr` (unbuffered `NioMode.Unbuffered`): Structured `NCC-<SUBSYS>-<NNN>` diagnostics (human GCC-compatible `file:line:col: error: [NCC-TYP-014] ...` or `--diag-format=json`).
  - Exit `0`: Clean delivery.
  - Exit `1`: C source error(s) reported, including input that passes a documented size or depth cap (`04` §4.3); zero `.ll` emitted.
  - Exit `2`: CLI usage or file read/write error. `main` handles I/O `Result`s itself and exits 2. `failsafe` never exits 2.
  - Exit `3`: `func:failsafe` trap — **always an internal compiler defect (ICE) in `ncc-core`, never triggered by malformed or adversarial user C input!** This is a design requirement, met by the rules in `04` §4.3 and tested by `AT-28`; it has not been demonstrated yet.
  - Exit `70`: a second trap inside `failsafe` (set by the Nitpick runtime, CONTROL_REFERENCE:654–655).
- **Purity**: `ncc-core` **never** calls `proc_spawn`, **never** probes `/usr/lib/gcc`, and contains no `wild` outside the vendored libraries and `src/source/file_identity.npk`, checked by a source search in CI. `--extra-picky=no-wildx` is also passed; it bans executable memory only.

### 1.2 Binary 2: `ncc` (`driver/ncc.npk`) — Drop-In POSIX / GCC / Clang Toolchain Driver
- **Responsibility**: Drop-in `CC=ncc` replacement for `make`, `CMake`, `configure`, `meson`, and test harnesses (`c-testsuite`, Lua, SQLite, `chibicc`).
- **Pipeline Orchestration** (via the vendored `third_party/nitpick-lib/nproc.npk` & `third_party/nitpick-lib/nfs.npk`):
  1. Parses multi-file GCC/Clang CLI flags (`-E`, `-fsyntax-only`, `-emit-llvm`, `-S`, `-c`, `-o`, `-O0`..`-O3`, `-Os`, `-g`, `-I`, `-iquote`, `-isystem`, `-Dname=val`, `-Uname`, `-include`, `-std=c17|c23|gnu17|gnu23`, `-ffreestanding`, `-fno-builtin`, `-fPIC`, `-fPIE`, `-static`, `-shared`, `-Wall`, `-Wextra`, `-Werror`, `-Wno-*`, `-pthread`, `-l<lib>`, `-L<dir>`, `-Wl,<arg>`, `-MMD/-MF/-MT` depfiles, `--target=<triple>`, `--sysroot=<dir>`, `--libc=musl|glibc`, `--nikos-verify`).
  2. For each `.c` translation unit: spawns `ncc-core -o <temp>.ll` -> `.ll`.
  3. At `-O1`/`-O2`/`-O3`/`-Os`: spawns pinned LLVM `20.1.8` `opt -passes='default<O2>' -S` (promoting hoisted `%entry` `alloca`s to SSA via `mem2reg`/`sroa`).
  4. Unless `-E` or `-emit-llvm`: spawns pinned LLVM `20.1.8` `llc` at the same `-O` level (`-filetype=asm` for `-S`, `-filetype=obj` for `-c`/link, `-relocation-model=pic` for PIE/shared or `static` for `-static`).
  5. Unless `-E`, `-fsyntax-only`, `-S`, or `-c`: discovers host `musl` or `glibc` CRT objects (`Scrt1.o` / `crt1.o`, `crti.o`, `crtbeginS.o`, `crtendS.o`, `crtn.o`) and spawns pinned `ld.lld` `20.1.8`.
  6. Under `--nikos-verify`: forces `-O0 -g` (full DWARF v5 `#dbg_declare` records so `NIKOS` recovers pointer element types under LLVM 20 opaque pointers) and invokes `ikos` + `ikos-report -f sarif` (`03` §4.4).
- **Also accept**: `-M`, `-MM`, `-MD`, `-MP`, `-MQ`, `-dM`, `-x <lang>`, `-` (stdin), `@file`, `-v`, `-###`, `--version`, `-dumpversion`, `-dumpmachine`, `-print-file-name=`, `-print-search-dirs`, `-nostdinc`, `-nostdlib`, `-nostartfiles`, `-nodefaultlibs`, `-rdynamic`, `-fvisibility=`, `-fno-common`, `-march=`/`-mtune=`, `-Wp,`, `-Xlinker`. Accept `.o`, `.a`, `.so`, `.s` (via `llvm-mc`) and `.S` (preprocess, then `llvm-mc`) in command-line order. Unknown `-W…` and `-f…` options warn; other unknown options are errors.
- **`llc` level**: `llc` defaults to `-O2`, so the driver always passes the `-O` level explicitly; map `-Os` to `llc -O2`.
- **Header search belongs to the driver.** `ncc-core` has no built-in system path. The driver passes `-isystem` in this order: `<dir of ncc>/../lib/ncc/include`, then the selected libc's directories (glibc: `/usr/local/include`, `/usr/include/x86_64-linux-gnu`, `/usr/include`; musl: `/usr/include/x86_64-linux-musl`). All paths honour `--sysroot`.
- **Link recipes**: `-shared` omits `Scrt1.o` and uses `crti.o crtbeginS.o … crtendS.o crtn.o`. Static glibc uses `crt1.o crti.o crtbeginT.o … --start-group -lgcc -lgcc_eh -lc --end-group crtend.o crtn.o`. musl links add `-lgcc` after `-lc`.
- **Outputs**: write outputs to a temporary file beside the target and rename on success (`rename_at`, `lib/nfs.npk:351–361`); remove temporaries on success and on every error the driver handles. A signal such as `SIGINT` keeps its default action in Nitpick and ends the process (TCB:774–776), so an interrupted driver can leave its private temporary directory behind, but never a partial output under the final name.
- **Process and file rules.** The driver's `main` is `async`, because `proc_wait` is (`lib/nproc.npk:322`; CONCURRENCY_REFERENCE:88). Every child gets an explicit deadline (default 10 minutes, set by a flag). `ncc-core` always writes with `-o <file>`; the driver never captures IR through a pipe, because `proc_wait` holds all captured output in memory. `nproc` gives each child stdin from `/dev/null`, so when the input is `-`, the driver reads its own stdin and writes it to a temporary file, and passes the display name `<stdin>` to `ncc-core`. Temporary files live in a private directory with an unpredictable name and are created exclusively with mode 0600 (`create_beneath` with `O_EXCL`: `lib/nfs.npk:303–308`, TYPE_REFERENCE:1055).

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
Compiling the SQLite 3 amalgamation (`~255,000` physical lines, `~9.1 MiB` raw source, expanding to `~1.8M` preprocessor tokens and `~420,000` AST nodes) in a single process without GC requires disciplined flat-struct sizing.

Round-2 counting: struct widths are hand-calculated from the seed's contracts (4-byte enum tags, 8-byte alignment) and must be confirmed with `#size_of`. Each large list is counted at its grown capacity plus the old buffer that is still live while it grows. `list_reserve` grows by doubling (VERIFICATION_REFERENCE:697); capacities are assumed to be powers of two. Nothing here has been measured.

| Arena Table | Struct Width | `sqlite3.c` Peak Count | Peak RAM | Lifetime Rule |
| :--- | :--- | :--- | :--- | :--- |
| Raw `FileBytes` + `PasteBuf` | `1 B` | `~24 MiB` | `24 MiB` | Retained until `ncc-core` exit (diagnostics/spans). |
| `StringInterner` (`InternTable`) | `24 B` + text | `~85,000` unique syms | `8 MiB` | Open-addressed power-of-two `int32` FNV-1a index. |
| `ExpansionInfo` table | `40 B` | `~350,000` expansions (capacity `524,288`) | `30 MiB` (`20` + `10` old buffer) | Indexed by 31-bit `ExpId` inside `SourceLoc`. |
| `PpToken` stream | `40 B` | `~1,800,000` tokens (capacity `2,097,152`) | `120 MiB` (`80` + `40` old buffer) | Reclaimed/reset once Phase-7 `CToken` / AST finishes. |
| `CToken` | `64 B` (estimate; not declared yet) | `2` live (`cur_tok` + one peeked token, `02` §1.2) | `< 1 KiB` | Converted on demand from `PpToken`. A whole-unit `List<CToken>` would add up to `192 MiB` (`128` + `64`) and break the gate, so none is kept. |
| `CAstNode` + `ExprType` tables | `32 B` + `8 B` + `4 B` stored tree height (`04` §4.3) (estimate; not declared yet) | `~450,000` nodes (capacity `524,288`) | `33 MiB` (`22` + `11` old buffer) | Dense `int32` index arrays (0 = `NONE`). |
| `TypePool` + `RecordLayout` | `72 B` (`64 B` in the seed, plus `vla_len_slot`) | `~25,000` types (capacity `32,768`) | `3.4 MiB` | Structural FNV-1a dedup; nominal records in-place. |
| `CirInst` + `CirBlock` (per-TU or per-fn) | `88 B` | Emitted **per-function**! | `< 5.5 MiB` | **Key optimization**: Lower & emit one C function at a time, resetting function-local `CIR` & `IrWriter` sinks between functions! |
| Final `IrWriter` output `.ll` sink | `1 B` | `~48 MiB` textual `.ll` | With `-o`: not held in memory. To stdout: `96 MiB` (`64` + `32` old buffer) | Written to a temporary file beside the output and renamed only after the whole unit succeeds; for stdout, buffered until success. |
| **Total `ncc-core` Peak** | — | **`sqlite3.c` (`-O0/-O2`)** | **`~224 MiB` with `-o`; `~320 MiB` to stdout** | `peak_live` from `NPK_HEAP_STATS` **and** maximum RSS measured by the harness (`ru_maxrss`) are each strictly `< 384 MiB` (`AT-26`). |

> **Per-Function `CIR` Streaming Rule**: Global declarations, `TypePool`, and `ConstantInit` tables persist for the whole translation unit, whereas `CirFunc` and `IrWriter`'s `allocas`/`body` buffers reset at every function boundary (`irw_begin_fn` / `irw_end_fn`). This caps middle-end/backend memory at $O(\text{largest single function})$ rather than $O(\text{entire amalgamation})$.

## 3. Frozen 14-Port Catalog (`PORT-01`..`PORT-14`)

Every work package in `05-MASTER-PARALLEL-EXECUTION-PLAN.md` declares `portsConsumed -> portsProvided` exclusively from this catalog.

The types behind every port live in Stage-0 modules under `src/contracts/`, and nothing else may declare them. Where the table says "Types:", the named module holds the real types and their small accessors; the owner WP provides the functions over them at the owned path. `src/testkit/mocks.npk` builds *values* of these types and declares no type of its own. The seed contains only `handles`, `c_tokens`, `c_types`, `cir`, `abi_sysv` and `diag_catalog`; the other modules and the additions listed below still have to be written before the tag.

| Port ID | Port Name | Single Owner WP | Owned Path | Summary Contract |
| :--- | :--- | :--- | :--- | :--- |
| `PORT-01` | `HandlesAndRules` | `WP-01` | `src/contracts/handles.npk` | 17 distinct single-word handle structs (`FileId`..`CirValId`), slot-`0` `NONE` helpers, D-308 `Rules<int32>` limits. |
| `PORT-02` | `SourceAndTokens` | `WP-01` | `src/contracts/c_tokens.npk` | 64-bit `SourceLoc` (with the expansion decoders `sourceloc_exp_id` and `sourceloc_tok_offset`), `CSpan`, `ExpansionInfo`, `PpTokKind` (including `Other`), `CPunctKind`, `CKeywordKind`, `PpToken`, `PP_FLAG_*` (including `PP_FLAG_PASTE_OP`). |
| `PORT-03` | `DiagCatalog` | `WP-01` | `src/contracts/diag_catalog.npk` | `DiagSeverity`, `DiagSubsystem`, `NccDiagnostic`, exit codes `0..3`, GCC-text & JSON diagnostic renderers. Types also in `src/contracts/session.npk`: `CompileSession`, `DiagList`, `diag_push`. |
| `PORT-04` | `SourceManager` | `WP-06` | `src/source/` | `SourceMap`, Phase 1–2 single-pass `\`-`\n` logical cursor, `#line` table, `#pragma once` `(dev,inode)+sha256` cache (`(dev,inode)` through `src/source/file_identity.npk`, since `lib/nfs.npk` has no `stat`), `InternTable`. Types: `src/contracts/source.npk` (`SourceMap`, `FileEntry`, `LineNote`, `InternTable`). |
| `PORT-05` | `Preprocessor` | `WP-10` | `src/pp/` | Phase 3–4 `PpEngine`, persistent `HideSetTable`, corrected Prosser blue-paint expander, `#include_next`, `_Pragma`, `#embed`, 64-bit `#if`. Types: `src/contracts/pp.npk` (`PpEngine`, `MacroDef`, `HideSetTable`). |
| `PORT-06` | `CLexer` | `WP-14` | `src/lex/` | Phases 5–7 `PpToken` -> `CToken` converter, UTF-8/`u8`/`u`/`U`/`L` escapes, string concat, integer radix & suffix parser, float spelling & suffix check (the float's value comes from `WP-48`, `src/sema/softfloat.npk`). Types: `src/contracts/c_lex.npk` (`CToken`, `CTokKind`, literal payloads: 128-bit integer, 80-bit float bits). |
| `PORT-07` | `CanonicalTypes` | `WP-02` | `src/contracts/c_types.npk` | `QualType`, `CTypeKind`, `TypeDesc` (with `vla_len_slot` for variably modified types), `BitFieldSpec`, `MemberLayout`, `RecordLayout`, `integer_rank` (implemented by `WP-19`). |
| `PORT-08` | `CAstAndScopes` | `WP-16` | `src/parse/` | Four-namespace `ScopeTable`, 1-token-lookahead (`cur_tok` plus one peeked token) `typedef` Lexer-Hack resolver, inside-out declarator spiral, C17/C23 AST arena. Types: `src/contracts/c_ast.npk` (`DeclNode`, `StmtNode`, `ExprNode`, `DesignatorStep`, `CAstArena`, `ScopeTable`, and the per-expression type, value-category and inserted-conversion records written by sema). |
| `PORT-09` | `SemanticAnalyzer` | `WP-22` | `src/sema/` | Record/bit-field layout engine, UAC & lvalue decay checker, `_Generic`/`typeof`/`constexpr` evaluator, Designated Initializer Automaton. Types: `src/contracts/sema.npk` (`TypePool`, `TypedAst`, `ConstValue`, `ConstInit`). |
| `PORT-10` | `MidLevelCir` | `WP-02` | `src/contracts/cir.npk` | `CirOp`, `CirTerminator`, `CirInst`, `CirBlock`, `CirLocalSlot` contracts (AST->CIR builder implemented by `WP-26`). Round-2 additions: `CirFunc`, `CirGlobal`, `CirModule`, `CirSwitchCase`; ops `SIntToFp`, `UIntToFp`, `FpToSInt`, `FpToUInt`, `FNeg`, `Fence`, `AtomicRmwAnd`, `AtomicRmwOr`, `AtomicRmwXor`, `Intrinsic`, `LabelAddr`, `InlineAsm`; `TermIndirectBr`; `CirLinkage.AvailableExternally`; and an `int32` index into a pool of 128-bit constants for `ConstFloatBits` and 128-bit `ConstInt`. |
| `PORT-11` | `TargetAbiClassifier` | `WP-02` | `src/contracts/abi_sysv.npk` | `SysvClass`, `AbiPassMode`, `sysv_merge_classes`, `sysv_allocate_param` contracts (full aggregate/varargs lowerer in `WP-30`). |
| `PORT-12` | `Llvm20Emitter` | `WP-33` | `src/emit/` | Dual-sink deterministic LLVM `20.1.8` opaque-pointer `.ll` writer, bit-field/atomic/`ckd_*` intrinsics, `#dbg_declare` DWARF v5 emitter. Types: `src/contracts/emit.npk` (`IrWriter`). |
| `PORT-13` | `FreestandingHeaders` | `WP-37` | `include/ncc/` | 10 compiler-owned freestanding C17/C23 headers (`stddef.h`..`stdckdint.h`) + GNU system-header compatibility builtin table. |
| `PORT-14` | `ToolchainAndOracle` | `WP-40` | `driver/` | `ncc` POSIX/GCC CLI driver (`opt`/`llc`/`ld.lld`, header search, `musl`/`glibc` CRT discovery, `--nikos-verify`) + `tools/oracle/` differential test harnesses (`WP-43`). |

## 4. Deliberate `npkc` / Z3 / NIKOS Stress-Test Matrix

Because `ncc` is also a multi-round compiler verification vehicle for Nitpick itself, each `ncc` subsystem is designed to stress specific Nitpick language features and formal verification passes:

| Nitpick (`npkc`) Feature Under Test | How `ncc` Exercises It at Scale | Expected Compiler / Prover Bug Classes Caught |
| :--- | :--- | :--- |
| **`Rules<T>` + `limit<r_*>` + D-308 Vacant Values + Z3 `limit-subsume`** | `r_arena_idx`, `r_align_field` (`0..4096`) -> `r_align_nonzero` (`1..4096`), `r_bit_width` (`0..128`), `r_sysv_gp_avail` (`0..6`), `r_sysv_xmm_avail` (`0..8`) across thousands of layout/ABI calls. | Subsumption SMT encoding edge cases, compound-assignment write-point checks, borrow-through-pointer (`T->`) field rule enforcement. |
| **`decreases` Termination Checks (proven where Z3 can)** | Mandatory `decreases` clauses on Phase-2 splice loops, `SourceLoc` macro-expansion chain walks, declarator spiral unrolling, composite-type recursion, and `sysv_classify` field walks. | Off-by-one `DecreasesViolated` SMT obligations, signed `int64` subtraction overflow in variant expressions. |
| **`requires` / `ensures` / `old(...)` Function Contracts & `--elide`** | Pre/post-conditions on `SourceLoc` packing (in the seed), planned `InternTable` growth (`ensures result.index >= 1i32`) and planned `SysvRegBudget` monotonicity (`ensures budget.avail_gp <= old(budget.avail_gp)`) (neither is in the seed yet), to be cross-checked with and without `--elide nitpick.obligations` (no elided build has been run yet). | Unsound `llvm.assume` lowering under `--elide` (`-O0` vs `opt -O2` divergence!). |
| **Exhaustive `pick` over Large Tagged Enums (`50+` variants)** | `CKeywordKind` (`57` variants), `CPunctKind` (`49` variants), `CirOp` (`63` variants in the seed, `75` with the round-2 additions), `CTypeKind` (`28` variants). A `pick` over an `ncc` enum has no `(*)` arm unless a comment says why new variants are safe there (the seed's `integer_rank` has one, and so gives up this check). | `exhaust.npk` coverage bitset scaling, LLVM `switch` emission on wide enums, register pressure in large `pick` bodies. |
| **Second-Class Lexical Borrows (`T->`, `@x`) & `move(...)` Ownership** | `CompileSession->` passed through deep mutually-calling recursive-descent parser functions (`parse_expr`, `parse_decl`, `parse_stmt`, `parse_initializer`) while mutating `List<T>` arenas, under §1 law 4. | False-positive alias/escape rejections (`escape.npk`, `alias.npk`), dangling-view hazards on `List<T>` reallocation (avoided in `ncc`'s own code by §1 law 4). |
| **`NITPICK-REACH-002` `failsafe` & Zero-Trap User Input Requirement** | `ncc-core` enforces an architectural invariant: **fuzzing `ncc-core` with 100,000 malformed/mutated C files must produce `0` exit-code-`3` `failsafe` traps** (every C error returns structured `Result` / `DiagList` exit `1`). `04` §4.3 gives the rules on tree height, stack, heap, limited fields and loop caps that make this achievable. | Unexpected `DivOverflow` (e.g., C constant folding `INT64_MIN / -1`), `IntOverflow` (e.g., huge array `sizeof` `uint64` multiplication overflowing Nitpick's trapping integer arithmetic!), `ShiftRange` (e.g., folding `1 << 100`), `OutOfBounds`, `LimitViolated`, `StackExhausted`, or `HeapOom` traps. |
| **`NPK_HEAP_STATS` Deterministic Allocator Cost Gate** | Compiling `sqlite3.c` (~250k LOC) with `NPK_HEAP_STATS` set, tracking allocated bytes, exact allocation counts and peak live bytes (through `npkg`'s `cost` stage only if the Stage-0 spike shows `npkg` works for an outside project). The harness measures maximum RSS separately. | Quadratic string/list reallocations. |

## Revision log (round 2)

Findings not listed here do not touch this document. Citations of `*_REFERENCE`, `TCB` and `D-nnn` are to `nitpick/meta/specs/`; `lib/` is `nitpick/lib/`.

| Finding | Status | Where it went, and reason if not fully applied |
| :--- | :--- | :--- |
| N2, C3, ruling 2 | APPLIED | Freeze rule (hand-carry before the tag); §3 introduction and Summary Contract cells of `PORT-02`..`PORT-10` and `PORT-12`. Module names follow N2's table (`c_lex.npk`, not C3's `c_ctokens.npk`). C3's `imm_hi_i64` is replaced by the constant pool, as ruling 2 says. |
| N3, ruling 6 | APPLIED | §1 "Build layout"; vendored paths in §1.1 and §1.2; `cost`-stage caveat in §4. |
| N4, ruling 8 | APPLIED | §1.1 exits `1` and `3`; §4 zero-trap row; stored tree height in §2.1. The rules themselves belong in `04` §4.3. |
| N5, ruling 8 | APPLIED | §1 "Integer rules"; §4 zero-trap row (`CastRange` replaced by `ShiftRange`, `DivOverflow` attached to `INT64_MIN / -1`). |
| N6, ruling 7 | APPLIED | §4 `decreases` heading; `SysvRegBudget` marked planned. Under ruling 7 also: `InternTable` contract marked planned, the `--elide` cross-check marked not run, "formally verifiable" in §1 changed to a design goal, "Guarantee" in §4 changed to "Requirement". |
| N8, ruling 7 | APPLIED | §2.1 widths, `CToken` row, capacity counting, output cell, total and gate; §4 `NPK_HEAP_STATS` row (`WildLeak` and the leak claim removed). The new total is a hand estimate. |
| N9 | APPLIED | §1 law 4; §4 borrows row points to it. |
| N10, C16, ruling 3 | APPLIED | §3 `PORT-06` (float value from `WP-48`) and `PORT-10` (constant pool). |
| N11, ruling 6 | APPLIED | §1 "Build layout" (first pin `2165e9ad`). |
| N12 | APPLIED | §1.1 purity ending; §1.2 "Process and file rules"; §3 `PORT-04` (`file_identity.npk`). |
| N14 | PARTLY APPLIED | §1.1 exits `2` and `70`; §4 `pick` row (`(*)` arm rule). The other items change seed files, not this document. Payload enums are an open question (ruling 2). |
| N15 | APPLIED | `D-206` -> `D-067` in §1; `D-076` dropped in §1.1, together with the claim "identical to `npkc`", which I found no decision to support; `57` and `63` variants in §4 (recounted in the seed: correct); `ikos` instead of `ikos-pp` + `ikos-analyzer` in §1.2 step 6. |
| C4, ruling 4 | APPLIED | §3 `PORT-10` carries `LabelAddr`, `TermIndirectBr` and `InlineAsm`. The lowering rules and builtin list belong in `03`. |
| C7, ruling 5 | APPLIED | §3 `PORT-07` (`vla_len_slot`); `TypeDesc` width in §2.1. |
| C8 | APPLIED | §3 `PORT-02` (`PP_FLAG_PASTE_OP`). |
| C13 | APPLIED | §3 `PORT-08` and the `CToken` row in §2.1 (`cur_tok` plus one peeked token). |
| C15 | PARTLY APPLIED | §1.2: added flags, `llc` level, header search, link recipes, output rules. "Remove temporaries on signal" is not applied: Nitpick leaves `SIGINT` and `SIGTERM` at their default actions (TCB:774–776), and I found no handler facility for a program. The text says what is left behind. |

## Open questions (round 2)

- **UNSURE: `AbiAnnotatedCir`.** The §2 diagram gives it as `PORT-11`'s output, but neither the seed nor N2's table declares it. It needs a Stage-0 declaration, or the diagram should say that the ABI pass rewrites `CirModule` in place. `FileLoader` (§1.1) has no declaration either.
- **SETTLED by `05` §4.1: `WP-01` writes `session`, `source`, `pp` and `c_lex`; `WP-02` writes `c_ast`, `sema` and `emit`.** Original question: §3 keeps the round-1 owner WPs, because the checker compares them with `05`. `05` must assign the Stage-0 package that writes `session`, `source`, `pp`, `c_lex`, `c_ast`, `sema` and `emit`, and the two documents must agree.
- **UNSURE: on-demand `CToken` conversion.** The §2.1 budget relies on it. It follows from the one-token lookahead rule in `02` §1.2, but no document states that the lexer never builds a whole-unit list.
- **UNSURE: struct sizes and list growth.** `CToken` and the AST nodes are not declared yet, the other widths are hand-calculated, and the initial capacity of a `List<T>` is assumed. Scope, macro, hide-set and initializer tables are not counted. Measure with `#size_of` and `NPK_HEAP_STATS` in Stage 1.
- **UNSURE: the unpredictable temporary name.** I found no random-number function in the vendored libraries. Reading bytes from `/dev/urandom` is one option; a direct `getrandom` call would break N12's rule that only `file_identity.npk` issues a raw system call.
- **UNSURE: real memory exhaustion.** If the machine refuses memory below the documented caps, `HeapOom` reaches `failsafe` and exits `3`, although this is not a compiler defect. Decide whether it needs its own exit code.
- **UNSURE: `npkg` for an outside project.** `npkg test` and `npkg verify` are described for building the compiler itself (BUILD_REFERENCE:483–485). The Stage-0 spike must settle whether they, and the `cost` stage, work for `ncc`.
- **UNSURE: a `no-wild` flag.** The spec mentions it (BUILTIN_REFERENCE:387–388), but I could not confirm that `npkc` implements it, so §1.1 relies on a source search.
- **UNSURE: payload enums for `CirInst` and `TypeDesc` (N14).** This is an open design question under ruling 2. It should be decided before the freeze, since it changes the §2.1 widths.
