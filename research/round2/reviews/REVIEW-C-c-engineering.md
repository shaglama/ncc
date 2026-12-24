**Verdict: yes with fixes.** The architecture, the ABI approach and the test oracles are sound. As written, though, the plan would silently miscompile some legal initializers, and its own milestones (Lua, xxHash, `c-testsuite` 220/220, the chibicc bootstrap) cannot pass. The Stage 1 gate also depends on work scheduled in Stages 2 and 3, and the "frozen" contracts omit the token, AST and module types that most tracks share. Fix findings 1–12 before tagging `v0.1.0-ncc-contracts`.

Paths are relative to `ncc-research/`; `05:67` means line 67 of the file starting `05-`. I cite C11 N1570 for text I read online. I believe C17 uses the same clause numbers for these passages, but I did not compare the two texts.

# FINDINGS

## 1. BLOCKER: the initializer automaton drops values

**Where:** `02` §4.1 steps 2 and 3, lines 124 and 128.

**The plan says:**
- "`.m` on `Union`: **first** delete all existing `InitPatch` entries lying inside `[union_byte_offset .. union_byte_offset + sizeof(union))`"
- "Remove any previously recorded `InitPatch` overlapping the target leaf's byte/bit range"

**Evidence:** N1570 6.7.9p19 says an initializer overrides "any previously listed initializer for the same subobject". The two rules break this in opposite directions.

- **Deletes too much.** Each `.m` walk through a union deletes everything in it, even when that member is already active:
  ```c
  struct V { union { struct { int x, y; }; long all; }; };
  struct V v = { .x = 1, .y = 2 };      // the plan yields x == 0
  ```
- **Deletes too little.** A later braced list replaces the whole subobject, but the plan removes only the leaves it rewrites:
  ```c
  struct P { int a, b; } p[1] = { [0].a = 1, [0] = { .b = 2 } };  // a must be 0; the plan leaves 1
  ```

**FIX:** replace the `Union` bullet at line 124 with:

> - `.m` on `Union`: look up the active member recorded for this union object. If there is none, record `m`. If it is `m`, keep all existing patches. If it is a different member, delete every `InitPatch` inside the union's byte range, then record `m`. Members reached through anonymous structs count as the enclosing union member.

Add to step 3:

> - **Whole-subobject overwrite**: when the initializer for a subobject is a braced list, a string literal, or an expression of the subobject's own struct/union type, first delete every `InitPatch` in that subobject's full byte range and clear the active-member records inside it. Then process the new initializer. Members it does not mention are zero (C17 §6.7.9p19, p21).

Add both examples to `AT-14`.

## 2. BLOCKER: Stage 1 depends on Stage 2 and 3 work

**Where:** `05` §3 line 35; `05` §4 lines 64–84.

**The plan says:** Stage 1 (`WP-06`..`WP-18`, `WP-33`, `WP-39`, `WP-40`, `WP-42`) delivers "basic scalar `CIR`/LLVM-20 emission + `ncc` CLI driver linking scalar/control-flow C programs (`M0`+`M1`, `100` micro-tests…)".

**Evidence:** compiling `return 1+2;` needs all of these:

| Needed | Package | Stage |
|---|---|---|
| Type pool, conversions, expression checking, constant evaluation, statements | `WP-19`, `21`, `22`, `23`, `25` | 2 |
| CIR builder and lowering | `WP-26`, `27`, `28` | 2 |
| "Opaque-`ptr` instruction & call-site coercion emitter" | `WP-35` | **3** |

- `WP-39` (Stage 1) consumes `PORT-09` and `PORT-13`, and `WP-40` (Stage 1) consumes `PORT-13`. Both ports are provided in Stage 2.
- Stage 2 promises Rung 1 libraries, but `WP-30`, `WP-31` and `WP-35` are in Stage 3.
- Stage 3 promises `c-testsuite` 220/220, but its runner is `WP-44` in Stage 4.
- `check_ncc_plan.py` calls this check a "DAG" but never tests order (`check_ncc_plan.py:193-287`).
- `WP-35` provides `NONE`, so even an order check would not see that others need it.

**FIX:** replace the stage membership in `05` §3, and the Stage column in §4, with:

> - **Stage 1 — scalar compiler (`M0`, `M1`)**: `WP-06`..`WP-19`, `WP-21`..`WP-23`, `WP-25`..`WP-29`, `WP-33`, `WP-35`, `WP-37`..`WP-40`, `WP-42`. Scope of the later-track packages is limited to integer and pointer scalars, direct calls with at most 6 integer arguments, and variadic *calls* to `printf`.
> - **Stage 2 — aggregates, ABI and varargs (`M2`, `M3`, Rung 1)**: `WP-20`, `WP-24`, `WP-30`, `WP-31`, `WP-34`, `WP-43`, plus the remaining scope of `WP-22`, `WP-27`, `WP-35`. String-literal globals from `WP-34` land first, in Stage 1.
> - **Stage 3 — conformance (`M4`, Rung 2)**: `WP-36`, `WP-41`, the `c-testsuite` and torture runners of `WP-44`, and optionally `WP-32`.
> - **Stage 4 — scale**: the fuzzers of `WP-44`, and `WP-45`.

