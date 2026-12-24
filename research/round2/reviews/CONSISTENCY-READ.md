**Verdict: not consistent yet. It needs 50 small find-and-replace edits, grouped into 15 problems.** The seven revised documents agree on most things: the 14 ports, the contract module names, the 30 gate IDs, the CIR additions, the Csmith counts and the bootstrap predicate. The main faults are:
- The TOML, the schema, the dispatch brief and the seed still say what round 1 said.
- Several open questions have since been answered by another document.
- `__builtin_alloca` breaks the entry-block rule.

I ran nothing. Edits are independent unless marked. "→" separates old text from new.

# Problems and fixes

## 1. `ncc-workspace.toml` and the schema contradict rulings 6 and 8

- TOML line 22 says `max_macro_steps    = 1000000`. `01` §3.2 and `04` §4.2 say 50,000,000, and schema line 206 forbids any value above 10,000,000.
- TOML line 20 fixes the parse depth at 512. `04` §4.3 rule 2 says to measure it.
- TOML lines 31–42 keep the `[nitpick_targets]` tables that N3 says to delete.

**FIX.** Apply the schema edit and the macro-step edit together, or the checker will fail.

`ncc-contracts.schema.json`:
```
"maximum": 10000000 }
```
→
```
"maximum": 1000000000 }
```

`ncc-workspace.toml`:
```
max_macro_steps    = 1000000
```
→
```
max_macro_steps    = 50000000
```

```
max_parse_depth    = 512
```
→
```
max_parse_depth    = 512  # provisional: replace with the value measured under 04 §4.3 rule 2
```

```
# Sample Nitpick build manifest entries for the two binaries (`ncc-core` and `ncc`)
[nitpick_targets.ncc_core]
entry     = "src/ncc_core.npk"
output    = "build/ncc-core"
llc_flags = ["-O2", "-filetype=obj", "-relocation-model=static"]
lld_flags = ["-static"]

[nitpick_targets.ncc_driver]
entry     = "driver/ncc.npk"
output    = "build/ncc"
llc_flags = ["-O2", "-filetype=obj", "-relocation-model=static"]
lld_flags = ["-static"]
```
→
```
# The two build roots are nitpick.toml and driver/nitpick.toml (05 §4.2).
```

## 2. The dispatch brief and `verify_seed.sh` contradict ruling 7

- Brief line 8 says the seed "passes `NIKOS` (`ikos`) soundness analysis". `SEED_RESULTS.md`, `03` and the README say that step was not run.
- `AT-03` says "The NIKOS step may not be skipped", but `verify_seed.sh:81` skips it and then prints `[PASS]`.
- `00` §4 states a rule against `(*)` arms. The brief's worker rules omit it.

**FIX** in `phase0-seed/PHASE0-DISPATCH-BRIEF.md`:

```
**live `npkc`-verified Phase-0 contract skeleton**
```
→
```
**`npkc`-compiled Phase-0 contract skeleton**
```

```
has been compiled and verified against the self-hosted Nitpick compiler
```
→
```
has been compiled with the self-hosted Nitpick compiler
```

```
and proven to emit byte-identical LLVM `20.1.8` opaque-pointer C IR that links via `ld.lld` into a native Linux x86_64 ELF binary and passes `NIKOS` (`ikos`) soundness analysis.
```
→
```
and observed to emit byte-identical LLVM `20.1.8` IR that links into a working x86_64 ELF binary. The compiler emitted 107 proof obligations; no solver result is recorded for any of them. The NIKOS step must be recorded with its log before `AT-03` is marked passed.
```

```
Contents & Verified Nitpick Invariants
```
→
```
Contents & Stated Nitpick Invariants
```

```
so Z3 discharges field writes via `limit-subsume`.
```
→
```
. Field writes are `limit` obligations. Calls into a narrowed parameter are `limit-subsume` obligations. Either one keeps its run-time check until Z3 discharges it.
```
(Include the space before `so` in the old text, so that the full stop closes up.)

