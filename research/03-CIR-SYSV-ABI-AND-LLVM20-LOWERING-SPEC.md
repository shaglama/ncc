Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/03-CIR-SYSV-ABI-AND-LLVM20-LOWERING-SPEC.md`

# 03 — Mid-Level C IR (`CIR`), System V AMD64 ABI Classifier, LLVM `20.1.8` Opaque-Pointer Lowering, Headers & `NIKOS` Bridge

This specification governs **Track D (`src/cir/`, `PORT-10`)**, **Track E (`src/abi/`, `PORT-11`)**, **Track F (`src/emit/`, `PORT-12`)**, and **Track G (`include/ncc/` + `driver/`, `PORT-13` & `PORT-14`)**. Every LLVM IR snippet and `ld.lld` command below has been empirically verified against LLVM `20.1.8`, `ld.lld` `20.1.8`, Debian 12 `glibc` CRT, and `NIKOS` (`ikos`).

## 1. Mid-Level C IR (`CIR`, `src/cir/`, `PORT-10`, `WP-26`..`WP-29`)

### 1.1 Why Lower Typed AST to `CIR` Before LLVM IR
Emitting LLVM IR directly from a C AST forces one module to simultaneously juggle lvalue-vs-rvalue decay, single-evaluation compound assignments, bit-field masking, short-circuit control-flow merges, Duff's device `switch` jump-ins, and SysV AMD64 struct coercion. `CIR` (`src/contracts/cir.npk`) isolates pure C execution semantics in a small, verifiable 3-address basic-block IR:

1. **Explicit `LValue` vs `RValue` Lowering**:
   - `lower_lvalue(expr) -> CirLVal`:
     - `PlainAddr { addr_val: CirValId, ty: QualType, align: int32 }`
     - `BitFieldAddr { unit_addr: CirValId, unit_ty: QualType, align: int32, spec: BitFieldSpec }`
   - **Compound Assignment (`*p++ += rhs`)**:
     1. `lv = lower_lvalue(*p++)` — evaluates `p++` **exactly once**, yielding fixed `addr_val`!
     2. `old_v = emit_load_lval(lv)`
     3. `rhs_v = lower_rvalue(rhs)`
     4. Promote `old_v` and `rhs_v` to common UAC computation type `T_comp` (`C17 §6.5.16.2p3`), compute `sum_comp`, cast back to `lv.ty` (with `_Bool` normalization `!= 0` if `lv.ty` is `Bool`!), and `emit_store_lval(lv, result_v)`.
2. **Entry-Block `CirLocalSlot` Hoisting**:
   - Every local variable, parameter shadow slot (`%arg.addr`), block-scope compound literal, and short-circuit (`&&`, `||`, `?:`) merge temporary allocates a `CirLocalSlot` hoisted into `%entry`. Zero `alloca`s ever appear inside loop or branch blocks (preventing stack-overflow-in-loop bugs, identical to `npkc`'s `IrWriter` 1.0.9a invariant!).
   - At `-O1`/`-O2`, LLVM `20.1.8` `opt -passes='default<O2>'` runs `mem2reg` and `sroa` to lift all non-address-taken `%entry` `alloca`s into optimal SSA `phi` registers automatically.
3. **Bit-Field Storage-Unit Layout & RMW Lowering (`SysV AMD64 §3.1.2`)**:
   - Track `(cur_bit_offset: int64, max_align: int32)` across `struct` members:
     - **Zero-width bit-field (`T : 0;`)**: Round `cur_bit_offset` up to `alignof(T) * 8` (does **not** increase `struct` `max_align` unless named, per SysV AMD64 psABI!).
     - **Named / unnamed non-zero bit-field (`T name : W;`)**: Let `U_bits = sizeof(T) * 8`, `A_bits = alignof(T) * 8`. In SysV AMD64, if `(cur_bit_offset / A_bits) != ((cur_bit_offset + W - 1) / A_bits)` (straddles an `alignof(T)` storage unit boundary!), advance `cur_bit_offset` up to the next multiple of `A_bits` (unless `__attribute__((packed))`). Named bit-fields update `max_align = max(max_align, alignof(T))`.
     - Record `byte_offset = (cur_bit_offset / A_bits) * alignof(T)` and `bit_offset_in_unit = cur_bit_offset % A_bits`.
   - **Unsigned Extraction (`W` bits at offset `B` in `iU`)**: `lshr iU %u, B` -> `and iU %s, ((1 << W) - 1)`.
   - **Signed Extraction (`W` bits at offset `B` in `iU`)**: `shl iU %u, (U - B - W)` -> `ashr iU %s, (U - W)`.
   - **Write RMW**: `load iU` -> `and iU %old, ~(((1 << W) - 1) << B)` -> `or` with `((val & ((1 << W) - 1)) << B)` -> `store iU`.

## 2. System V AMD64 psABI Classification & `va_arg` Lowering (`src/abi/`, `PORT-11`, `WP-30`..`WP-32`)

### 2.1 Why Explicit Frontend ABI Lowering Is Mandatory
LLVM's `x86_64` code generator does **not** classify C `struct`/`union` parameters according to the System V AMD64 psABI. Emitting `define %struct.Vec3 @f(%struct.Vec3 %v)` in `.ll` passes individual fields in wrong register combinations and breaks ABI compatibility with `glibc`, `musl`, `clang`, and `gcc`.

### 2.2 Complete Eightbyte Classification Algorithm (`src/contracts/abi_sysv.npk` + `src/abi/sysv_x86_64.npk`)
For any complete aggregate `T` of size `S = sizeof(T)`:
1. **Fast Cutoffs**:
   - `S == 0` -> `PassIgnore`.
   - `S > 16` (excluding vector extensions) OR `T.has_unaligned_field` (`__attribute__((packed))` unaligned member) -> **`MEMORY`** (`PassByValStack` for parameters, `PassHiddenSret` for returns).
2. **Partition into `N = (S + 7) / 8` Eightbytes (`N ∈ {1, 2}`)**:
   - Initialize `eb[0] = SysvClass.NoClass`, `eb[1] = SysvClass.NoClass`.
   - Walk every leaf scalar / bit-field member of `T` (recursing into nested `struct`/`union` members at accumulated `bit_off`):
     - Determine leaf class:
       - `_Bool`, integers `<= 64b`, pointers, enums -> `[Integer]`
       - `__int128` / `_BitInt(65..128)` -> `[Integer, Integer]`
       - `float`, `double`, `_Complex float` -> `[Sse]`
       - `_Complex double` -> `[Sse, Sse]`
       - `long double` (80-bit `x86_fp80`, 16B padded) -> `[X87, X87Up]`
       - `_Complex long double` (32B) -> `[ComplexX87]` (returns in `st(0)`+`st(1)`, passes in `MEMORY`!)
     - For each eightbyte `k ∈ {0, 1}` touched by `[bit_off .. bit_off + leaf_bits - 1]`:
       `eb[k] = raw sysv_merge_classes(eb[k], leaf_class[k_local])` (verified total function in `phase0-seed/src/contracts/abi_sysv.npk`!).
3. **Post-Merger Cleanup (`SysV psABI §3.2.3p5`)**:
   - If `eb[0] == Memory || eb[1] == Memory` -> force `MEMORY`.
   - If `eb[1] == X87Up && eb[0] != X87` -> force `MEMORY` *(Note: for **return values**, `[X87, X87Up]` returns directly as `x86_fp80` in `%st(0)`, whereas for **parameters**, `x86_fp80` is passed on the stack in `MEMORY`!)*.
   - If `eb[1] == SseUp && eb[0] != Sse` -> rewrite `eb[1] = Sse`.
4. **Atomic Register-Budget Walk Across Function Signature**:
   - Classify return type first: if return is `MEMORY`, set `ret_mode = PassHiddenSret` and initialize `budget = sysv_budget_init(true)` (`avail_gp = 5` because `%rdi` holds `sret`, `avail_xmm = 8`); else `sysv_budget_init(false)` (`avail_gp = 6, avail_xmm = 8`).
   - For each parameter left-to-right, call `sysv_allocate_param(@budget, candidate)`:
     - If `candidate.gp_cost <= budget.avail_gp && candidate.xmm_cost <= budget.avail_xmm`, commit register deduction.
     - Otherwise **atomically roll back** the entire parameter to `PassByValStack` (`ptr byval(%struct.T) align N`) leaving remaining GP/XMM registers available for subsequent scalar arguments!

### 2.3 Exact LLVM `20.1.8` Coercion Table (Parameters & Returns)

| Eightbyte Tuple `(eb[0], eb[1])` | Size `S` | LLVM `20.1.8` Parameter Signature | LLVM `20.1.8` Return Signature | Caller / Callee Coercion Lowering |
| :--- | :--- | :--- | :--- | :--- |
| `(Integer, NoClass)` | `1..8 B` | `i8` / `i16` / `i32` / `i64` (round `3B->i32` or `i24`, `5..8B->i64`; load safely via `memcpy` into 8B scratch slot!) | Same (`i8`/`i16`/`i32`/`i64`) | Copy `S` bytes between `%struct.T` `alloca` and `i64` scratch `alloca` via `@llvm.memcpy.p0.p0.i64` (avoids OOB load past 3B/5B struct end!). |
| `(Sse, NoClass)` | `4 B` | `float` | `float` | `load float, ptr %slot` |
| `(Sse, NoClass)` | `8 B` | `double` (or `<2 x float>` if two `float`s) | `double` / `<2 x float>` | `load double, ptr %slot` |
| `(Integer, Integer)` | `9..16 B` | `i64 %a.0, i64 %a.1` (flattened 2 params) | `{ i64, i64 }` | Copy `S` bytes via 16B `{ i64, i64 }` `alloca` + `extractvalue`/`insertvalue`. |
| `(Integer, Sse)` | `9..16 B` | `i64 %a.0, double %a.1` | `{ i64, double }` | 16B `{ i64, double }` `alloca` coercion slot. |
| `(Sse, Integer)` | `9..16 B` | `double %a.0, i64 %a.1` | `{ double, i64 }` | 16B `{ double, i64 }` `alloca` coercion slot. |
| `(Sse, Sse)` | `9..16 B` | `double %a.0, double %a.1` | `{ double, double }` | 16B `{ double, double }` `alloca` coercion slot. |
| `(X87, X87Up)` (`long double`) | `16 B` | `x86_fp80` (LLVM passes on stack per triple) | `x86_fp80` (`%st(0)`) | Native LLVM `x86_fp80`. |
| `MEMORY` | Any (`>16 B` or spilled) | `ptr byval(%struct.T) align A %arg` (`A = max(8, alignof(T))`) | Hidden 1st param: `ptr dead_on_unwind noalias writable sret(%struct.T) align A %sret`, return `void` | Caller allocates `%tmp = alloca %struct.T, align A` and passes `ptr %tmp`. |

### 2.4 Exact x86_64 `__builtin_va_list` & Inline `va_arg(ap, T)` Codegen (`WP-31`)
`typedef struct __va_list_tag __builtin_va_list[1];` (`sizeof == 24`, `align == 8`):
```llvm
%struct.__va_list_tag = type { i32, i32, ptr, ptr }
; field 0: gp_offset (bytes 0..47 in reg_save_area; 1 GP fits if <= 40, 2 GP fit if <= 32)
; field 1: fp_offset (bytes 48..175 in reg_save_area; 1 XMM fits if <= 160, 2 XMM fit if <= 144, step +16!)
; field 2: overflow_arg_area (8B-aligned stack cursor)
; field 3: reg_save_area (176B register save buffer populated by LLVM prologue on @llvm.va_start.p0)
```
- **Intrinsics**: `call void @llvm.va_start.p0(ptr %ap)` (note: 1 argument even for C23 `va_start(ap)`!), `call void @llvm.va_end.p0(ptr %ap)`, `call void @llvm.va_copy.p0(ptr %dst, ptr %src)`.
- **Inline `va_arg(ap, T)` rules**:
  1. Classify `T` via §2.2:
     - If `MEMORY` (e.g., `sizeof(T) > 16`): load directly from `overflow_arg_area`! First align `overflow_arg_area` up to `max(8, alignof(T))`, read `T`, and advance `overflow_arg_area` by `((sizeof(T) + 7) & -8)`.
     - If 1 or 2 registers (`need_gp ∈ {0..2}`, `need_xmm ∈ {0..2}`): test **both** `gp_offset <= 48 - 8*need_gp` (when `need_gp > 0`) **and** `fp_offset <= 176 - 16*need_xmm` (when `need_xmm > 0`).
       - **In-register branch**: copy GP eightbytes from `reg_save_area + gp_offset` (advancing `gp_offset += 8 * need_gp`) and SSE eightbytes from `reg_save_area + fp_offset` (advancing `fp_offset += 16 * need_xmm` — note each XMM save slot is **16 bytes**, whereas inside the C struct two `double`s are 8 bytes apart, so copy each SSE eightbyte separately into a 16B scratch `%coerce` slot!).
       - **On-stack branch**: align `overflow_arg_area` up to `max(8, alignof(T))`, copy `sizeof(T)` bytes, advance `overflow_arg_area` by `((sizeof(T) + 7) & -8)`.

### 2.5 Secondary Target Hook: `aarch64-unknown-linux-gnu` (`AAPCS64`, `WP-32`)
`TargetAbiKind.AArch64Pcs` swaps only `src/abi/aapcs64.npk`:
- Plain `char` is **`unsigned`** by default (`CTypeKind.Char -> is_unsigned = true` when target is `AArch64Pcs`!).
- `long double` is IEEE-754 `fp128` (`16 B`, `align 16`).
- Hidden `sret` passes in dedicated register `x8` (LLVM `sret(%struct.T)` on `aarch64-unknown-linux-gnu` maps to `x8` automatically and consumes **0** of the 8 `x0..x7` GP arg registers!).
- **Homogeneous Floating-Point Aggregate (HFA)**: Any aggregate of `1..4` identical `float`, `double`, or `fp128` fields (`struct Vec4 { float x, y, z, w; }`) passes in `[4 x float]` (`v0..v3`).
- Non-HFA aggregates `<= 16 B` coerce to `i64` or `[2 x i64]`; `> 16 B` pass by caller-allocated temporary copy pointer (`ptr` to copy, **not** `byval` on AAPCS64!).

## 3. LLVM `20.1.8` Opaque-Pointer & DWARF v5 Emission (`src/emit/`, `PORT-12`, `WP-33`..`WP-36`)

1. **Pinned Module Header (Identical to `npkc` `nitpick.toml` D-322)**:
   ```llvm
   target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-i128:128-f80:128-n8:16:32:64-S128"
   target triple = "x86_64-unknown-linux-gnu"
   ```
2. **Strict LLVM 20 Opaque-Pointer Syntax**:
   - All pointers are `ptr` (never `i32*` or `void ()*`).
   - Function calls carry explicit return type (and full `(ptr, ...)` prototype ONLY on variadic calls):
     - Fixed: `%r = call i32 @add(i32 %a, i32 %b)`
     - Variadic: `%n = call i32 (ptr, ...) @printf(ptr @.str.0, i32 %r)`
     - Indirect function pointer `%fp`: `%r = call i32 %fp(i32 %a)`
   - Signed C integer arithmetic: in ISO C, signed overflow is UB, whereas unsigned wraps (`mod 2^N`). Default `ncc` emits `nsw` on signed `add`/`sub`/`mul`/`shl` under `-O1..O3` **unless** `-fwrapv` is passed (recommend supporting `-fwrapv` cleanly by omitting `nsw`, which DOOM and legacy systems code rely on!).
   - **Strict Aliasing**: Default to safe `-fno-strict-aliasing` (no TBAA `!tbaa` metadata emitted unless `-fstrict-aliasing` is explicitly passed) so C union/pointer type-punning never silently miscompiles under `opt -O2`.
3. **LLVM 20 Debug Records (`#dbg_declare`) & NIKOS Requirement (`WP-36`)**:
   - LLVM `20.1.8` replaced legacy `call void @llvm.dbg.declare(...)` intrinsics with non-instruction debug records indented by 4 spaces after the `alloca` / `store`:
     ```llvm
       %x.addr = alloca ptr, align 8
       store ptr %p, ptr %x.addr, align 8
         #dbg_declare(ptr %x.addr, !14, !DIExpression(), !15)
     ```
   - **Why this is load-bearing for `NIKOS`**: Under LLVM 20 opaque pointers, `ikos-llvm-to-ar` recovers C pointer pointee types (`DIDerivedType(tag: DW_TAG_pointer_type, baseType: !10, size: 64)`) directly from DWARF metadata! Therefore `ncc -g` and `ncc --nikos-verify` **must** emit complete `!DIDerivedType` / `!DICompositeType` graphs for all pointers, arrays, and structs.