Insert this after the WP loop in `check_cross_doc_dag()` (I have not run it):

```python
    stage_of = {r[0]: int(re.search(r"Stage (\d)", r[1]).group(1)) for r in wp_rows}
    for r in wp_rows:
        for cp in re.findall(r"PORT-\d{2}", r[5].split("->", 1)[0]):
            assert stage_of[port_owners_00[cp]] <= stage_of[r[0]], \
                f"{r[0]} (Stage {stage_of[r[0]]}) consumes {cp} from a later stage"
```

Also list work-package dependencies directly (`Depends on: WP-nn`), because many packages that others need are marked `-> NONE`.

## 3. BLOCKER: the frozen contracts omit the most widely shared types

**Where:** `phase0-seed/src/contracts/`; `00` line 9; `05` line 20.

**The plan says:** the contracts are "**READ-ONLY** across concurrent Tracks A–H".

**Evidence:** a search of the contract files finds no `CToken`, AST node, `CirFunc` or `CirModule`. The plan names `CToken` as `PORT-06`'s output (`00:117`) and `CirModule` as `PORT-10` (`00:70`). The AST is owned by `WP-15`, which provides `NONE`, yet the parser, sema and CIR builder all read it. `WP-03` cannot mock types that do not exist.

`cir.npk` cannot express C as specified:

| Missing or wrong | Why C needs it |
|---|---|
| Integer↔float conversion ops (only `IntCast`, `FloatCast`) | `(double)i`, `(int)d`, signed and unsigned |
| `FNeg` | `0.0 - x` gives the wrong sign for `-0.0`, which Rung 3 tests |
| Fence; atomic and/or/xor | C17 §7.17.4 and §7.17.7.5 |
| Bit-count, byte-swap and trap ops | `WP-38` lowers them, but CIR cannot carry them |
| 80-bit and 128-bit constants (only `int64:imm_i64`) | `long double`, `__int128` |
| `available_externally` linkage | `02:151` requires it |
| Thread-local flag, visibility, alias, section | `KwThreadLocal` exists, but the plan has no lowering for it |
| Global variables with initializer bytes and relocations | every static initializer |

`PpTokKind` also has no kind for other characters. C17 §6.4p1 makes any other non-white-space character a valid preprocessing token, so `#define S(x) #x` with `S(@)` is legal.

**FIX:** add to Stage 0, and do not tag before it is done:

> - `src/contracts/c_ctokens.npk`: `CToken` with kind, keyword, punctuator, `SymId`, constant value (128-bit integer or 80-bit float bits), string-pool index, type and `CSpan`.
> - `src/contracts/c_ast.npk` (moved from `WP-15`): all `Decl`/`Stmt`/`Expr` nodes, plus the per-expression type, value category and inserted-conversion records written by sema.
> - `cir.npk` additions: `SIntToFp`, `UIntToFp`, `FpToSInt`, `FpToUInt`, `FNeg`, `Fence`, `AtomicRmwAnd`, `AtomicRmwOr`, `AtomicRmwXor`, `Intrinsic` (with an intrinsic enum), `LabelAddr`, `InlineAsm`; `imm_hi_i64` in `CirInst`; `TermIndirectBr`; `CirLinkage.AvailableExternally`; and the structs `CirFunc`, `CirGlobal` (linkage, TLS, visibility, alias, section, alignment, bytes, relocations) and `CirModule`.
> - `PpTokKind.Other` for any non-white-space character that forms no other token.
>
> **Freeze rule**: tag only after one engineer has carried `int main(void){return 1+2;}` and one struct-returning function through every contract by hand.

## 4. BLOCKER: Lua, xxHash, SQLite and musl need features the plan excludes

**Where:** `03` line 149; `04` lines 27, 74, 76, 77; `05` line 26.

**The plan says:** define `__GNUC__=4`; exclude "computed `&&label` gotos"; "reject register-constraint inline `asm` with `NCC-SYN-091`".

**Evidence:** defining `__GNUC__` makes real code use GNU features.

- **Lua 5.4.7** `lvm.c` sets `LUA_USE_JUMPTABLE 1` under `#if defined(__GNUC__)`. `ljumptab.h` then uses `goto *disptab[x];` and `&&L_OP_MOVE`. Rung 3 fails to compile.
- **xxHash 0.8.2** defines `XXH_COMPILER_GUARD(var)` as `__asm__("" : "+r" (var))` under `__GNUC__`. `XXH3_len_129to240_64b` uses it with no enclosing SIMD condition. Rung 1 fails.
- **SQLite** `sqlite3MemoryBarrier` calls `__sync_synchronize()` when `GCC_VERSION>=4001000`. That builtin is not in the list at `03:151`.
- **musl 1.2.5** `syscall_arch.h` uses `"syscall" : "=a"(ret) : "a"(n), "D"(a1)`, and a local register variable bound to `r10`.