```
inside `pick (x)` arms over user-defined enums.
```
→
```
inside `pick (x)` arms over user-defined enums.
5. **No `(*)` arm** in a `pick` over an ncc enum unless a comment says why new variants are safe there.
```

`phase0-seed/verify_seed.sh`:
```
  echo "[6/6] NIKOS binary not found at ${IKOS}; skipping optional static-analysis step."
```
→
```
  echo "FAIL: NIKOS binary not found at ${IKOS}; AT-03 needs it." >&2
  exit 1
```

`phase0-seed/nitpick.toml` (the README dropped "High-Assurance" for the same reason):
```
written in high-assurance Nitpick
```
→
```
written in Nitpick (experimental)
```

## 3. The seed code fixes are assigned to nobody

Each document says the code change belongs elsewhere:
- `03` log, N13: "The code fix belongs to `abi_sysv.npk`."
- `02` log, N14: "The code change is in `c_types.npk`."
- `05` log introduction: N13 asks "for changes only in other documents, the seed or the checker."

The code is unchanged. `abi_sysv.npk:39–40` and `112–120` still have N13's fault, and `integer_rank` still ends in `(*)`. No row in `05` lists these jobs, so the tag could freeze the faults.

**FIX** in `05` §4.1:
```
**Freeze rule**: tag only after one engineer has carried `int main(void){return 1+2;}` and one struct-returning function through every contract by hand.
```
→
```
**Freeze rule**: tag only after one engineer has carried `int main(void){return 1+2;}` and one struct-returning function through every contract by hand.

**Seed corrections before the tag** (not made yet):
- `WP-01`: correct the decision citations in `diag_catalog.npk` and `handles.npk`, and the paste-location comment in `c_tokens.npk` (N15).
- `WP-02`: limited `gp_cost`/`xmm_cost` and the simpler budget update in `sysv_allocate_param` (N13); aggregates-only `byval` rollback (C19, `03` §2.2); an exhaustive `integer_rank` that ranks `BitInt` and `Enum` from the `TypeDesc`, and `==` in place of `sysv_class_eq` (N14).
- `WP-05`: a loop over all 64 `sysv_merge_classes` pairs (N6); a write-all loop, `string_equals`, and I/O errors handled in `main` rather than `failsafe` (N14).
```

**FIX** in `03`, log:
```
| N13 | APPLIED | No text change | The code fix belongs to `abi_sysv.npk`.
```
→
```
| N13 | PARTLY APPLIED | No text change | The code fix belongs to `abi_sysv.npk` and has not been made there; `05` §4.1 lists it.
```

## 4. README: work-package count and header gate disagree with `05`

- README lines 14 and 25 give "48 round-1" packages plus unnumbered additions. `05` and the checker have 51, `WP-00`..`WP-50`.
- README line 25 counts C5's header gate beside the 30. `05` made it part of `AT-19`.

**FIX** in `README.md`:

```
(the **48 round-1 work packages `WP-00`..`WP-47`**, plus the round-2 additions: `WP-48` for soft float, and packages for labels as values and extended inline asm)
```
→
```
(**51 work packages, `WP-00`..`WP-50`**: the 48 of round 1, plus `WP-48` for soft float, `WP-49` for labels as values and `WP-50` for extended inline asm)
```

```
the **48 round-1 mechanical work packages (`WP-00`..`WP-47`)** plus the round-2 additions (`WP-48` soft float, labels as values, extended inline asm)
```
→
```
**51 mechanical work packages (`WP-00`..`WP-50`)**, including the round-2 additions (`WP-48` soft float, `WP-49` labels as values, `WP-50` extended inline asm),
```

```
the **30 numbered acceptance gates (`AT-01`..`AT-30`)** plus the Stage 1 system-header gate added by review finding C5, and
```
→
```
the **30 acceptance gates (`AT-01`..`AT-30`)** (the Stage 1 system-header check from finding C5 is part of `AT-19`), and
```

```
the new Stage 1 system-header gate is listed beside the 30 numbered gates.
```
→
```
the new Stage 1 system-header check is named as part of `AT-19`.
```

