# Review: do the ncc plans fit Nitpick as it is?

**Verdict: yes, with fixes, and the fixes to findings 1–4 must land before the contract freeze.** The core design (handle arenas, text LLVM IR, a pure filter plus a driver) suits Nitpick, and the seed compiles and runs. As written, though, Stage 1 depends on work scheduled for Stages 2 and 3, most frozen ports have no Nitpick declarations, and the two-binary manifest and the zero-trap design don't match Nitpick's build tool and trap rules. Several "verified" claims describe proofs nobody has run.

Short names:
- `00`–`05` are the numbered plan documents.
- BRIEF is `phase0-seed/PHASE0-DISPATCH-BRIEF.md`.
- Spec names such as BUILD_REFERENCE are files in `nitpick/meta/specs/`.
- "UNSURE" marks anything I could not settle by reading.

I ran nothing. Results of running the seed come from `SEED_RESULTS.md`.

---

# FINDINGS

## 1. BLOCKER: Stage 1 cannot produce what it promises

**Where:** `05` §3, line 35; §4, lines 67, 71–73, 80, 82, 84, 85.

**Plan says:** "Complete Phases 1–7 frontend + basic scalar `CIR`/LLVM-20 emission + `ncc` CLI driver linking scalar/control-flow C programs (`M0`+`M1`, `100` micro-tests, `AT-04`..`AT-10`, `AT-19`)."

**Evidence:**
- WP-39 (Stage 1) consumes `PORT-09` and `PORT-13`. `PORT-09` comes from WP-22 and `PORT-13` from WP-37, both Stage 2.
- WP-40 (Stage 1) also consumes `PORT-13`.
- The CIR builder and lowering (WP-26, 27, 28) are Stage 2. The function and instruction emitter (WP-35) is Stage 3.
- So Stage 1 has no type checking, no lowering and no instruction emission, yet must pass AT-19.
- `check_ncc_plan.py:253–280` checks that ports exist and have one owner. It never compares stages, so the checker passes this plan.

**FIX (a):** replace `05` line 35 with:

> - **Stage 1 (`WP-06`..`WP-18`) — Preprocessor & Parser**: Complete Phases 1–7 front end, tested through a front-end test program that dumps tokens and AST (`AT-04`..`AT-10`). No LLVM IR is emitted in this stage.
> - **Stage 2a — `M0`/`M1` Scalar Compiler**: `WP-19`, `WP-21`, `WP-22`, `WP-23`, `WP-26`, `WP-27`, `WP-28`, `WP-29`, `WP-33`, `WP-35` (scalar instructions and direct calls only), `WP-37`, `WP-39`, `WP-40`, `WP-42`. Links and runs the 100 `M0`+`M1` micro-tests (`AT-19`).

Change the "Stage / Track" cells in §4 to match. Leave the rest of the old Stage 2 as Stage 2b, and the aggregate-call and atomic parts of WP-35 in Stage 3.

**FIX (b):** add to `check_ncc_plan.py`, after the loop that ends at line 273:

```python
    def _stage(label: str) -> tuple[int, str]:
        m = re.match(r"Stage (\d)([a-z]?)", label)
        assert m, f"Unreadable stage label {label!r}"
        return int(m.group(1)), m.group(2)

    wp_stage = {row[0]: _stage(row[1]) for row in wp_rows}
    for row in wp_rows:
        lhs = row[5].split("->", 1)[0].strip()
        if lhs == "NONE":
            continue
        for cp in [x.strip() for x in lhs.split(",")]:
            owner = port_owners_00[cp]
            assert wp_stage[owner] <= wp_stage[row[0]], (
                f"{row[0]} consumes {cp}, which {owner} provides in a later stage"
            )
```

This catches port order only. WP-26, 27, 28 and 35 provide `NONE`, so WP-39's need for them stays invisible until finding 2 is fixed.

## 2. BLOCKER: most "frozen" ports have no Nitpick contract

**Where:** `05` lines 22, 34, 48, 60, 61; `00` §2 line 70 and §3 lines 112–125.

**Plan says:**
- "frozen `PORT-01`..`PORT-14` `.npk` contracts (`handles`, `c_tokens`, `c_types`, `cir`, `abi_sysv`, `diag_catalog`)"
- "Every worker compiles its owned `.npk` module against `src/contracts/*.npk` + `src/testkit/mocks.npk`"

**Evidence:**
- Those six files cover only PORT-01, 02, 03, 07, 10 and 11.
- No file declares `SourceMap`, `FileEntry`, `CToken`, the AST nodes, `ScopeTable`, `TypePool`, `CompileSession`, `DiagList`, the sema result or `IrWriter`.
- `00:70` says "CirModule (PORT-10)", but `cir.npk` declares neither `CirModule` nor `CirFunc`.
- WP-03 must mock `CAst`, `TypePool` and `CirModule`, whose types don't exist at Stage 0.
- WP-15 owns the AST but provides `NONE`. `PORT-08` is provided by WP-16, the scopes package.
- Nitpick has no separate interface file: a `use` loads the real module (MODULE_REFERENCE §2). A mock type and a real type with the same name are different nominal types, so code tested against a mock would have to be edited to use the real one.