## 4. Freestanding Headers, Host CRT Linker & `--nikos-verify` (`Track G`, `WP-37`..`WP-41`)

### 4.1 10 Compiler-Owned Headers (`include/ncc/*.h`, `WP-37`)
Searched **before** `/usr/include` so `ncc` controls compiler-coupled types (`va_list`, `offsetof`, atomics, `ckd_*`):
1. `stddef.h` (`size_t`, `ptrdiff_t`, `wchar_t`, `max_align_t`, `NULL`, `nullptr_t` in C23, `offsetof(T, m) -> __builtin_offsetof(T, m)`)
2. `stdint.h` (exact/least/fast `8..64` typedefs & limits; delegates `#include_next <stdint.h>` when hosted if desired, or self-contained LP64 definitions)
3. `stdbool.h` (`bool`, `true`, `false`, `__bool_true_false_are_defined`)
4. `stdarg.h` (`va_list -> __builtin_va_list`, `va_start`, `va_arg`, `va_end`, `va_copy`)
5. `limits.h` (`CHAR_BIT 8`, `SCHAR_*`, `UCHAR_MAX`, `SHRT_*`, `INT_*`, `LONG_*`, `LLONG_*`, `MB_LEN_MAX 16` + `#include_next <limits.h>` when hosted for `PATH_MAX`!)
6. `float.h` (IEEE-754 `FLT_*`, `DBL_*`, x87 80-bit `LDBL_*` on x86_64 vs binary128 on AArch64, `FLT_ROUNDS`)
7. `stdalign.h` (`alignas`, `alignof`)
8. `stdnoreturn.h` (`noreturn -> _Noreturn`)
9. `stdatomic.h` (`memory_order`, `atomic_flag`, `atomic_*` typedefs, `__c11_atomic_*` / `__atomic_*` generic builtins)
10. `stdckdint.h` (C23 `ckd_add`, `ckd_sub`, `ckd_mul`)