## 5. `musl` in Rung 4

`04` line 100 says musl "is a libc to link against here, not a program `ncc` must compile". The README ladder and `05`'s `WP-45` still list it as a target.

**FIX** in `README.md`:
```
-> `musl` & SQLite 3 ->
```
→
```
-> SQLite 3 (with `musl` or `glibc` as the libc) ->
```

**FIX** in `05`:
```
Rung 4 (`musl` & `sqlite3.c`)
```
→
```
Rung 4 (`sqlite3.c`, linked against `glibc` or `musl`)
```

## 6. Ruling 3 (scalar doubles in `M1`) is not applied to the test table

- Ruling 3 says "scalar doubles are in M1".
- `04`'s table puts `float`/`double` only in `M3`.
- `05` §3 limits Stage 1 to "integer and pointer scalars", while its own `WP-22` row says "integer, floating and pointer scalars".

Ruling 1's wording does say "integer and pointer scalars", so **the arbiter should confirm this reading**. These edits follow the more specific ruling 3.

**FIX** in `04`:
```
recursion, `<= 6`-arg scalar calls.
```
→
```
recursion, `<= 6`-arg scalar calls, scalar `double` constants, arithmetic, comparisons and conversions.
```

```
`float`/`double`/`long double`, function pointers
```
→
```
`float`/`long double`, `double` parameters and returns, function pointers
```

**FIX** in `05` §3:
```
is limited to integer and pointer scalars, direct calls
```
→
```
is limited to integer, pointer and `double` scalars, direct calls
```

## 7. `__builtin_alloca` breaks the entry-block rule

`03` §4.2 and `WP-38` require `__builtin_alloca`, which needs a dynamic `alloca` where it is called. `03` §1.1 allows a "single exception" for VLAs and "no others", and `WP-29` and `AT-16` say the same. As written, `cir_verify` would reject every `__builtin_alloca` call outside `%entry`.

**FIX** in `03` §1.1:
```
With the single exception of automatic VLAs (below), zero
```
→
```
With two exceptions, automatic VLAs (below) and `__builtin_alloca` (§4.2), zero
```

```
exempt these `alloca`s and no others.
```
→
```
exempt these `alloca`s and those of `__builtin_alloca`, and no others.
```

**FIX** in `05`:
```
except those of automatic VLAs
```
→
```
except those of automatic VLAs and `__builtin_alloca`
```

```
except the dynamic slots of automatic VLAs
```
→
```
except the dynamic slots of automatic VLAs and `__builtin_alloca`
```

## 8. `05` §3 stage lists omit parts that §4.3 schedules

§3 promises that "The lists below say which part lands where." §4.3 also gives:
- **Stage 2:** scope to `WP-38` (atomic families), `WP-39` and `WP-42` (`M2`, `M3`).
- **Stage 3:** scope to `WP-39`, `WP-40` and `WP-42` (`M4`).

**FIX** in `05`:
```
and the remaining scope of `WP-22`, `WP-27`, `WP-35`) — Aggregates
```
→
```
the `M2` and `M3` tests of `WP-42`, the atomic builtins of `WP-38`, the Stage 2 wiring of `WP-39`, and the remaining scope of `WP-22`, `WP-27`, `WP-35`) — Aggregates
```

```
the automatic VLAs of `WP-28`, and optionally `WP-32`) — Conformance
```
→
```
the automatic VLAs of `WP-28`, the `M4` tests of `WP-42`, the Stage 3 scope of `WP-39` and `WP-40`, and optionally `WP-32`) — Conformance
```

## 9. `03` lacks package numbers and a gate ID that `05` has fixed

**FIX** in `03`:
```
(required because ncc defines `__GNUC__`; work package assigned in `05` §4)
```
→
```
(`WP-49`; required because ncc defines `__GNUC__`)
```

```
**Extended inline asm** (work package assigned in `05` §4)
```
→
```
**Extended inline asm** (`WP-50`)
```