**FIX:** add to `05` §4, before the tag in WP-05:

> **Stage 0 also freezes these type-and-signature modules. Nothing else may declare these types.**
>
> | File | Declares | Port |
> | :--- | :--- | :--- |
> | `src/contracts/session.npk` | `CompileSession`, `DiagList`, `diag_push` | `PORT-03` |
> | `src/contracts/source.npk` | `SourceMap`, `FileEntry`, `LineNote`, `InternTable` | `PORT-04` |
> | `src/contracts/pp.npk` | `PpEngine`, `MacroDef`, `HideSetTable` | `PORT-05` |
> | `src/contracts/c_lex.npk` | `CToken`, `CTokKind`, literal payloads | `PORT-06` |
> | `src/contracts/c_ast.npk` | `DeclNode`, `StmtNode`, `ExprNode`, `DesignatorStep`, `CAstArena`, `ScopeTable` | `PORT-08` |
> | `src/contracts/sema.npk` | `TypePool`, `TypedAst`, `ConstValue`, `ConstInit` | `PORT-09` |
> | `src/contracts/cir.npk` (extended) | `CirFunc`, `CirModule`, `CirSwitchCase` | `PORT-10` |
> | `src/contracts/emit.npk` | `IrWriter` | `PORT-12` |
>
> These modules hold the real types and their small accessors. Work packages own functions over them. `mocks.npk` builds *values* of these types and declares no type of its own. Every work package lists the public function signatures it provides; `NONE` is not allowed for a package that another package calls.

**Also missing:** `01:19–22` defines how to decode a macro location, but `c_tokens.npk` has no decoder. Add this, written in the seed's own style and not compiled by me:

```nitpick
pub func:sourceloc_exp_id = ExpId(SourceLoc:loc)
    requires loc.raw_bits < 0i64
    never fails {
    int64:packed = (0i64 - 1i64) - loc.raw_bits;
    int64:eid64 = packed / 4294967296i64;
    pass ExpId{ index: eid64 =>! int32 };
};

pub func:sourceloc_tok_offset = int32(SourceLoc:loc)
    requires loc.raw_bits < 0i64
    never fails {
    int64:packed = (0i64 - 1i64) - loc.raw_bits;
    int64:off64 = packed % 4294967296i64;
    pass off64 =>! int32;
};
```

## 3. BLOCKER: the build layout uses manifest features Nitpick doesn't have

**Where:** `ncc-workspace.toml:31–42`; `00` lines 30, 34; `01:32`; `05:45`.

**Plan says:** "Sample Nitpick build manifest entries for the two binaries (`ncc-core` and `ncc`)", with `[nitpick_targets.ncc_core]` and `[nitpick_targets.ncc_driver]`. The plans also use `lib/nproc.npk`, `lib/nfs.npk`, `lib/nio.npk` and `lib/nhash.npk`.

**Evidence:**
- BUILD_REFERENCE:27–28: "Six tables — `[project]`, `[build]`, `[toolchain]`, `[dependencies]`, `[verify]` and `[limits]` — and the `[[test]]` array". There is no targets table.
- BUILD_REFERENCE:69–71: "every build is one executable from `[build] entry`. A library build and one artifact per build are the workbench's O-N2 and O-N5, open".
- BUILD_REFERENCE:181–184: the dependency-root form "is PLANNED, not implemented … a `[dependencies]` entry binds nothing, and `use "dep/thing.npk"` is `NITPICK-RESOLVE-005` today".
- No work package brings the four libraries into the ncc tree. `nproc` and `nfs` also need `nsys`.
- UNSURE: whether `npkg test` and `npkg verify` work for an outside project. BUILD_REFERENCE:483–485 describes them in terms of building and verifying the compiler itself.

**FIX:** delete `ncc-workspace.toml:31–42` and add to the WP-00 row in `05`:

> Nitpick builds one executable per manifest, so ncc has two build roots: `nitpick.toml` (`entry = "src/ncc_core.npk"`) and `driver/nitpick.toml` (`entry = "ncc.npk"`). `scripts/build.sh` calls `npkc`, `opt`, `llc` and `ld.lld` directly for both and is the build of record until `npkg` is shown to build a project other than Nitpick. `third_party/nitpick-lib/` holds unmodified copies of `nio.npk`, `nfs.npk`, `nproc.npk`, `nsys.npk` and `nhash.npk` from the pinned Nitpick commit, with their SHA-256 sums in `WORKSPACE.md`; all imports use relative paths. **Stage 0 spike:** run `npkg build`, `npkg test` and `npkg verify` on the seed and record what works.