Dropping `__GNUC__` is not a safe way out. glibc's `sys/cdefs.h:444-445` then defines `__attribute__(xyz)` as nothing, so a user's `packed` attribute would silently vanish.

**FIX:** delete item 1 of `05` §2.3 and add to `03` §1.1:

> 4. **Labels as values** (required because ncc defines `__GNUC__`): `&&label` lowers to `blockaddress(@fn, %bb)`, and `goto *e` lowers to `indirectbr ptr %e, [every address-taken label in the function]`. `&&label` is a valid static initializer.
> 5. **Extended inline asm**: parse template, outputs, inputs, clobbers and local `register T v __asm__("reg")`. Lower to LLVM `call … asm sideeffect "<template>", "<constraints>"`. Stage 2 supports `r`, `m`, `i`, `a`, `b`, `c`, `d`, `S`, `D`, digit ties, `=`, `+`, `&`, and the `memory` and `cc` clobbers. Reject any other constraint with `NCC-SYN-091`.

Add work packages for both. Extend the builtin list at `03:151` with:

> `__sync_synchronize` and the `__sync_*`/`__atomic_*` families, `__builtin_signbit/f/l`, `__builtin_isgreater/isgreaterequal/isless/islessequal/islessgreater/isunordered`, `__builtin_nans/f/l`, `__builtin_copysign/f/l`, `__builtin_popcountl`, `__builtin_alloca`, `__builtin_memcpy/memset/memcmp/strlen`, `__builtin_object_size`, `__builtin_frame_address`, `__builtin_return_address`.

At GCC 4.2 level, the host `math.h` uses the `signbit` builtins (lines 1122–1123) and the comparison builtins (lines 1436–1448).

Rung 4 also names musl without giving it any pass command. Either add one or make musl only a libc to link against.

## 5. BLOCKER: hosted glibc headers will not work as specified

**Where:** `03` §4.1 and §4.2, lines 138, 139, 147.

**Evidence, from this host's `/usr/include`:**

- **`limits.h` recursion fails.** The plan's `limits.h` does `#include_next <limits.h>`. With `__GNUC__` defined, glibc's file does the same unless `_GCC_LIMITS_H_` is defined (`limits.h:122-124`). No further file exists on the plan's search path, so the include fails. Clang's own header defines `_GCC_LIMITS_H_` to "Avert this #include_next madness."
- **`stdio.h` needs the `__need_` protocol.** It sets `__need_size_t`, `__need_NULL` and `__need___va_list` before including the compiler's headers, then uses `__gnuc_va_list` (`stdio.h:36-57`). The plan mentions none of these.
- **Asm redirects will be corrupted.** `sys/cdefs.h:422-423` stringizes `__USER_LABEL_PREFIX__` into each redirected symbol. The plan does not predefine it, so symbols would begin with the literal text `__USER_LABEL_PREFIX__` and fail to link.

**FIX:** add after the header list in `03` §4.1:

> **glibc protocol (mandatory):**
> - `limits.h`: before `#include_next`, write `#if defined __GNUC__ && !defined _GCC_LIMITS_H_` / `#define _GCC_LIMITS_H_` / `#endif`.
> - `stddef.h`: when any of `__need_size_t`, `__need_ptrdiff_t`, `__need_wchar_t`, `__need_NULL`, `__need_wint_t` is defined, define only those names, undefine the requests, and leave the main include guard unset.
> - `stdarg.h`: `__need___va_list` requests only `typedef __builtin_va_list __gnuc_va_list;`. A full include defines both `__gnuc_va_list` and `va_list`.

Add to the predefines at `03:147`:

> `__USER_LABEL_PREFIX__` (empty), `__CHAR_BIT__`, `__SIZE_TYPE__`, `__PTRDIFF_TYPE__`, `__WCHAR_TYPE__`, `__WINT_TYPE__`, `__INTMAX_TYPE__`, `__UINTMAX_TYPE__`, the `__INTn_TYPE__` family, `__SCHAR_MAX__`, `__SHRT_MAX__`, `__INT_MAX__`, `__LONG_MAX__`, `__LONG_LONG_MAX__`, the `__SIZEOF_*__` family, the `__FLT_*__`/`__DBL_*__`/`__LDBL_*__` families, `__ATOMIC_*`, `__ORDER_LITTLE_ENDIAN__`, `__ORDER_BIG_ENDIAN__`, `_LP64`, `__gnu_linux__`, `__STDC_UTF_16__`, `__STDC_UTF_32__`; plus the dynamic macros `__FILE__`, `__LINE__`, `__DATE__`, `__TIME__`, `__COUNTER__` and `__INCLUDE_LEVEL__`. Under `--deterministic`, take the date and time from `SOURCE_DATE_EPOCH`.

New Stage 1 gate: `-fsyntax-only` succeeds on a file that includes every ISO C and common POSIX header.