```
**Stage 1 gate:** `-fsyntax-only`
```
→
```
**Stage 1 gate (part of `AT-19`):** `-fsyntax-only`
```

## 10. `AT-17` cannot pass as a literal match

`AT-17` requires a match with "`clang-20` IR signatures". `03` §3 forbids emitting `noundef`, which clang emits. `03`'s open question 6 already proposes the answer.

**FIX** in `05`:
```
match `clang-20` IR signatures across
```
→
```
match `clang-20` IR signatures (types and the attributes `signext`, `zeroext`, `byval`, `sret` and `align` only) across
```

## 11. Rung 1 libc: "and" against "or" (inherited from round 1)

`AT-21` requires "both `musl` and `glibc`". `04`'s Rung 1 row says either.

**FIX** in `04`:
```
| `musl` or `glibc` | `CC=ncc`: QOI
```
→
```
| `musl` and `glibc` | `CC=ncc`: QOI
```

## 12. `04` names a script no package owns (inherited from round 1)

`04` line 32 uses `tools/oracle/fetch_external_suites.sh`. Since `WP-44` now fetches the corpus, it should own the script.

**FIX** in `05`:
```
`tools/oracle/csmith_diff.py`, `tools/oracle/run_c_testsuite.py` |
```
→
```
`tools/oracle/csmith_diff.py`, `tools/oracle/run_c_testsuite.py`, `tools/oracle/fetch_external_suites.sh` |
```

## 13. The checker's own comments are out of date

The code uses 51. The docstring and one comment do not.

**FIX** in `check_ncc_plan.py`:
```
Contiguous 48 Work Packages (`WP-00`..`WP-47`)
```
→
```
Contiguous 51 Work Packages (`WP-00`..`WP-50`)
```

```
across all 40 parallel track WPs (`WP-06`..`WP-45`).
```
→
```
across all 43 parallel track WPs (`WP-06`..`WP-45`, `WP-48`..`WP-50`).
```

```
# Parse 48 Work Packages in 05 §4
```
→
```
# Parse 51 Work Packages in 05 §4
```

## 14. README describes TOML content that isn't there (inherited; its open question 5)

**FIX** in `README.md`:
```
target triples, CRT search paths, `[[test]]` suites, and fuzzing budgets)
```
→
```
target triples, default libc, resource limits, and oracle seed budgets)
```

## 15. Open questions that are now answered

These still say UNSURE, although another document or a fix above settles them. Each edit changes only the lead-in and keeps the original text.

**FIX** in `README.md`:
```
**UNSURE: final work-package count and IDs.**
```
→
```
**SETTLED by `05`: 51 packages; `WP-49` is labels as values, `WP-50` is inline asm.** Original question:
```

```
**UNSURE: ID of the system-header gate.**
```
→
```
**SETTLED by `05`: it is part of `AT-19`.** Original question:
```

```
**UNSURE: `musl` in Rung 4.**
```
→
```
**SETTLED by `04`: `musl` is only a libc to link against.** Original question:
```

```
**UNSURE: the `ncc-workspace.toml` row.**
```
→
```
**SETTLED: the row now describes the file as it is.** Original question:
```

**FIX** in `00`:
```
**UNSURE: who owns the new contract modules.**
```
→
```
**SETTLED by `05` §4.1: `WP-01` writes `session`, `source`, `pp` and `c_lex`; `WP-02` writes `c_ast`, `sema` and `emit`.** Original question:
```

**FIX** in `03`:
```
**UNSURE: work-package numbers**
```
→
```
**SETTLED by `05` (`WP-49` and `WP-50`): work-package numbers**
```

```
**UNSURE: how `AT-17` compares signatures.**
```
→
```
**SETTLED: `AT-17` now compares types and ABI attributes only.** Original question:
```

**FIX** in `04` (the first depends on problem 6):
```
**UNSURE: are scalar doubles in `M1`?**
```
→
```
**SETTLED by ruling 3: yes, and the §1 table now says so.** Original question:
```