Add `third_party/nitpick-lib/`, `driver/nitpick.toml` and `scripts/build.sh` to WP-00's owned paths.

## 4. BLOCKER: the zero-trap promise needs a design for stack, heap and limits

**Where:** `00:29`, `00:138`; `01:35`; `04:66–68`; `05:125` (AT-28).

**Plan says:** "enforcing explicit parser/macro recursion caps e.g. `MAX_PARSE_DEPTH = 512` … and achieve **`0` exit-code-`3` `failsafe` traps**"

**Evidence and problems:**

- **Parse depth does not bound tree depth.** `1+1+1+…` parses in a loop but builds a left-deep tree as tall as the input. Recursive sema, constant folding and lowering then recurse to that height. The same can happen with long `else if` chains, depending on how they are parsed.
- **Stack overflow can't be caught.** The main thread has a fixed "floor-mapped 8 MiB stack" (DECISIONS:21153–21155). Overflow traps `StackExhausted` into `failsafe`. The Nitpick compiler had one function with a 120,904-byte `-O0` frame (DECISIONS:21128–21129). At that size, 8 MiB holds about 69 frames, so 512 levels are not safe without measurement.
- **Running out of heap also traps** (`HeapOom`), so input-driven growth needs caps.
- **The macro-chain loop is a trapping cap.** `01:35` says chain resolvers are "guaranteed terminating via `while (...) decreases (max_depth - steps)`". CONTROL_REFERENCE:267–269 allows that form only "where nothing but a broken invariant of the program itself can reach the cap". Where bad input can reach it, "the cap is in the condition or a `break`" (249–252).
- **`limit<…>` fields trap `LimitViolated`.** `_Alignas(8192)` or an over-wide bit-field from user code traps if it is stored before it is checked.

**FIX:** add as `04` §4.3 and refer to it from AT-28:

> ### 4.3 Rules that keep user input away from traps
> 1. **Tree height.** Every AST node stores its height, computed when the node is built. A node taller than `MAX_TREE_DEPTH` is refused with an `NCC-SYN` error, however it was parsed. Any pass that must accept taller trees uses an explicit work list.
> 2. **Stack budget.** For each recursive group (parser, sema, constant evaluation, lowering), CI multiplies the `-O0` frame sizes on the largest cycle by the permitted depth. The total must stay below 4 MiB of the 8 MiB main stack. Set `MAX_PARSE_DEPTH` and `MAX_TREE_DEPTH` from that measurement, not from a guess.
> 3. **Heap budget.** Caps on total source bytes, tokens, expansions, AST nodes, types and output bytes are checked before each append. Passing one is a normal `NCC-*` error and exit 1.
> 4. **Limited fields.** A value computed from C source is range-checked and diagnosed before it is written to a `limit<…>` field or passed to a `limit<…>` parameter.
> 5. **Loops.** If input can reach a loop's cap, the cap is in the loop condition and is handled after the loop. A cap that appears only in `decreases` is allowed only for an internal invariant.

Replace the parenthesis in `01:35` with:

> (each `ExpansionInfo` may refer only to a lower `ExpId`; the function that appends one checks this. The walk therefore uses the current `ExpId.index` as its `decreases` measure)

If argument pre-expansion can create a reference to a higher id, allocate ids so that this can't happen.

## 5. WRONG: the arithmetic rules for constant folding, indexes and hashes

**Where:** `05:68` (WP-23); `00:138`; `04:66`; hashing in `00:95`, `00:99`, `05:52`, `05:54`, `05:64`.

**Plan says:** "Overflow-safe constant-expression evaluator (`int128`/two's-complement math that never triggers Nitpick `IntOverflow`!)"

**Evidence:**
- `int128` arithmetic does trap. OP_REFERENCE:129–130: "`+ - *` TRAP on overflow (D-210)". The product of two `uint64` values can be close to 2^128, above `int128`'s maximum of 2^127 − 1. Folding C `__int128` overflows it as well.
- `INT64_MIN / -1` is given as an `IntOverflow` example. It traps `DivOverflow` (TYPE_REFERENCE:79–80).
- `CastRange` can't come from narrowing an integer. It guards "a float's `=>!` cast to an integer" (VERIFICATION_REFERENCE:954). An integer `=>!` is "Direct bit-cast/truncation without checking" (OP_REFERENCE:417). An `int64` count narrowed to an `int32` handle therefore goes wrong **silently**.
- Both trap lists omit `ShiftRange` (OP_REFERENCE:287). Folding `1 << 100` with a plain Nitpick shift reaches it.
- FNV-1a depends on wrapping multiplication. The plans never mention `*%`, and plain `*` would trap. OP_REFERENCE:127 shows the correct form with the FNV prime itself: `h *% 1099511628211u64`.

