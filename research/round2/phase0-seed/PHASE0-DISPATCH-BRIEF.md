Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/phase0-seed/PHASE0-DISPATCH-BRIEF.md`

# Phase-0 Seed Dispatch Brief (`phase0-seed/`)

This directory contains the **`npkc`-compiled Phase-0 contract skeleton** for `ncc`. Every `.npk` file in `src/contracts/` has been compiled with the self-hosted Nitpick compiler (`npkc --extra-picky=no-wildx --obligations`), tested at both `-O0` and `opt -O2`, and observed to emit byte-identical LLVM `20.1.8` IR that links into a working x86_64 ELF binary. The compiler emitted 107 proof obligations; no solver result is recorded for any of them. The NIKOS step must be recorded with its log before `AT-03` is marked passed.

## 1. Frozen Contract Files (`READ-ONLY` Once `WP-05` Tags `v0.1.0-ncc-contracts`)

| Path | Frozen Port IDs | Contents & Stated Nitpick Invariants |
| :--- | :--- | :--- |
| `nitpick.toml` | — | Pinned LLVM `20.1.8` toolchain (`x86_64-unknown-linux-gnu`, full canonical `datalayout`, static closed-world flags, `nofile = 1024`). |
| `src/contracts/handles.npk` | `PORT-01` | 17 distinct single-word arena handle structs (`FileId`..`CirValId`) with slot-`0` `NONE` sentinels and D-308 vacant-safe `Rules<int32>` (`r_arena_idx`, `r_align_field`, `r_align_nonzero`, `r_bit_width`, `r_sysv_gp_avail`, `r_sysv_xmm_avail`). |
| `src/contracts/c_tokens.npk` | `PORT-02` | 64-bit `SourceLoc` physical (`>= 0`) vs virtual macro-expansion (`< 0`) encoding with `requires`/`ensures` contracts, `CSpan`, `ExpansionInfo`, `PpTokKind`, `CPunctKind`, `CKeywordKind`, and `PpToken`. |
| `src/contracts/c_types.npk` | `PORT-07` | 4-bit `QUAL_*` flags, `QualType`, `CTypeKind` (C17 + targeted C23 primitives, pointers, arrays, functions, nominal `struct`/`union`/`enum`), `TypeDesc`, `BitFieldSpec`, `MemberLayout`, `RecordLayout`, `qual_strip_top`, and `integer_rank`. |
| `src/contracts/cir.npk` | `PORT-10` | Mid-Level C IR (`CIR`) enums and structs (`CirLinkage`, `CirAtomicOrder`, `CirOp`, `CirTermKind`, `CirLocalSlot`, `CirInst`, `CirTerminator`, `CirBlock`). |
| `src/contracts/abi_sysv.npk` | `PORT-11` | System V AMD64 eightbyte classes (`SysvClass`), passing modes (`AbiPassMode`), total merger lattice (`sysv_merge_classes` `never fails`), and atomic register-budget tracker with `byval` rollback (`sysv_allocate_param` `never fails`). |
| `src/contracts/diag_catalog.npk` | `PORT-03` | `DiagSeverity`, `DiagSubsystem`, `NccDiagnostic`, and `npkc`-aligned exit codes (`0` OK, `1` C error, `2` CLI/IO, `3` compiler `failsafe` ICE). |
| `src/ncc_seed.npk` | `M0.0` Smoke | Self-test binary exercising all 6 contract modules and emitting a DWARF-v5-annotated LLVM `20.1.8` `int main(void) { return 42; }` module under `--emit-smoke-ret42`. |

## 2. Running Live Verification

```bash
bash phase0-seed/verify_seed.sh
```

Expected output across all 6 stages:
1. `npkc --extra-picky=no-wildx --obligations` compiles cleanly (`0` errors, `107` SMT-LIB2 obligation rows emitted).
2. `-O0` static Nitpick binary passes all contract & SysV ABI self-tests.
3. `opt -O2` + `llc -O2` static Nitpick binary passes all self-tests.
4. `-O0` and `-O2` compiler builds emit **byte-identical** `1,167`-byte LLVM `20.1.8` C IR (`cmp -s`).
5. `opt -O2` + `llc -O2 -relocation-model=pic` + `ld.lld` links the emitted C object against host glibc CRT (`Scrt1.o`, `crti.o`, `crtbeginS.o`, `-lc`, `crtendS.o`, `crtn.o`) and executes with exit code `42`.
6. `ikos` (`NIKOS`) verifies the emitted DWARF-v5-annotated LLVM `20.1.8` C module as `SAFE` (`0` warnings, `0` unsafe checks).

## 3. Worker Handoff Rules

1. **Zero edits to `src/contracts/*.npk` inside Tracks A–H**: If a track discovers a missing enum variant or struct field, file a numbered Contract Change Request (`CCR-NNN.md`) for Coordinator merge before modifying `src/contracts/`.
2. **D-308 Vacant-Value Rule (`NITPICK-TYPE-077`)**: Any `Rules<T>` attached to a struct field **must** admit `0` (the vacant aggregate value). Enforce positive/non-zero narrowing (`r_align_nonzero`) on function parameter boundaries. Field writes are `limit` obligations. Calls into a narrowed parameter are `limit-subsume` obligations. Either one keeps its run-time check until Z3 discharges it.
3. **D-163 Fallible Call Rule (`NITPICK-TYPE-042`)**: `drop` and `raw` (`_!`) are permitted **only** on `never fails` callees. Handle fallible callees explicitly via `Result<T>`, `relay`, `?! ECode`, or `?| default`.
4. **Qualified Enum Patterns (`NITPICK-RESOLVE-002`)**: Always write `(EnumType.Variant)` inside `pick (x)` arms over user-defined enums.
5. **No `(*)` arm** in a `pick` over an ncc enum unless a comment says why new variants are safe there.
