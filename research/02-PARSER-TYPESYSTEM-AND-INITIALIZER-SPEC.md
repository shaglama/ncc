Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/02-PARSER-TYPESYSTEM-AND-INITIALIZER-SPEC.md`

# 02 — Phase 7 Parser, Four-Namespace Scope Engine, C17/C23 Type System & Designated Initializer Automaton

This specification governs **Track B (`src/parse/`, `PORT-08`)** and **Track C (`src/sema/`, `PORT-07` & `PORT-09`)**.

## 1. Four-Namespace Scope Engine & Solving the C "Lexer Hack" (`WP-15`, `WP-16`)

### 1.1 Four Strictly Disjoint Identifier Namespaces (`C17/C23 §6.2.3`)
Each `Scope` record (`Scope { parent: ScopeId, kind: ScopeKind }`, where `ScopeKind ∈ { FileScope, FuncProtoScope, FuncBodyScope, BlockScope }`) maintains separate symbol tables:
1. **`ordinary_map` (`SymId -> OrdSymId`)**: Variables, functions, `typedef` names, and `enum` constants!
2. **`tag_map` (`SymId -> TagSymId`)**: `struct`, `union`, and `enum` tags (`typedef struct Node Node;` binds `Node` in `tag_map` AND `Node` in `ordinary_map` with zero collision!).
3. **`label_map` (Function-level `SymId -> LabelId`)**: Lives on the enclosing function state, not block scopes (`goto cleanup;` forward-references `cleanup:` anywhere in the same function; C23 allows labels before declarations and right before `}`).
4. **Per-Record `member_map` (`RecordId` owns `[member_start .. member_start + member_count)`)**: Anonymous nested `struct`/`union` members (`C17 §6.7.2.1p13`) recursively flatten their named sub-members into the parent record's lookup table with `parent_offset + child_offset` (checking for duplicate member names at definition time -> `NCC-TYP-031`).

### 1.2 Exact 1-Token-Lookahead `typedef` Disambiguation Rules
C grammar ambiguity (`(T) - x` cast vs subtraction; `T * x;` declaration vs multiplication) requires querying `is_typedef_in_scope(scopes, sym)` **synchronously with declaration commit**:
1. **Strict 1-Token Lookahead**: The parser buffers **at most 1 unconsumed `CToken` (`cur_tok`)**. In `typedef int T; T x;`, the `;` of declaration 1 inserts `T -> OrdKind.Typedef(int)` into the current `ordinary_map` *before* inspecting `T` as the start of statement 2.
2. **Shadowing by Ordinary Variables/Parameters**:
   - In `typedef int T; void f(int T) { T = 1; }`, parameter `int T` inserts `T -> OrdKind.Var` into `f`'s prototype/body scope immediately after its declarator finishes (even before `,` in `void f(int T, int U)`!). Inside `f`, `is_typedef_in_scope(T)` finds `OrdKind.Var` in the inner scope and returns **`false`**.
3. **First-Type-Specifier Lockout (`typedef int T; T T;` & `unsigned T;`)**:
   - While parsing `declaration-specifiers`, maintain `seen_type_spec: bool = false`.
   - Any builtin type keyword (`void`, `char`, `short`, `int`, `long`, `float`, `double`, `signed`, `unsigned`, `_Bool`/`bool`, `struct`, `union`, `enum`, `typeof`, `_BitInt`) OR the **first** `typedef`-name sets `seen_type_spec = true`.
   - Once `seen_type_spec == true`, **never** treat a subsequent `Ident` in the same `declaration-specifiers` sequence as a `typedef`-name—it is unconditionally the declarator's identifier! Thus `T T;` parses the first `T` as type `int` and the second `T` as variable name `T`.
4. **C11/C17/C23 Same-Type `typedef` Redefinition (`§6.7p3`)**:
   - Re-declaring `typedef int int32_t; typedef int int32_t;` in the same scope is **valid** iff `are_compatible_types(old_ty, new_ty)` and neither is a variably modified type.

## 2. Inside-Out Declarator Spiral & C17-vs-C23 Prototype Rules (`WP-17`, `WP-18`)

### 2.1 Mechanical Declarator Stack Algorithm
Never build the `QualType` top-down while descending pointers/parentheses; collect a temporary frame and apply **suffixes first, pointers second, from outermost to innermost**:

```
parse_declarator(base_ty: QualType, mode: DeclMode /* Named | Abstract | Either */) -> (SymId, QualType):
  1. Collect leading pointer chain: `ptrs = List<PtrMod>` (`*` + `const`/`volatile`/`restrict`/`_Atomic` + C23 `[[...]]`).
  2. If next token is `(` and (mode == Named OR !starts_parameter_type_list_or_rparen(peek_after_lparen())):
       Consume `(`, parse_inner := defer inner `declarator` tokens or recurse with a placeholder hole `HoleType`, consume `)`.
     Else if next token is `Ident` and mode != Abstract:
       `ident = consume_ident()`, `inner = Hole`
     Else (Abstract):
       `ident = sym_none()`, `inner = Hole`
  3. Collect trailing suffixes left-to-right: `suffixes = List<DeclSuffix>`:
       - `[` quals/static/expr `]` -> `SuffixArray(len_expr, array_quals, is_static_param)`
       - `(` param_list `)`        -> `SuffixFunc(params, proto_kind)`
  4. Construct `cur_ty = base_ty`:
       - Step A (apply pointers onto `base_ty` in parse order):
         For `p` in `ptrs`: `cur_ty = make_ptr(cur_ty, p.quals)`.
       - Step B (apply suffixes **right-to-left** onto `cur_ty`! Wait — check `int *a[10]`!):
         Let's verify `int *a[10]`: `a` is an **array of 10 pointers to `int`**!
         - `base_ty` = `int`.
         - Step A applies `*` -> `cur_ty = Ptr(int)`.
         - Step B applies `[10]` -> `cur_ty = Array(Ptr(int), 10)`!
         Now check `int (*(*fp)(int))[10]`:
         - Outermost `ptrs` = `[]`, inner = `(*(*fp)(int))`, outermost `suffixes` = `[Array(10)]`.
         - Outermost builds `outer_ty = Array(int, 10)`, then passes `outer_ty` as the `base_ty` into the parenthesized inner declarator `(*(*fp)(int))`!
         - Middle `ptrs` = `[*]`, inner = `(*fp)(int)`, middle `suffixes` = `[]` -> `mid_ty = Ptr(Array(int, 10))` passed into `(*fp)(int)`!
         - Next `ptrs` = `[]`, inner = `(*fp)`, `suffixes` = `[Func([int])]` -> `fn_ty = Func(params=[int], ret=Ptr(Array(int, 10)))` passed into `(*fp)`!
         - Innermost `ptrs` = `[*]`, `ident = fp`, `suffixes` = `[]` -> **`Ptr(Func([int]) -> Ptr(Array(int, 10)))`**!