**FIX:** in WP-23, replace the parenthesis with:

> (values are held as unsigned bit patterns plus a C width and signedness; wrapping results use `+%`, `-%`, `*%`; overflow is detected by computing in a wider native type, `int256` for 64-bit operands and `int512` for 128-bit operands; a zero divisor, `MIN / -1` and `MIN % -1`, and a shift count outside `0..width-1` are tested and diagnosed before the Nitpick operator runs)

Add to `00` §1:

> **Integer rules.** (1) Hashes use the wrapping operators: `h = (h ^ b) *% 1099511628211u64;`. (2) No code narrows an `int64` count or offset to `int32` with a bare `=>!`. One helper, `arena_index`, checks the value against `2147483647i64`, reports an `NCC-*` "input too large" error if it fails, and only then casts.

In `00:138` and `04:66`, replace `CastRange` with `ShiftRange`, and add `DivOverflow`. In `00:138`, attach `DivOverflow` to the `INT64_MIN / -1` example.

**Missed opportunity:** Nitpick has native integers up to `int4096` (TYPE_REFERENCE:84–87). Folding `_BitInt(N > 128)`, which the plan lists for descoping, may be cheaper than it assumes.

## 6. WRONG: verification is claimed that has not been done

**Where and what the plans say:**
- (a) BRIEF:8: "passes `NIKOS` (`ikos`) soundness analysis"
- (b) BRIEF:12: "Verified Nitpick Invariants"
- (c) `03:57`: "verified total function in `phase0-seed/src/contracts/abi_sysv.npk`"
- (d) `00:134`: "Total Termination Proofs"
- (e) `00:135`: "`SysvRegBudget` monotonicity (`ensures budget.avail_gp <= old(budget.avail_gp)`)"
- (f) ncc README:10: "Z3 22-kind obligation elision"
- (g) BRIEF:40: "so Z3 discharges field writes via `limit-subsume`"

**Evidence:**
- SEED_RESULTS:9: "NOT RUN: the NIKOS (IKOS) step, and no verified build (--elide) of the seed." The 107 rows were *emitted*. No solver result is recorded. The plan's author may have run NIKOS on another machine, but I saw no log.
- `verify_seed.sh:80–85` skips NIKOS when `ikos` is missing, then prints "[PASS] ncc phase0-seed end-to-end verification succeeded!". AT-03 requires the NIKOS result.
- (c) `sysv_merge_classes` has no contract, so nothing states or proves that it matches the ABI. `never fails` means only that it returns no error.
- (d) `decreases` is checked at run time and proven only where possible. In Nitpick's own compiler, 753 of 1,188 `terminate` rows were discharged and 435 were open (VERIFICATION_REFERENCE:708). The largest group of open rows "read a field THROUGH A POINTER" (683). ncc's planned `CompileSession->:sess` style has that shape.
- Across the whole compiler, a dated record gives "7,025 obligations (3,397 discharged, 2,717 open, … 906 unencoded" (DECISIONS:16524). Expect most ncc guards on session state to stay as run-time checks.
- (e) `sysv_allocate_param` has no `requires` or `ensures` (`abi_sysv.npk:102–105`).
- (f) The catalogue has 22 kinds, but `exhaustive`, `stack-depth`, `prove`, `assert-static`, `floor-spec` and `floor-model` have guard "no" (VERIFICATION_REFERENCE:950–971). That leaves 16 with a guard that can be elided.
- (g) Field writes are `limit` rows. `limit-subsume` is for "a direct call of a sync callee" (959–960).

**FIX:**
- BRIEF:8, replace from "and proven to emit" to the end of the sentence with: "and observed to emit byte-identical LLVM `20.1.8` IR that links into a working x86_64 ELF binary. The compiler emitted 107 proof obligations; none has been given to Z3 yet. The NIKOS step must be recorded with its log before `AT-03` is marked passed."
- BRIEF:12, change "Verified Nitpick Invariants" to "Stated Nitpick Invariants".
- BRIEF:40, change the last clause to: "Field writes are `limit` obligations. Calls into a narrowed parameter are `limit-subsume` obligations. Either one keeps its run-time check until Z3 discharges it."
- `03:57`, change "verified total function" to "a total function, tested on three of its 64 input pairs by the seed". The seed tests three pairs (`ncc_seed.npk:68–75`); add a loop over all 64 pairs.
- `00:134`, change the heading to "`decreases` Termination Checks (proven where Z3 can)".
- `00:135`, change "`SysvRegBudget` monotonicity" to "planned `SysvRegBudget` monotonicity (not in the seed yet)".
- ncc README:10, change "Z3 22-kind obligation elision" to "Z3 obligation elision".
- `verify_seed.sh:81`, replace the line with:

```bash
  echo "FAIL: NIKOS binary not found at ${IKOS}; AT-03 needs it." >&2
  exit 1
```

## 7. WRONG: the recipe for the `--elide` build is incomplete

**Where:** `05:91` (WP-46), `05:127` (AT-30), `05:22`.

**Plan says:** "compiled under `npkc --extra-picky=no-wildx --elide nitpick.obligations`"

**Evidence:**
- `nitpick.obligations` is "written only by `npkg verify --record`" (VERIFICATION_REFERENCE:1373–1374). No work package runs that command.
- It needs a `[verify]` table with the exact Z3 version, its SHA-256 and the option list (BUILD_REFERENCE:115–121). The seed's `nitpick.toml` has none.
- `--obligations` takes a directory (VERIFICATION_REFERENCE:742). `05:22` and BRIEF:8 and 30 leave it out.
- An undischarged `prove` makes the verified build **refuse** (DECISIONS:16545–16548). Open rows of guarded kinds just keep their guards.

**FIX:** add to WP-00:

> Add to each `nitpick.toml`:
> ```toml
> [verify]
> z3         = true
> z3-version = "4.16.0"
> z3-sha256  = "<sha256 of the z3 binary on PATH>"
> z3-options = ["smt.random_seed=0", "sat.random_seed=0", "rlimit=20000000", "lp.dio=false"]
> ```

Replace AT-30's predicate with:

> `npkg verify --record` writes `nitpick.obligations` for each binary. The report lists discharged, open, budget and unencoded rows by kind; open rows keep their run-time guards. The plain and elided builds of `ncc-core`, each at `-O0` and `-O2`, emit byte-identical `sqlite3.ll` and give identical results on the whole test corpus. Blind audit `WP-47` passes.

Run this on the seed in Stage 0. Stage 5 is too late to learn that it doesn't work for an outside project. In `05:22`, write `--obligations build/obl`.

## 8. WRONG: the leak and memory gates don't measure what they claim

**Where:** `00:89–102`, `00:139`; `04:68`; `05:123` (AT-26), `05:125` (AT-28).

**Plan says:** "zero `WildLeak` at exit", to catch "subtle leaks on early-return error paths"; and "**`< 384 MiB` peak RSS** (`NPK_HEAP_STATS`, `0` `WildLeak`)".

**Evidence:**
- The leak check covers only `wild` blocks, "never managed storage: a string's body, … and since 1.5.2e a `List<T>`'s buffer" (MEMORY_REFERENCE:534–537). ncc's state is almost all lists and strings.
- It runs only on "a SUCCESSFUL exit (code 0 …)", and "A failure exit keeps its code" (MEMORY_REFERENCE:555–557). Malformed C exits 1, so the check never runs on the inputs AT-28 rejects.
- `NPK_HEAP_STATS` reports allocated bytes, peak live bytes and a count (BUILD_REFERENCE:528). That is not RSS.
- Three widths in `00` §2.1 are too small for the seed's own structs. By my hand calculation, with 4-byte enums and 8-byte alignment, `PpToken` is 40 bytes (plan: 36), `ExpansionInfo` is 40 (plan: 32) and `CirInst` is 88 (plan: 64).
- The table has no `CToken` row and doesn't allow for the old and new buffers both being live while a list grows.

**FIX:** AT-26 becomes:

> `ncc -O2 -c sqlite3.c` succeeds. For the `ncc-core` process, `peak_live` from `NPK_HEAP_STATS` **and** maximum RSS measured by the harness (`ru_maxrss`) are each `< 384 MiB`. The output passes `speedtest1` and the integrity tests.

In AT-28, replace "and `0` leaks" with:

> and `peak_live` stays below the documented cap for every input

In `00:139`, delete "and zero `WildLeak` at exit" and "subtle leaks on early-return error paths". Correct the widths, add a `CToken` row, and count each large list at its grown capacity plus the old buffer.

**Related contradiction:** `00:101` says the `.ll` is "Streamed or flushed once"; `00:27` says exit 1 means "zero `.ll` emitted". Streaming breaks the second rule if a late function has an error. Replace the cell with:

> Written to a temporary file beside the output and renamed only after the whole unit succeeds; for stdout, buffered until success.

## 9. GAP: no rule for borrows into growing lists

**Where:** `00:17`, `00:137`; `01:25–32`, `01:46`, `01:59`.

**Plan says:** "passed down via typed borrow pointers (`CompileSession->:sess`)", "`peek_logical_byte(buf, pos)`" and "fast-path slice when no `\` appeared". `00:137` lists "dangling-view hazards on `List<T>` reallocation" as a bug class to catch, and gives workers no rule for avoiding it.