## 6. BLOCKER: the bootstrap gate compares two different compilers' output

**Where:** `04` line 78; `05` lines 92 and 126.

**The plan says:** "`ncc` compiles `chibicc` (`stage1`) -> `stage1` compiles `chibicc` (`stage2`) -> … `cmp stage1 stage2`".

**Evidence:** `stage1` is machine code from ncc and LLVM. `stage2` is machine code from chibicc's own generator. A correct ncc will still produce different files. chibicc's Makefile runs the test suite on stage 2 and does not compare binaries.

**FIX:** replace the `AT-29` predicate with:

> `ncc` builds chibicc as `S1`; `S1` builds chibicc as `S2`; `S2` builds chibicc as `S3`. Pass if every object file of `S2` and `S3` is byte-identical and the chibicc test suite passes with `S1` and `S2`. Also build `R1` with `clang-20` and `R2` with `R1`; the objects of `S2` and `R2` must be byte-identical. Use identical relative paths and flags for all builds.

The `R2` comparison is the most useful part, because it catches an ncc miscompilation that still reaches a fixed point. Update lines `04:78`, `05:39` and `05:92` to match.

## 7. BLOCKER: `220/220` contradicts the VLA and pragma decisions

**Where:** `04` lines 26 and 75; `05` lines 27 and 120; `01` line 115.

**The plan says:** a "Mandatory **100% (`220/220`) pass gate**", while VLAs come second in the descope order and `__STDC_NO_VLA__=1`.

**Evidence:**
- `00207.c` declares `char test[argc];` and uses `goto` around it.
- `00206.c` tests `#pragma push_macro` and `pop_macro`, which are not among the pragmas listed at `01:115`.

VLAs are also not fully optional in C23. §6.10.10.4 limits `__STDC_NO_VLA__` to VLAs "with automatic storage duration" and says of VLA-typed parameters that "support for such declarations is mandatory". `TypeDesc` has an `ArrayVla` kind but only a constant `array_len`.

**FIX:** remove item 2 of `05` §2.3, and add to `02` §3:

> **Variably modified types.** Stage 2: accept VM types in parameters, pointers, typedefs and `sizeof`. Evaluate each size expression once, where the declaration is reached, and store it in a hidden slot; `TypeDesc` gains `vla_len_slot`. Stage 3: automatic VLAs lower to a dynamic `alloca` at the declaration. Call `@llvm.stacksave.p0` on scope entry and `@llvm.stackrestore.p0` on every exit, including `break`, `continue`, and `goto` out of or backwards within the scope. Reject jumps into the scope of a VM declaration (C17 §6.8.6.1p1, §6.8.4.2p2). The "entry-block only" rule in `03` §1.1 and `cir_verify` exempts these allocas.

Add `push_macro("X")` and `pop_macro("X")` to `01:115`.

## 8. WRONG: `##` handling breaks the standard's own example

**Where:** `01` line 98.

**The plan says:** "Evaluate `##` left-to-right across the substituted macro body".

**Evidence:** N1570 6.10.3.3p3 applies only to a `##` in the replacement list "(not from an argument)". Its example, with `hash_hash` defined as `# ## #`, must give `"x ## y"`: "this new token is not the ## operator." Once arguments are substituted, the plan's algorithm cannot tell the two apart. It would paste `x` and `y`.

**FIX:** replace that line with:

> - Mark `##` operators when the `#define` is parsed, by setting `PP_FLAG_PASTE_OP` on `##` tokens in the stored replacement list. Tokens from arguments, and tokens produced by pasting, never carry this flag. During substitution, evaluate only flagged `##` tokens, left to right, before stamping `hs_call`:

Add `PP_FLAG_PASTE_OP = 16i32` to `c_tokens.npk` and the `hash_hash` example to `AT-06`.

## 9. WRONG: GNU comma deletion does not follow from placemarkers

**Where:** `01` line 109.

**The plan says:** substitute a placemarker "(so `, __VA_OPT__(foo)` or `, ## __VA_ARGS__` GNU comma-deletion both work cleanly!)".

**Evidence:** under the plan's rule at `01:100`, `X ## Placemarker -> X`, so `, ## <empty>` yields `,`. Then `LOG("x")` expands to `printf("x",)`, a syntax error. GCC documents a special rule in which `##` "causes the preprocessor to remove the comma before it." Likewise `, __VA_OPT__(foo)` keeps its comma; the correct idiom is `__VA_OPT__(,)`.

**FIX:** replace the parenthesis with:

> (`__VA_OPT__(,) __VA_ARGS__` then works with no special case.) **GNU comma rule:** when the replacement list contains `,` `##` `__VA_ARGS__` (or a named variadic parameter), handle it before normal pasting. If the variadic argument is absent or empty, delete the comma. Otherwise keep the comma and insert the **macro-expanded** argument with no paste. In strict `-std=cNN` modes, match GCC when the variadic argument is omitted entirely.

Also support GNU named variadics (`args...`).