```
**UNSURE: who runs Rung 1 in Stage 2?**
```
→
```
**SETTLED by `05`: `WP-45` is labelled Stage 2, and its Rung 1 scripts land there.** Original question:
```

**FIX** in `05` (the first depends on problem 6):
```
**UNSURE: where the scalar `double` tests go.**
```
→
```
**SETTLED by ruling 3: scalar `double` tests are in `M1`.** Original question:
```

```
**UNSURE: the numbers `WP-49` and `WP-50`.**
```
→
```
**SETTLED: all documents and the checker now use these numbers.** Original question:
```

# One conflict I can't settle

**The `AT-19` header check may not be reachable in Stage 1.** It needs `-fsyntax-only` to pass on "every ISO C and common POSIX header". Those headers declare structs, but record layout (`WP-20`) and aggregate checking are Stage 2. "Every ISO C header" also includes `<complex.h>`, while `__STDC_NO_COMPLEX__` is 1. The arbiter should either move the check to Stage 2 or limit it to a named header list.

# Rulings

| Ruling | Result |
| :--- | :--- |
| 1 Stages | Same partition everywhere. The `05` §3 lists are incomplete (problem 8), and `04` had a stale question. |
| 2 Contracts | Same modules, ops and freeze rule in `00`, `01`, `02`, `03` and `05`. The seed has none of the additions yet, as `00` says. |
| 3 Soft float | `WP-48`, path, Stage 1 and 1,000,000 strings agree. `M1` doubles are not applied (problem 6). |
| 4 GNU features | Applied. `__builtin_alloca` conflicts with the verifier rule (problem 7). |
| 5 VLAs | Consistent in `00`, `02`, `03`, `04` and `05`. |
| 6 Build | Consistent in `00` and `05`. Contradicted by the TOML (problem 1). |
| 7 Claims | Applied in all seven documents. Not applied in the brief or `verify_seed.sh` (problem 2). |
| 8 Traps, limits | Applied in `00`, `01`, `02`, `04` and `05`. Contradicted by the TOML and schema (problem 1). |
| 9 Counts | Consistent everywhere, including the TOML's Csmith count. |
| 10 Open questions | Every document has the section. Eleven entries are settled by other text or by the fixes above (problem 15). |

# Revision logs

I checked these rows against the text:

| Document | Rows checked | Result |
| :--- | :--- | :--- |
| `00` | N4, N8, N9, N12, C15 | All borne out. The memory table's widths and total also add up. |
| `01` | N4, N9, C8, C9, C20 | All borne out. |
| `02` | C1, C7, C11, C13, C14 | All borne out. |
| `03` | C10, C11, C19, ruling 7, N13 | Four borne out. **N13 is marked APPLIED, but the code it relies on is unchanged** (problem 3). |
| `04` | N4, N8, C6, C20, C21 | All borne out. |
| `05` | C2, C3, C6, N7, C20 | All borne out. |
| README | N6, N11, C4, C5, N15 | Borne out as written. C5's placement conflicts with `05` (problem 4). |

# Damage

I found no round-1 content lost without a finding behind it. I compared all seven documents with their originals by eye. The deletions I noticed each trace to a finding or ruling:
- the `typedef int T; T x;` walk-through in `02` (C13)
- the `WildLeak` gates (N8)
- the Csmith warning and non-zero-exit filters (C20)
- the inline-asm and VLA descope items (C4, C7)
- the `tcc` alternative in `AT-29` (C6)

# What I did not check

- I did not run the checker, the seed or any of these edits. I judged that each old text occurs once from reading, not with a script.
- I did not diff the `.npk` files against round 1. I read five of the six round-2 contract files and `ncc_seed.npk`; I did not open `handles.npk`.
- I checked only a few Nitpick spec citations: the `use` cycle rule, the `[verify]` table, `--record` and default signal handling.
- I did not recheck C semantics, ABI rules, LLVM syntax or link recipes beyond agreement between documents.
- I did not check outside claims, such as project sizes, licences and glibc or clang behaviour.
- I did not assess the line estimates or the proposed `fn:` names, which `05` itself marks as unsettled.