**Evidence:**
- "A view's root is frozen while the view is live", and while it lives "`list_push` on the viewed list" refuses with `NITPICK-BORROW-015` (MEMORY_REFERENCE:348–358). A lexer that holds a view of `sess.files[i].raw_text` while an `#include` appends to `files` won't compile.
- The checker does not see everything: "two pointer bindings that alias one storage are two roots, and a claim through one is not seen from the other" (VERIFICATION_REFERENCE:254–255). A view taken through one pointer can therefore dangle after a push through another, with no diagnostic.

**FIX:** add to `00` §1 as law 4:

> 4. **Handles across calls, views only in leaf code.** Session state stores handles, offsets and lengths, never a view, slice or element pointer. A cursor is `(FileId, byte offset)`. Code re-indexes the arena after any call that could append to it. A view of source text or a list element may live only inside a block that calls nothing that takes `CompileSession->`. Pass exactly one `CompileSession->` down the call tree, and do not also pass a pointer to one of its fields. An identifier is interned from its byte range before the next token is read.

Change `01:46` to `peek_logical_byte(sess, file, pos) -> (uint8, next_pos)`. Then measure this on `sqlite3.c`-sized input in Stage 1, because indexing through the session for every byte may be slow. If it is, scan one file at a time in a leaf function that can't reach `files`.

## 10. GAP: no way to handle floating-point constants correctly

**Where:** `05:59` (WP-14), `05:68` (WP-23), `03:79`, `03:102`; `cir.npk:81`.

**Plan says:** "IEEE-754 decimal & hex floats", with `long double` as `x86_fp80` on x86-64 and `fp128` on AArch64.

**Evidence:**
- TYPE_REFERENCE:184: `flt128` is "**storage only** — holds, moves, crosses FFI; no literals, arithmetic, or comparison".
- I found no 80-bit float type in the parts of TYPE_REFERENCE I read, and no decimal-to-float library routine. The planned `nlibc` string surface is "UNCLAIMED today" (BUILTIN_REFERENCE:192).
- `CirInst` carries constants in one `int64:imm_i64`, which can't hold 80 or 128 bits.
- UNSURE: I found no documented way to get the bit pattern of a `flt64`.

**FIX:** add a work package (and update `EXPECTED_WP_COUNT`):

> | `WP-48` | `Stage 2a / Track C` | `TIER-H` | `src/sema/softfloat.npk` | `PORT-01, PORT-09 -> NONE` | Software floating point on Nitpick wide integers for binary32, binary64, x87 80-bit and binary128: correctly rounded decimal and hex parsing, `+ - * /`, comparison, conversions, and bit-pattern output. Uses no Nitpick float type. Tested bit-for-bit against `clang-20` on at least 100,000 literals, including halfway and subnormal cases (`AT-09`, `AT-13`). |

In `cir.npk`, add an `int32` index into a constant pool of 128-bit bit patterns for `ConstFloatBits` and 128-bit `ConstInt`. WP-14 then only checks a float's spelling and suffix, and leaves its value to WP-48. The checker expects WP-06 to WP-45 to be the parallel packages, so extend that range as well.

## 11. GAP: the Nitpick compiler itself is not pinned

**Where:** `ncc-workspace.toml:11–16`; `05:45`; ncc README:8.

**Plan says:** only LLVM is pinned. The README calls Nitpick "formally verifiable" and ncc "production-grade".

**Evidence:** Nitpick's README:4–15: "can change at any time, with no compatibility promise. Don't build anything on it that you need to keep working"; "The compiler has known open faults, some of them memory-safety faults: a correct program miscompiled, or a wrong one accepted"; "Safety is the design goal, not yet a guarantee."

**FIX:** add to `05` §2:

> 4. **Nitpick is a pinned input.** `WORKSPACE.md` records the Nitpick commit (first pin: `2165e9ad`), the full SHA-256 of `npkc` and `npkrt.o`, and the hashes of the vendored libraries. An upgrade is its own commit: re-run every gate, re-record `nitpick.obligations`, and compare ncc's output on the whole corpus before and after.
> 5. **Suspected Nitpick faults.** When ncc misbehaves, compare its `-O0`, `-O2` and elided builds and reduce the case. Check Nitpick's open `fault` issues and `meta/roadmap/OPEN_DECISIONS.md`. Report the fault upstream, and mark any workaround in ncc with the issue number. Never change a frozen contract to hide a compiler fault.

In ncc README:8, change "production-grade" to "experimental" for as long as Nitpick describes itself that way.

## 12. WRONG: driver and library calls that don't match Nitpick's libraries

**Where:** `00:30`, `00:33–39`; `01:32`; `03:183–185`; `05:52`, `05:85`.