## 10. WRONG: `va_arg(ap, long double)` takes the register path

**Where:** `03` lines 94–96.

**The plan says:** use the overflow area "If `MEMORY`"; "If 1 or 2 registers (`need_gp ∈ {0..2}`, `need_xmm ∈ {0..2}`)" test the offsets.

**Evidence:** §2.2 classifies `long double` as `[X87, X87Up]`, not `MEMORY`. Both register needs are then 0, so neither test applies and the in-register branch is taken with nothing to copy. The plan's own note at `03:60` says such parameters go in memory. `AT-18` does not list `long double`.

**FIX:** replace the first sub-bullet's opening with:

> - If the class is `MEMORY`, **or contains `X87`, `X87Up` or `ComplexX87`**, or `need_gp + need_xmm == 0` for a non-empty type: load directly from `overflow_arg_area`.

Add `long double`, and a struct containing one, to `AT-18`.

## 11. WRONG: bit-field writes touch neighbouring members

**Where:** `03` lines 31–34.

**The plan says:** "Write RMW: `load iU` -> … -> `store iU`", where `U` is the full width of the declared type.

**Evidence:** in `struct { int a:24; char b; }`, the member `b` occupies byte 3 of the same `int` unit, so writing `a` rewrites `b`. N1570 3.14 NOTE 2 says "A bit-field and an adjacent non-bit-field member are in separate memory locations", so this introduces a data race. In packed structs it is wrong even in one thread. `struct __attribute__((packed)) { int a:24; }` is 3 bytes, so an `i32` access overruns it. A packed field crossing a unit boundary makes `U - B - W` negative.

**FIX:** add after the layout rules:

> **Access unit (separate from the layout unit):** let `p` be the field's absolute bit position. Access the smallest byte span containing the field: `byte_offset = p / 8`, `B = p % 8`, `N = (B + W + 7) / 8` bytes. Load and store `i(8*N)` with alignment 1, or the alignment provable from the record and offset. Set `storage_unit_bytes = N` and `bit_offset_in_unit = B`. Use `U = 8*N` in the formulas below. This never touches a non-bit-field member and never leaves the struct.

## 12. WRONG: small integer arguments need extension attributes

**Where:** `03` §2.3 line 72; the plan never mentions `signext` or `zeroext`.

**Evidence:** Clang 20.1.8's x86-64 classifier returns `ABIArgInfo::getExtend` for promotable integers, "so that the parameter gets the right LLVM IR attributes". LangRef says the caller performs this extension for parameters. LLVM issue 43573 records that Clang callees rely on it, although the psABI does not promise it. Without it, a Clang-built callee can read garbage in the high bits of a `char` or `short` that ncc passes. `AT-17` also requires a match with `clang-20` signatures.

**FIX:** add below the §2.3 table:

> **Scalars narrower than 32 bits:** `_Bool`, `char`, `short` and their unsigned forms carry `signext` or `zeroext`, by signedness, on parameters and returns, at the declaration, definition and every call site. `_Bool` is `zeroext` and must hold 0 or 1. Struct coercion values (`i8`, `i16`, `i24`…) carry neither attribute.

Clang changed its callee side recently (PR 236450), so pin the oracle to `clang-20`.

## 13. WRONG: scope begins at the declarator, not at `;`

**Where:** `02` line 21.

**The plan says:** "the `;` of declaration 1 inserts `T -> OrdKind.Typedef(int)`".

**Evidence:** N1570 6.2.1p7: scope "begins just after the completion of its declarator." So `typedef int T, *PT, A[sizeof(T)];` and `int x = sizeof x;` are legal and fail under the plan.

**FIX:** replace item 1 with:

> 1. **Commit point**: insert an ordinary identifier as soon as its declarator is complete, before its initializer and before the next `,` or `;` (C17 §6.2.1p7). Insert a tag as soon as it appears in its specifier, and an enumeration constant after its enumerator. The parser may peek one token beyond `cur_tok` (needed for `(` type-name and `ident :`). Peeked identifiers stay unclassified until consumed.

The second half resolves a conflict: line 21 allows "at most 1 unconsumed `CToken`", but the declarator algorithm at line 39 calls `peek_after_lparen()`.

## 14. GAP: the underlying type of `enum` is never chosen

**Where:** `02` line 86.

**The plan says:** "`enum`s whose underlying type is `<= int`: promote to `int`".

**Evidence:** GCC documents: "Normally, the type is `unsigned int` if there are no negative values in the enumeration, otherwise `int`." If ncc picks `int`, a field `enum {A,B,C,D} k : 2` holding `D` reads back as −1. If it picks `unsigned int`, the promotion rule above is wrong.

**FIX:** replace that clause with:

> For an `enum`, promote its underlying type. The underlying type is `unsigned int` if no enumerator is negative, otherwise `int`; it widens to `unsigned long` or `long` if the values do not fit. `unsigned int` promotes to `unsigned int`. A full-width enum bit-field follows the same rule. In C17, enumeration constants have type `int`. C23 fixed underlying types (`enum E : T`) use `T`.