```
*(Verify: for multi-dimensional `int a[2][3]`, `a` is an array of 2 arrays of 3 `int`s — so trailing `suffixes` `[2]` then `[3]` apply **right-to-left**: first `Array(int, 3)`, then `Array(Array(int, 3), 2)`! That 4-step recursive hole-passing rule handles every legal C declarator in ~90 lines of `.npk` with zero special cases.)*

### 2.2 C17 vs C23 Empty `()` & Leading `(...)` Prototype Table
| Syntax | `-std=c17` / `gnu17` | `-std=c23` / `gnu23` |
| :--- | :--- | :--- |
| `int f(void);` | `Prototyped` (`0` params) | `Prototyped` (`0` params) |
| `int f();` (decl) | `UnprototypedC17` (accepts any args with default arg promotions: `float->double`, `<int -> int`) | **`Prototyped` (`0` params — identical to `int f(void)`)** |
| `int f() { ... }` (def) | Defines `0`-arg function, leaves external type non-prototype in C17 | `Prototyped` (`0` params) |
| `int f(...);` | Syntax error (`NCC-SYN-044`: ISO C17 requires named param before `...`) | **Valid `Variadic` (`0` fixed params; `va_start(ap)` needs only 1 arg in C23!)** |

## 3. Canonical `TypePool`, Promotions, UAC & C23 Type Features (`src/sema/`, `WP-19`..`WP-23`)

### 3.1 Structural vs Nominal Type Identity & Composite Types (`C17 §6.2.7`)
- **Pre-allocated Builtin Slots (`TypeId 1..20`)**: Seeded once at `TypePool` init (`void=1`, `bool=2`, `char=3`, `schar=4`, `uchar=5`, `short=6`, `ushort=7`, `int=8`, `uint=9`, `long=10`, `ulong=11`, `llong=12`, `ullong=13`, `int128=14`, `uint128=15`, `float=16`, `double=17`, `ldouble=18`, `nullptr_t=19`, `va_list_tag=20`).
- **Structural Hash-Consing**: `Pointer(QualType)`, `ArrayFixed(QualType, len)`, `ArrayIncomplete(QualType)`, and `Function(ret, params, proto_kind)` intern via FNV-1a so identical pointer/array/function types share one `TypeId`.
- **Nominal In-Place Completion**: `struct S;` allocates a fresh `RecordId` + `TypeId` (`is_complete = false`). When `struct S { int x; };` completes it in the **same scope**, `records[rid]` and `types[tid]` update `is_complete = true`, `size_bytes`, `align_bytes` in place. Declaring `struct S;` in an **inner** block scope **only** creates a new incomplete `RecordId` when written specifically as `struct S;` (tag forward-hiding declaration, C17 §6.7.2.3p7) or `struct S { ... }`; writing `struct S *p;` in an inner scope looks up the outer `struct S` if one exists!
- **Composite Type (`composite_type(t1, t2)`)**:
  - `T[]` + `T[N]` -> `T[N]` (updating tentative global definitions `int arr[]; int arr[4];` -> `int[4]`).
  - `R()` (`UnprototypedC17`) + `R(P1, P2)` (`Prototyped`) -> `R(P1, P2)` (provided every `Pi` is unaltered by default argument promotions!).

### 3.2 Exact Integer Promotions & Usual Arithmetic Conversions (UAC, `C17 §6.3.1.8`)
1. **`integer_promote(ty)`**:
   - For bit-fields of width `W`: if `W < 32` (width of `int`), promote to **`int`** (even if declared `unsigned int bf : 5`! Because `int` represents all values `0..31`!). If `W == 32`, `int bf:32 -> int`, `unsigned int bf:32 -> unsigned int`. Bit-fields wider than 32 bits (`uint64_t bf:40`) keep their 64-bit signedness/width.
   - For `bool`, `char`, `signed char`, `unsigned char`, `short`, `unsigned short`, and `enum`s whose underlying type is `<= int`: promote to `int` (on LP64 Linux x86_64/AArch64 where `sizeof(int) == 4`).
2. **`usual_arith_conv(lhs_ty, rhs_ty) -> TypeId`**:
   - `LongDouble` wins over `Double` wins over `Float` wins over all integers.
   - Otherwise `A = integer_promote(lhs_ty)`, `B = integer_promote(rhs_ty)`:
     - `A == B` -> `A`.
     - Same signedness -> the one with greater `integer_rank`.
     - Unsigned operand `U` has `rank(U) >= rank(S)` -> **`U`** (e.g., `unsigned int + int -> unsigned int`; `unsigned long + long -> unsigned long`).
     - Signed operand `S` has `size_bytes(S) > size_bytes(U)` (on LP64: `long` 8B vs `unsigned int` 4B!) -> **`S` (`long`)**.
     - Otherwise (only reachable on ILP32 when `sizeof(long) == sizeof(int)`, or `long long` 8B vs `unsigned long` 8B on LP64!): **`long long` (rank 60, 8B) + `unsigned long` (rank 50, 8B)** -> signed `long long` **cannot** represent all values of 64-bit `unsigned long`, so **BOTH convert to `unsigned long long`**! *(Classic LP64 UAC bug trap—explicitly unit-tested in `AT-11`!)*.

### 3.3 Lvalue/Array/Function Decay, `_Generic`, `typeof`, `constexpr` & `<stdckdint.h>`
- **No-Decay Contexts**: Suppress array-to-pointer (`T[N] -> T*`) and function-to-pointer (`F -> F*`) decay ONLY inside:
  1. `sizeof(...)` (`sizeof(func)` is constraint error `NCC-TYP-052`)
  2. `_Alignof(...)` / `alignof(...)`
  3. Unary `&` (`&arr` produces `T(*)[N]`, NOT `T**`!)
  4. String-literal initialization of a `char[]` / `wchar_t[]` / `char16_t[]` / `char32_t[]` array
  5. **C23 `typeof(expr)` and `typeof_unqual(expr)`** (`typeof("abc")` is `char[4]` in C17 / `const char[4]` or `char[4]` per mode, NOT `char*`!).
- **`_Generic(ctrl, T1: e1, default: ed)`**: Apply lvalue conversion + array/function decay + `qual_strip_top` to `ctrl` **without evaluating side effects** (`_Generic(i++, ...)` never increments `i`!). Require exact compatible match against at most one `Ti`.
- **C23 `<stdckdint.h>` Builtins (`__builtin_add_overflow`, `__builtin_sub_overflow`, `__builtin_mul_overflow`)**:
  - Accept *any* two non-bool, non-bitfield, non-enum integer types `A` and `B` (different widths and signedness allowed!) and pointer `R* dst`: compute exact mathematical integer result $\mathbb{Z}$, store `(result mod 2^width(R))` into `*dst`, and return `bool` (`true` iff the mathematical value $\notin [\text{MIN}(R), \text{MAX}(R)]$).

## 4. Deterministic Designated Initializer Cursor Automaton (`WP-24`)

Real C code (Linux headers, SQLite, `chibicc`, Lua) heavily combines nested designators, brace elision, and overrides:
```c
struct Item { int a; union { int u1; char u2[4]; }; int b[3]; };
struct Item arr[] = { [2].u2[1] = 'X', 10, 20, 30, [0] = { .a = 1, .b = { [1] = 9, 8 } } };
```

### 4.1 Explicit Path-Stack & Flat-Patch Representation
Represent every aggregate initialization as a flat map/sorted-list of scalar/slice leaf writes `InitPatch { byte_offset: int64, size_bytes: int64, bitfield: BitFieldSpec, expr: ExprId }` over a zero-initialized base object of size `sizeof(T)`:

1. **Cursor State**: A path stack `cursor: List<SubObjStep>` starting at root `T` (`offset = 0`):
   - Each step records `{ container_ty, byte_offset, kind: FieldIdx(i) | ElemIdx(k) }`.
2. **Designator Chain (`.m` or `[idx]`)**:
   - At `{`, push a brace barrier marker onto `cursor` (`barrier_depth`).
   - When `.m` or `[idx]` appears, pop `cursor` back to the **current brace barrier** (`barrier_depth`), then walk down step-by-step:
     - `.m` on `Struct`: advance to member `m` (descending transparently through anonymous nested structs/unions!).
     - `.m` on `Union`: **first** delete all existing `InitPatch` entries lying inside `[union_byte_offset .. union_byte_offset + sizeof(union))` (switching the active union member clears prior members!), then select member `m`.
     - `[idx]` (or GNU `[lo ... hi]` range if enabled) on `Array`: evaluate integer constant `idx >= 0` (checking `< bound` if fixed array; updating `max_seen_idx = max(max_seen_idx, idx)` if incomplete `T[]`!).
3. **Value Assignment (`= expr` or bare `expr`)**:
   - **Brace Elision Descent**: If `expr` is **not** `{ ... }` AND `expr`'s type is **not** directly assignable to `cursor.current_ty` (e.g., `expr` is `int`, while `cursor.current_ty` is `struct S` or `int[3]`, and NOT a string literal initializing a `char[]`!), descend into the first named member / element `[0]` repeatedly until reaching a leaf scalar (or matching sub-aggregate `struct Inner s = other_inner;`)!
   - **Sub-object Overwrite Rule (`C17 §6.7.9p19`)**: Remove any previously recorded `InitPatch` overlapping the target leaf's byte/bit range, then record the new `InitPatch`. (If the overwritten expression in an **automatic local** initializer had runtime side effects—checked via `expr_has_side_effects(old_expr)`—keep `old_expr` in a `discarded_side_effects: List<ExprId>` evaluated in lexical order before stores!).
4. **Advancing Cursor After Element**:
   - Increment innermost step (`ElemIdx(k) -> k + 1`; `FieldIdx(i) -> next named non-anonymous-padding field`; for a `Union`, stop after 1 field and pop one unbraced level!), popping back out of completed sub-aggregates only up to `barrier_depth`.
   - When `}` closes a braced sub-list, discard any excess cursor steps above `barrier_depth` (excess elements inside `{ 1, 2, 3 }` for `int[2]` emit constraint error/warning `NCC-TYP-088`) and advance the parent step by 1.
5. **Final Array Bound Completion**: For top-level `T arr[] = { ... }`, complete type to `T[max_seen_idx + 1]` (or `T[1]` / error on empty `{}` in C17, valid zero-init / constraint per C23 §6.7.10 empty `{}` initializer!).

## 5. Top 12 Real-World C Practitioner Failure Modes (`glibc`, `musl`, `SQLite`, `Lua`)

Every worker implementing Tracks A–F **must** implement and regression-test these 12 real-world traps:

| # | Corpus / Header Origin | The Trap That Breaks Naive C Compilers | Mandatory Mechanical Rule in `ncc` |
| :--- | :--- | :--- | :--- |
| **1** | `glibc` `<sys/stat.h>` / `<stdio.h>` | `extern int stat(...) __asm__("" "__xstat64");` — string-concatenated `__asm__("sym")` redirect on declarations! | Parse optional `__asm__` / `__asm` `( string-literal+ )` right before `=` or `;` on function/global declarations and set the symbol's **LLVM IR linkage name** to `\01<sym>` (or `<sym>`). |
| **2** | `glibc` `<stdint.h>` / `<limits.h>` | `#include_next <limits.h>` infinite recursion if compiler and system headers lose search-index cursor. | Store `search_chain_idx` on every `FileEntry`; `#include_next` strictly resumes at `search_chain_idx + 1`. |
| **3** | `SQLite` (`sqlite3.c`) | Tentative definitions with progressive completion: `static const Op aOp[];` at line 10,000, used in `sizeof`/pointers, completed `static const Op aOp[] = { ... };` at line 90,000. | Merge file-scope tentative definitions (`C17 §6.9.2`) via `composite_type`; defer emitting LLVM global definitions until **end of translation unit**! |
| **4** | `SQLite` & `Lua` | `offsetof(struct S, arr[i].field)` and `(char*)&((struct S*)0)->m - (char*)0` inside integer constant expressions (`case`, array bounds, `_Static_assert`). | Implement `__builtin_offsetof(type, member-designator-chain)` directly in the parser/constant-folder (supporting nested `.a.b` and constant `[k]` array subscripts!). |
| **5** | `Lua 5.4` (`ldo.c`) | `setjmp` / `_setjmp` inside `luaD_rawrunprotected`: LLVM `-O2` register-allocates locals across `setjmp` and clobbers them on `longjmp` if `returns_twice` is missing! | Auto-attach LLVM `returns_twice` attribute to `setjmp`, `_setjmp`, `sigsetjmp`, `__sigsetjmp`, and `vfork` declarations by symbol name + `__attribute__((returns_twice))`. |
| **6** | `SQLite` & `qoi.h` | Compound literals as lvalues: `int *p = (int[]){1, 2, 3};` at block scope (automatic lifetime!) vs file scope (static storage lifetime!). | Lower file-scope compound literals to unnamed `private global` constants/variables; lower block-scope compound literals to hoisted `%entry` `alloca` slots initialized at the expression site! |
| **7** | `Linux` / `musl` | Anonymous structs/unions nested 2–3 levels deep (`struct { union { struct { int x; }; long y; }; } s; s.x = 1;`). | Store a `gep_index_path: List<int32>` (not a single flat field index!) on flattened anonymous `MemberLayout` lookups so `s.x` emits the exact chain of struct/union GEP/byte offsets. |
| **8** | `c-testsuite` & `Lua` | Pointer subtraction `(p - q)` where `sizeof(*p)` is not a power of 2 (e.g., `sizeof(struct S) == 24`): `(intptr_t)p - (intptr_t)q` divided via exact signed `sdiv exact i64 %diff, 24`! | Always compute pointer difference in `ptrdiff_t` (`i64`) via `(ptrtoint p - ptrtoint q) /_signed sizeof(*p)` (`sdiv exact`), never unsigned `udiv`! |
| **9** | `chibicc` / `tcc` | `switch` jumping directly *into* the middle of a `while` or `do-while` loop (**Duff's Device**: `switch(n%8) { case 0: do { *to = *from++; case 7: ... } while(--n > 0); }`). | `case` and `default` are ordinary statement labels bound to the enclosing `switch` state stack—never restrict `case` to direct children of `switch { ... }`! |
| **10** | `glibc` `<math.h>` / `<tgmath.h>` | `sizeof` / `_Generic` / `__builtin_classify_type` containing calls to undeclared/unimplemented branch functions in dead `_Generic` or `__builtin_choose_expr` arms. | For `__builtin_choose_expr(const_cond, e1, e2)`, typecheck **only** the selected arm (unlike `?:` which requires UAC/compatible types across both arms!). |
| **11** | `xxHash` / `LZ4` | `static inline` functions defined in headers included across 20 `.c` files: emitting unused `static inline` functions bloats `.ll` or pulls unreferenced externs; emitting `inline` (without `static` or `extern`) has C99/C17 inline-definition rules (`§6.7.4p7`)! | Emit C17 bare `inline` definitions (with no `extern` decl in the TU) as `available_externally` (or omit if unreferenced at `-O0`); emit `static inline` as `internal` **only if reachable** from a non-dead root in the TU! |
| **12** | `SQLite` / `CSmith` | Bit-field promotion & signed 1-bit bit-fields: `struct { int flag : 1; } s; s.flag = 1; if (s.flag == 1)` is **FALSE** because a 1-bit signed `int` bit-field has range `[-1, 0]`, so `s.flag` is **`-1`**!! | Distinguish `int bf:1` (`is_signed = true` -> sign-extend 1 bit via `shl 31` + `ashr 31` -> `0` or `-1`) from `unsigned int bf:1` and `_Bool bf:1` (`is_signed = false`, `_Bool` normalizes `val != 0` to `1` BEFORE storing!). |