| Plan says | What Nitpick has |
|---|---|
| "Drop-in `CC=ncc` replacement for `make`, `CMake`, `configure`" | `nproc` gives each child "stdin from /dev/null" (`nproc.npk:11`). `cc -E -` and `cc -x c -` therefore can't pass stdin through to `ncc-core`. |
| "spawns `ncc-core` -> `.ll`" | `proc_wait` is `async`, takes a deadline, and captures all of the child's stdout and stderr in memory (`nproc.npk:222–400`). Piping about 48 MiB of IR this way is wasteful. |
| "`dev_id: uint64`, `inode_id: uint64`" | `nfs.npk` has no `stat` function, and I found none elsewhere in `lib/`. |
| "contains **zero `wild` blocks** … (`--extra-picky=no-wildx` mandatory)" | `no-wildx` bans executable memory only. The spec describes a separate `no-wild` (BUILTIN_REFERENCE:387–388). UNSURE whether `npkc` implements it. The seed itself uses a `wild` cast at `ncc_seed.npk:41`. |
| "`/tmp/ncc_<pid>.ll`" | The name is predictable, so another local user can create it first. |

**FIX:** add to `00` §1.2:

> **Process and file rules.** The driver's `main` is `async`. Every child gets an explicit deadline (default 10 minutes, set by a flag). `ncc-core` always writes with `-o <file>`; the driver never captures IR through a pipe. When the input is `-`, the driver reads its own stdin and writes it to a temporary file, and passes the display name `<stdin>` to `ncc-core`. Temporary files live in a private directory with an unpredictable name and are created exclusively with mode 0600.

Add to WP-07:

> `src/source/file_identity.npk` wraps the one `fstat` system call needed for `(dev, inode)`. It is the only ncc module that issues a raw system call. If that proves awkward, use the SHA-256 plus the file size as the identity and drop `(dev, inode)`.

Replace the purity sentence's ending in `00:30` with:

> and contains no `wild` outside the vendored libraries and `src/source/file_identity.npk`, checked by a source search in CI. `--extra-picky=no-wildx` is also passed; it bans executable memory only.

## 13. WRONG: `sysv_allocate_param` can hand out registers without charging for them

**Where:** `abi_sysv.npk:39–40`, `112–120`.

**The code:** after the budget test passes, a second `if` checks `next_gp` and `next_xmm`. If that check fails, the function skips the subtraction and still runs `pass candidate;`.

**Evidence:** `gp_cost` and `xmm_cost` are plain `int32`. A cost of `-1` passes the first test. With `avail_gp` at 6, `next_gp` is 7, so the second test fails and the argument is reported as passed in registers with nothing charged. No current caller does this, but the file is about to be frozen, and this hides a caller's bug.

**FIX:** in `ClassifiedArg`:

```nitpick
    limit<r_sysv_gp_avail> int32:gp_cost;
    limit<r_sysv_xmm_avail> int32:xmm_cost;
```

and replace lines 112–120 with:

```nitpick
    if ((candidate.gp_cost <= budget.avail_gp) && (candidate.xmm_cost <= budget.avail_xmm)) {
        budget.avail_gp = budget.avail_gp - candidate.gp_cost;
        budget.avail_xmm = budget.avail_xmm - candidate.xmm_cost;
        pass candidate;
    }
```

A bad cost now traps `LimitViolated` where it is created.

## 14. WEAK: other seed code that should change before it is copied

- **Short writes lose output.** `ncc_seed.npk:41` discards the byte count from `write`. The builtin is "ONE kernel write; bytes taken, short counts included — the write-all loop is the library's" (BUILTIN_REFERENCE:282). FIX: import the vendored `nio.npk` and use `discard(nio_write_all(1i32 =>! fd, s.ptr =>! wild int8->, s.len) ?! EIoWrite);`.
- **I/O errors go through `failsafe`.** `EIoWrite` reaches `failsafe`, which exits 2 (line 202). `00:29` calls every `failsafe` trap an internal compiler defect, but a full disk is not one. FIX, add to `00:28`: "`main` handles I/O `Result`s itself and exits 2. `failsafe` never exits 2." Also add to the exit table: "Exit `70`: a second trap inside `failsafe` (set by the Nitpick runtime)" (CONTROL_REFERENCE:653–655).
- **`sysv_class_eq` (lines 55–67) is unnecessary.** `==` works on enums without payloads; `nio.npk:183` uses `w.ending == NioEnding.CrLf`. FIX: delete it and write `if (a == b)`.
- **`str_eq` (lines 26–38) repeats a builtin.** FIX: use `string_equals` (BUILTIN_REFERENCE:302).
- **`integer_rank` ends in `(*) { pass 0i32; }`** (`c_types.npk:122`). `BitInt`, `Enum`, `Pointer` and `Struct` all silently get rank 0, and a new type kind won't cause a compile error. This gives up the exhaustive `pick` that `00:136` advertises. FIX: list every variant, and handle `BitInt` (rank depends on width) and `Enum` (rank of its underlying type) in a function that takes the `TypeDesc`. Add a rule to BRIEF §3: "No `(*)` arm in a `pick` over an ncc enum unless a comment says why new variants are safe there."
- **Flat structs with unused fields won't scale well.** Every `CirInst` carries a bit-field spec, an atomic order and call fields, whatever its `op`. Nitpick has enums with payloads (TYPE_REFERENCE §9.3), so consider them for `CirInst` and `TypeDesc` before the freeze. This is a design choice, not an error.