## 15. GAP: the driver misses flags that build systems use

**Where:** `00` lines 35 and 38; `03` §4.3.

**Evidence:**
- The list has `-MMD/-MF/-MT` but not `-MD`, `-MP`, `-MQ`, `-M` or `-MM`. From experience, Automake uses `-MT … -MD -MP -MF` and CMake uses `-MD -MT -MF`.
- `llc` defaults to `-O2` (`cl::init('2')` in LLVM 20.1.8). Step 4 passes no `-O`, so `ncc -O0` would still use the optimizing code generator.
- `--libc=musl` changes the link line, but the include path at `01:112` is always glibc's. That compiles against one libc and links another.
- "Static & Dynamic PIE" for musl shows only the static recipe. There is no recipe for `-shared` or static glibc.
- The musl recipe has no `libgcc`, which 128-bit division needs.

**FIX:** add to `00` §1.2:

> - **Also accept**: `-M`, `-MM`, `-MD`, `-MP`, `-MQ`, `-dM`, `-x <lang>`, `-` (stdin), `@file`, `-v`, `-###`, `--version`, `-dumpversion`, `-dumpmachine`, `-print-file-name=`, `-print-search-dirs`, `-nostdinc`, `-nostdlib`, `-nostartfiles`, `-nodefaultlibs`, `-rdynamic`, `-fvisibility=`, `-fno-common`, `-march=`/`-mtune=`, `-Wp,`, `-Xlinker`. Accept `.o`, `.a`, `.so`, `.s` (via `llvm-mc`) and `.S` (preprocess, then `llvm-mc`) in command-line order. Unknown `-W…` and `-f…` options warn; other unknown options are errors.
> - Pass the same `-O` level to `llc`; map `-Os` to `llc -O2`.
> - **Header search belongs to the driver.** `ncc-core` has no built-in system path. The driver passes `-isystem` in this order: `<dir of ncc>/../lib/ncc/include`, then the selected libc's directories (glibc: `/usr/local/include`, `/usr/include/x86_64-linux-gnu`, `/usr/include`; musl: `/usr/include/x86_64-linux-musl`). All paths honour `--sysroot`.
> - **Link recipes**: `-shared` omits `Scrt1.o` and uses `crti.o crtbeginS.o … crtendS.o crtn.o`. Static glibc uses `crt1.o crti.o crtbeginT.o … --start-group -lgcc -lgcc_eh -lc --end-group crtend.o crtn.o`. musl links add `-lgcc` after `-lc`.
> - Write outputs to a temporary file and rename on success; remove temporaries on error or signal.

## 16. GAP: floating constants have no algorithm

**Where:** `05` lines 59 and 68; `cir.npk:29`.

**The plan says** only "IEEE-754 decimal & hex floats", and that constant evaluation uses "`int128`/two's-complement math".

**Evidence:** static initializers such as `static double x = 0.1 * 3;` and `long double` constants must be folded inside ncc. This needs correctly rounded decimal conversion and arithmetic in 32, 64 and 80 bits. The 80-bit case is the hard one, because `imm_i64` cannot hold the value.

**FIX:** add a Stage 1 work package:

> **`src/lex/softfloat.npk`**: big-integer decimal-to-binary conversion, round-to-nearest-even, for binary32, binary64 and x87 extended; add, subtract, multiply, divide, compare and convert for the same formats. Emit LLVM constants only in hexadecimal (`0x…` for float and double, `0xK…` for `x86_fp80`). Gate: 1,000,000 random and halfway-case strings match `clang-20` bit for bit.

## 17. GAP: basic language rules that appear nowhere

A search or full reading found no mention of the following. Add to `01` and `02`:

> - **Digraphs** `<: :> <% %> %: %:%:` (C17 §6.4.6p3). They keep their spelling under `#`.
> - **Skipped groups**: inside a false `#if`, process directives only to track nesting. An unmatched `'` or `"` there (as in `don't`) is not an error.
> - **Digit separators** `'` in pp-numbers only in C23 modes.
> - **Trigraphs** on by default in strict `-std=c17`, off in `gnu17` and C23.
> - **Parameter adjustment**: array to pointer, function to pointer, top-level qualifiers dropped from the function type (C17 §6.7.6.3p7, p8, p15).
> - **`__func__`**, plus `__FUNCTION__` and `__PRETTY_FUNCTION__` (C17 §6.4.2.2).
> - **`_Thread_local`** lowers to LLVM `thread_local`.
> - **Tentative `int a[];`** still incomplete at end of file becomes one element (C17 §6.9.2p5).
> - **Statement expressions** `({ … })`, common in GNU C code.
> - **Parser recovery**: on a syntax error, skip to `;`, `}` or a declaration start at the same nesting level. Suppress follow-on errors from an `ErrorType`. Stop after 20 errors (`-fmax-errors`).
> - **C23 items to support or reject by name**: `auto` inference, `enum E : T`, improved tag compatibility (§6.2.7), unnamed parameters in definitions, `static_assert` without a message, and the standard `[[…]]` attributes.