### 4.2 Predefined Target Macros & System-Header Compatibility Surface (`WP-38`)
- **ISO & LP64 Predefines**: `__STDC__=1`, `__STDC_HOSTED__=1` (`0` under `-ffreestanding`), `__STDC_VERSION__=201710L` (`202311L` under `-std=c23`), `__STDC_NO_VLA__=1` (until optional VLA stage), `__STDC_NO_COMPLEX__=1` (until optional complex stage), `__LP64__=1`, `__x86_64__=1`, `__amd64__=1`, `__linux__=1`, `__unix__=1`, `__ELF__=1`, `__BYTE_ORDER__=__ORDER_LITTLE_ENDIAN__`, `__SIZEOF_POINTER__=8`, `__SIZEOF_LONG__=8`, `__SIZEOF_INT__=4`, `__NCC__=1`.
- **Parsing Debian 12 / Linux Mint `glibc` `/usr/include/*.h` cleanly**:
  - Define `__GNUC__=4`, `__GNUC_MINOR__=2`, `__GNUC_PATCHLEVEL__=1` (the minimal GCC 4.2 compatibility floor used by Clang/`chibicc`/`slimcc` so `glibc`'s `<sys/cdefs.h>` activates clean ANSI/attribute macros instead of broken K&R fallbacks!) paired with:
    - Keywords: `__extension__`, `__restrict`/`__restrict__`, `__inline`/`__inline__`, `__const`/`__const__`, `__volatile`/`__volatile__`, `__signed__`, `__typeof__`, `__alignof__`, `__asm`/`__asm__`.
    - Builtins: `__builtin_va_list`, `__builtin_va_start`, `__builtin_va_end`, `__builtin_va_copy`, `__builtin_va_arg`, `__builtin_offsetof`, `__builtin_bswap16/32/64`, `__builtin_clz/clzl/clzll`, `__builtin_ctz/ctzl/ctzll`, `__builtin_popcount/popcountll`, `__builtin_expect`, `__builtin_constant_p` (evaluates constant integer expressions to `1`, runtime expressions to `0`), `__builtin_types_compatible_p`, `__builtin_choose_expr`, `__builtin_unreachable`, `__builtin_trap`, `__builtin_huge_val`/`f`/`l`, `__builtin_inf`/`f`/`l`, `__builtin_nan`/`f`/`l`, `__builtin_fabs`/`f`/`l`.

### 4.3 Empirically Verified `ld.lld` `20.1.8` CRT Link Recipes (`driver/ncc.npk`, `WP-40`)
- **Host `glibc` Dynamic PIE (Verified Live on Debian 12 x86_64)**:
  Probe `/usr/lib/gcc/x86_64-linux-gnu/<highest-ver>/crtbeginS.o` via `lib/nfs.npk` `dir_list` (no `gcc` subprocess needed at runtime!):
  ```bash
  ld.lld --hash-style=gnu --eh-frame-hdr -m elf_x86_64 -pie \
    -dynamic-linker /lib64/ld-linux-x86-64.so.2 \
    -o <out> \
    /usr/lib/x86_64-linux-gnu/Scrt1.o \
    /usr/lib/x86_64-linux-gnu/crti.o \
    /usr/lib/gcc/x86_64-linux-gnu/<VER>/crtbeginS.o \
    <user_objs.o...> \
    -L/usr/lib/gcc/x86_64-linux-gnu/<VER> \
    -L/usr/lib/x86_64-linux-gnu -L/lib/x86_64-linux-gnu \
    <user_-l_flags...> -lc -lgcc --as-needed -lgcc_s --no-as-needed \
    /usr/lib/gcc/x86_64-linux-gnu/<VER>/crtendS.o \
    /usr/lib/x86_64-linux-gnu/crtn.o
  ```
  *(Note: omit `--build-id=uuid` under `--deterministic` so repeated `ncc` builds remain 100% bit-for-bit reproducible!)*
- **`musl` Static & Dynamic PIE (`--libc=musl`)**:
  ```bash
  # Static musl (-static --libc=musl):
  ld.lld -m elf_x86_64 -static -o <out> \
    /usr/lib/x86_64-linux-musl/crt1.o \
    /usr/lib/x86_64-linux-musl/crti.o \
    <user_objs.o...> -L/usr/lib/x86_64-linux-musl -lc \
    /usr/lib/x86_64-linux-musl/crtn.o
  ```

### 4.4 `--nikos-verify` Static Soundness Pipeline (`WP-41`)
Because `ncc` emits native LLVM `20.1.8` `.ll` with DWARF v5 `#dbg_declare` records, `ncc --nikos-verify foo.c` feeds user C programs straight into `NIKOS` **without touching `clang`**:
1. Run `ncc-core -g -O0 foo.c -o /tmp/ncc_<pid>.ll` (emitting full `!DIType` & `#dbg_declare` records, zero `optnone`).
2. Invoke `ikos /tmp/ncc_<pid>.ll -a=boa,dbz,nullity,prover,uva,sio,shc,pcmp,sound,fca,dca,dfa,uaf -d=interval --proc=inter -o /tmp/ncc_<pid>.db` (or `--smt-discharge` when NIKOS v2.6.0 Z3 refinement is requested!).
3. Export `ikos-report -f sarif /tmp/ncc_<pid>.db` if `--sarif <out.sarif>` was passed, mapping `NIKOS` check rows back to `ncc`'s `SourceMap` macro expansion traces!