## 15. WEAK: contradictions and wrong citations

| Where | Says | Problem | Replace with |
|---|---|---|---|
| `05:101` (AT-04) | "with `0` binary searches" | `01:30` and `05:51` specify "$O(\log L)$" line lookup, which is a binary search | "with no search needed to recover the `FileId`" |
| `05:38` | "`100,000`-seed UBSan-filtered CSmith/YARPGen soak" | AT-25 and `ncc-workspace.toml:28` say 10,000 | "`10,000`-seed" |
| `00:136` | "`CirOp` (`48` variants)" | `cir.npk:26–55` has 63 | "`CirOp` (`63` variants)" |
| `00:136` | "`CKeywordKind` (`56` variants)" | 57 with `NotKeyword` | "`57` variants" |
| `01:39` vs `c_tokens.npk:9` | Paste text is in `FileId = 1`; the header calls paste locations "Virtual" | A pasted token has two locations, and neither text says so | In `c_tokens.npk:9`: "Virtual macro expansion. A pasted token uses a `TokenPaste` expansion whose `spelling_loc` is a physical location in FileId 1" |
| `00:40`, `05:86` vs `03:184` | `ikos-pp` + `ikos-analyzer` vs `ikos` | Two different commands | Pick one; the seed script uses `ikos` |
| `00:15` | "(`D-206`)" for textual IR | D-206 is "`npkg`: build/test, the spawn primitive, the closed-world link" (DECISIONS:15912) | "(`D-067`)" (see BUILD_REFERENCE:195) |
| `00:23`, `diag_catalog.npk:4` | "D-076" for exit codes | D-076 is about buffering (DECISIONS:5739) | Drop the number; I found no decision that sets this table |
| `handles.npk:6` | "D-042" for arenas | D-042 is about kernel identifiers (DECISIONS:2693) | "npkc's own zero-pointer arena architecture" |

---

# WHAT IS GOOD

Keep these:

- **The two-binary split.** A pure, deterministic `ncc-core` and a separate driver suit Nitpick's textual-IR model, and make the compiler easy to test and fuzz.
- **Handles into flat lists, with slot 0 as NONE.** This suits a language with second-class borrows and no garbage collector. Seventeen distinct handle types stop one kind of index being used as another.
- **The vacant-value rule.** `r_align_field` allows 0 and `r_align_nonzero` narrows at the parameter. That is the correct reading of D-308.
- **BRIEF rules 3 and 4** on fallible calls and qualified enum patterns.
- **A named arm for each trap in `failsafe`,** and a stated clause on every `while`.
- **Resetting CIR and the function writer after each C function.** This is the right way to limit memory.
- **A seed that works.** It compiles with no messages, gives the same output at `-O0` and `-O2`, and its emitted program exits 42 (SEED_RESULTS:4–8).
- **The pinned LLVM version and full data layout,** which match Nitpick's own.
- **The outside checks:** the two-way ABI link test, `-O0` against `-O2`, `clang-20` comparison, and the blind final audit. They don't depend on trusting Nitpick or the plans' author.
- **One writer per path and numbered contract change requests.** They will work once the contracts are complete.

# WHAT I DID NOT CHECK

- **I ran nothing:** not `npkc`, `npkg`, Z3, NIKOS, `check_ncc_plan.py` or `verify_seed.sh`. The Nitpick and Python code in my fixes has not been compiled or run.
- **Struct sizes and enum counts are my own counts by hand.** Confirm the sizes with the compiler.
- **I did not have the source of the compiler or `npkg`.** So I can't say whether `npkg` works for outside projects, whether `no-wild` exists as a flag, or how the compiler lays out structs.
- **I read only parts of some specs:** DECISIONS, TYPE_REFERENCE, VERIFICATION_REFERENCE and CONCURRENCY_REFERENCE. I only searched the macro, trait, lexical, AST, TCB and safety documents. A rule there could change a detail above.
- **I did not read** the `nvec`, `ntensor`, `nstr` and `nbridge` libraries, or `OPEN_DECISIONS.md`. Known open faults that affect ncc's coding style may be listed there.
- **I did not review the JSON schema in depth.**
- **I did not judge C semantics, the preprocessor algorithm, the ABI rules or the LLVM IR.** One note for that reviewer: `CirOp` has no integer-to-float or float-to-integer conversion and no float negation.
- **I did not measure performance.** My warnings about stack depth, per-byte indexing and list growth come from the specs, not from tests.