## 18. WEAK: `nsw` on left shift

**Where:** `03` line 120.

**The plan says:** emit "`nsw` on signed `add`/`sub`/`mul`/`shl`".

**Evidence:** Clang 20.1.8's `EmitShl` ends with a plain `CreateShl(Ops.LHS, RHS, "shl")`, without `nsw`. Code such as `1 << 31` is undefined in C17 but very common, and `nsw` turns it into poison.

**FIX:** remove `shl` from the list and add:

> Signed `<<` is a plain `shl`. Do not emit `noundef`, `nonnull`, `dereferenceable`, `inbounds` on integer-derived addresses, or `mustprogress` in the first release. Under `-fno-builtin` and `-ffreestanding`, set the function attribute `"no-builtins"`, so that a user-written `memcpy` loop is not turned into a call to itself.

UNSURE: I did not find `"no-builtins"` in the LangRef pages I read. Confirm its spelling from `clang-20 -fno-builtin -S -emit-llvm`.

## 19. WEAK: struct classification edge cases

**Where:** `03` lines 48 and 70–80.

**Evidence:** Clang's `classify` skips unnamed bit-fields ("Ignore padding bit-fields"), but the plan walks "every leaf scalar / bit-field member". The table has no row for a 16-byte struct with one empty eightbyte, such as `struct { _Alignas(16) int x; }`, although the oracle in `04:38` generates that alignment. `sysv_allocate_param` also turns an exhausted *scalar* into `PassByValStack` (`abi_sysv.npk:121-129`), which will not match Clang's signatures (`AT-17`).

**FIX:** add to §2.2:

> - Skip unnamed bit-fields when classifying.
> - An eightbyte left `NoClass` consumes no register. `(Integer|Sse, NoClass)` of size 16 passes one register. `(NoClass, X)` passes only the second eightbyte, loaded from offset 8.
> - Rollback to `byval` applies to aggregates only. A scalar that does not fit keeps its ordinary LLVM type; LLVM places it on the stack.

## 20. WEAK: the oracles need tightening

**Where:** `04` §2 and §4; `05` §5.

- **Licences.** `c-testsuite`'s MIT licence covers its tooling, "but not … individual test cases"; each test's licence is in its `.otag` file. Calling the corpus "Permissive" (`04:26`) is unverified.
- **Csmith filter.** "Any compile warning… discards the seed" (`04:57`) would probably reject many good seeds, because generated code triggers style warnings. UNSURE of the rate.
- **Conflicting numbers.** Stage 4 says `100,000` Csmith seeds (`05:38`); `AT-25` and the TOML say `10,000`. `AT-04` demands "`0` binary searches", while `01:30` specifies an `O(log L)` line lookup.
- **Juliet is absent.** It suits `--nikos-verify`. Juliet C/C++ 1.3 (SARD suite 112) is public domain and has good and bad variants.
- **Macro step cap.** The plan estimates 350,000 expansions for SQLite alone, so a hard limit of 1,000,000 could reject valid programs.

**FIX:**

> - Record each `c-testsuite` test's `.otag` licence; fetch the corpus, do not vendor it.
> - Compile Csmith seeds with `-w`. Discard only on a sanitizer report, a timeout, or disagreement between `clang-20 -O0` and `gcc -O0`.
> - Use 10,000 seeds as the release gate and 100,000 as a nightly soak.
> - `AT-04`: replace "with `0` binary searches" with "with no search to find the file".
> - `AT-22`: add the Juliet C cases for CWE-121, 122, 369, 415, 416 and 476. Report detection and false-positive rates, not a pass mark.
> - Make the macro limit a flag, default 50,000,000, plus a nesting-depth limit.

## 21. WEAK: ladder order, sizing and small errors

- **No effort estimates exist.** The plan sizes memory but not work. Add an expected line count and a dependency list per package, then re-plan after Stage 1 from measured results.
- **Ladder order.** Put `c-testsuite` before xxHash and LZ4; its small single-file tests give better failure locality. Move chibicc before SQLite, since it is far smaller. Suggested order: micro-tests, `c-testsuite`, QOI, chibicc, Lua, xxHash and LZ4, SQLite, tcc, DOOM.
- **ABI oracle earlier.** Run `WP-43` alongside `WP-30` with 100 seeds per commit, not only at the 10,000-seed gate.
- **`02:102`** says `typeof("abc")` may be "`const char[4]`". String literals are `char[N]` in both C17 and C23 (C17 §6.4.5p6).
- **`02:29`** accepts typedef redefinition for *compatible* types. C17 §6.7p3 requires the *same* type: `typedef int A[]; typedef int A[4];` is invalid.
- **`02:142`** describes `static const Op aOp[];` used in `sizeof`. `sizeof` on an incomplete type is a constraint violation, and an incomplete `static` tentative definition is not ISO C (§6.9.2p3).
- **`03:149`** says chibicc uses the `__GNUC__` 4.2 floor. chibicc's `preprocess.c` does not define `__GNUC__`.
- **`01:108` and `01:119`** cite the wrong C23 clauses. Conditional inclusion is §6.10.2 and macro replacement is §6.10.5.

# WHAT IS GOOD AND SHOULD BE KEPT

- **Two binaries**: a pure `ncc-core` filter and a separate driver. This makes testing and fuzzing simple.
- **CIR between the AST and LLVM**, with entry-block slots and `mem2reg` instead of hand-built phi nodes.
- **Explicit SysV lowering in the front end**, with all-or-nothing register rollback. The merge function in `abi_sysv.npk` follows the psABI rule order correctly.
- **The cross-compiler ABI link oracle**, in both directions, with canaries and a shrinker. It is the best idea in the plan.
- **Hide sets on tokens**, name-and-`)` intersection, sticky no-expand marking and placemarkers.
- **The splice cursor** that preserves byte offsets, and the `pp-number` treatment of `0x1E+2`.
- **The declarator method** and the `long long` + `unsigned long` conversion rule. Both are correct.
- **Exact-result `ckd_*` semantics, single evaluation of `*p++ += y`, `returns_twice` on `setjmp`, and `sdiv exact`.**
- **No strict-aliasing metadata by default.**
- **The rule that no C input may cause an internal trap**, tested by fuzzing.
- **The working seed**, which proves the toolchain from Nitpick to a running program.

# WHAT I DID NOT CHECK

- I ran nothing: not the seed, `check_ncc_plan.py`, the link recipes, or my replacement code. `SEED_RESULTS.md` says the IKOS step and an `--elide` build were not run either, so `AT-03` is not fully met on that machine.
- I did not review the fit to Nitpick or read its specification.
- I did not check AAPCS64, DWARF metadata or the NIKOS commands in depth.
- I did not open the psABI document. ABI claims rest on Clang 20.1.8 source, LLVM documentation, the LLVM issue tracker and my own knowledge.
- I read glibc headers from this host, not Debian 12, so line numbers may differ there.
- Web pages were read through a summarizing fetch tool. Recheck quoted upstream code before relying on its exact spacing.
- I did not verify the Prosser history, the torture-test count (`~776+`), project line counts, the memory budget, YARPGen, or whether DOOM and tcc need more extensions.
- I looked at only two `c-testsuite` programs (`00206`, `00207`). Others may need more unlisted features.

**Sources:** [N1570](https://port70.net/~nsz/c/c11/n1570.html) · [C23 text](https://cigix.me/c23) · [Lua lvm.c](https://raw.githubusercontent.com/lua/lua/v5.4.7/lvm.c), [ljumptab.h](https://raw.githubusercontent.com/lua/lua/v5.4.7/ljumptab.h) · [xxhash.h](https://raw.githubusercontent.com/Cyan4973/xxHash/v0.8.2/xxhash.h) · [SQLite mutex_unix.c](https://raw.githubusercontent.com/sqlite/sqlite/master/src/mutex_unix.c) · [musl syscall_arch.h](https://raw.githubusercontent.com/kraj/musl/v1.2.5/arch/x86_64/syscall_arch.h) · [chibicc Makefile](https://raw.githubusercontent.com/rui314/chibicc/main/Makefile), [preprocess.c](https://raw.githubusercontent.com/rui314/chibicc/main/preprocess.c) · c-testsuite [00206](https://raw.githubusercontent.com/c-testsuite/c-testsuite/master/tests/single-exec/00206.c), [00207](https://raw.githubusercontent.com/c-testsuite/c-testsuite/master/tests/single-exec/00207.c), [LICENSE](https://raw.githubusercontent.com/c-testsuite/c-testsuite/master/LICENSE), [tests/LICENSE](https://raw.githubusercontent.com/c-testsuite/c-testsuite/master/tests/LICENSE) · Clang 20.1.8 [limits.h](https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-20.1.8/clang/lib/Headers/limits.h), [X86.cpp](https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-20.1.8/clang/lib/CodeGen/Targets/X86.cpp), [CGExprScalar.cpp](https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-20.1.8/clang/lib/CodeGen/CGExprScalar.cpp) · [llc.cpp](https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-20.1.8/llvm/tools/llc/llc.cpp) · [LLVM 20 LangRef](https://releases.llvm.org/20.1.0/docs/LangRef.html) · [LLVM issue 43573](https://github.com/llvm/llvm-project/issues/43573), [PR 236450](https://github.com/llvm/llvm-project/pull/236450) (both via search summary) · GCC manual: [enums](https://gcc.gnu.org/onlinedocs/gcc/Structures-unions-enumerations-and-bit-fields-implementation.html), [variadic macros](https://gcc.gnu.org/onlinedocs/gcc/Variadic-Macros.html) · [Juliet 1.3](https://samate.nist.gov/SARD/test-suites/112) (via search summary)
