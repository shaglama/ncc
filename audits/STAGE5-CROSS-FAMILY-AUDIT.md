# Stage 5 cross-family audit of npkcee

Sol (OpenAI GPT family) audited Claude-family work at commit `269c5d5c6a36ee4983900f56844fcc8db132aa37`. The review target was x86-64 Linux, System V LP64.

| Verdict | Result |
| --- | --- |
| Soundness | **Fail.** Valid C loses required evaluations and a volatile read. A supported GNU range initializer repeats an evaluation. |
| System V calling rules | **Fail.** GCC 12.2 exchanges fail in both directions for a record with an unnamed nonzero-width bit-field. The psABI wording leaves this case under-specified. Clang and npkcee agree on the minimized case. |
| Rebuild, AT-29 | **Not decided.** The diagnostic npkcee build satisfied the object comparisons and passed the external C suite. The build of record stopped at the Nitpick IR checksum. |

**AT-30 `--elide` was not done.** The `npkg verify --record` prerequisite is unavailable as documented in [WORKSPACE.md](../WORKSPACE.md).

## Environment and provenance

GCC 12.2.0 (Debian 12.2.0-14+deb12u1), Clang/opt/llc/LLD 20.1.8 (LLVM revision `87f0227cb60147a26a1eeb4fb06e3b505e9c7261`), GNU binutils 2.40, glibc 2.36, Git 2.39.5, Python 3.14.11, GNU Bash 5.2.15 and GNU coreutils 9.1. Kernel Linux 6.1.0-58-amd64. Codex CLI 0.177.4. The initial and resumed sessions used GPT-6.2 Sol.

The first build started the prescribed core-then-driver sequence from a scratch export of the audited commit. The core build stopped at the shell network fetch before it could start the driver build. The seed, runtime and Nitpick inputs were recovered by blob hash from the pinned revision `2165e9add77dfcb881ee70b976468a9aaa153e56`. The bootstrap produced IR with SHA-256 `45f1bab958b98e0e1a9a7d8f0cf0393fc228b4e525fda3d0a8cc9468b66f6e54`, while `scripts/common.sh` requires `820ee6253cfe4bed2972d26ae8a7d919dcf63b08515a592924347f57cb56213b`. A further self-emission also differed. The documented `NITPICK` override let both build scripts complete for diagnostic use. All 86 tracked build inputs in the npkcee scratch export match the audit commit. The runtime observations below use that diagnostic build, with the corresponding paths traced in the pinned npkcee source.

I checked the prior session's tool-call metadata and command log against the barred paths. The one broad search mentioning those paths expressly excluded them and the README. The record shows no access to the barred materials. The ABI expectations at 10:24 precede the ABI IR and runs. The audit log also shows that the prior session opened `abi/sysv.npk` before it wrote down those expectations, so I cannot verify the brief's stronger ABI-text-only requirement. The eight reproducer files were saved at 10:31–10:32 Eastern. I froze the blind draft at 19:03:22 UTC on 2026-12-26 before opening `AUDIT-2.md`, the author tests or the README results. The draft and freeze timestamp are retained in `work/`.

Reference texts are [WG14 N2310 with changes from C17 marked](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n2310.pdf), [AMD64 psABI 1.0](https://course.ccs.neu.edu/cs3650sp23/l/02/x86-64-sysv-abi.pdf), and [LLVM 20 LangRef](https://releases.llvm.org/20.1.0/docs/LangRef.html).

## Blind findings

All seven findings below apply to the audit commit above. Run the commands from the repository root. The evidence scripts and logs are in the job's sibling `work/` directory.

```sh
export PATH="$HOME/muse/tools/LLVM-20.1.8-Linux-X64/bin:$PATH"
audit_work="$(cd ../work && pwd)"
npk="$audit_work/npkcee-build/build/npkcee"
```

### B1. Critical. GCC exchanges shift registers for an unnamed bit-field

[Caller](findings/unnamed-bitfield-caller.c) and [callee](findings/unnamed-bitfield-callee.c). All arguments and named members are initialized, the translation units declare compatible types, and the code never reads the unnamed bits. The bit-field's base type is an implementation-defined GNU C type on this target (C17 §6.7.2.1 ¶5, ¶11–12 and §6.7.9 ¶9). The interoperability failure is governed by AMD64 psABI §3.1.2 and §3.2.3. The merge rules distinguish INTEGER from NO_CLASS padding. The text leaves room for the GCC/Clang disagreement over a nonzero-width unnamed field. [GCC discussion of the ABI ambiguity](https://mail-archive.com/gcc-bugs%40gcc.gnu.org/msg932324.html).

```sh
for opt in O0 O2; do
    for pair in gcc:gcc npk:gcc gcc:npk npk:npk clang:npk npk:clang; do
        for unit in caller callee; do
            if [ "$unit" = caller ]; then cc=${pair%:*}; else cc=${pair#*:}; fi
            case "$cc" in gcc) compiler=gcc ;; npk) compiler="$npk" ;; clang) compiler=clang-20 ;; esac
            "$compiler" -std=c17 "-$opt" -c "audits/findings/unnamed-bitfield-$unit.c" \
                -o "$audit_work/unused-bitfield-$unit.o"
        done
        gcc -no-pie "$audit_work/unused-bitfield-caller.o" "$audit_work/unused-bitfield-callee.o" \
            -o "$audit_work/unused-bitfield"
        "$audit_work/unused-bitfield"
        printf '%s %s exit %s\n' "$pair" "$opt" "$?"
    done
done
```

Expected exit 0 for GCC interoperability. Both GCC/npkcee mixes exit 1 at both optimization levels. GCC/GCC, npkcee/npkcee and both Clang/npkcee mixes exit 0. `classify_into` in `src/abi/sysv.npk` skips unnamed bit-fields. In this case npkcee and Clang pass `x` in RDI and `tail` in RSI. GCC 12.2 assigns an INTEGER slot to the first eightbyte, placing `x` in RSI and `tail` in RDX. The two-slot npkcee signature is visible before LLVM optimization. The failure concerns the brief's GCC interoperability requirement.

### B2–B6. Critical. Silent wrong code in valid C

These commands exercise the six single-file programs at both optimization levels and save the front-end IR. The GCC executable is the independent comparison. The prior GCC address and undefined-behavior sanitizer runs exited 0 for each program.

```sh
for f in conditional-sideeffect logical-sideeffect atomic-order atomic-fence volatile-record range-once; do
    std=c17
    if [ "$f" = range-once ]; then std=gnu17; fi
    for opt in O0 O2; do
        for cc in gcc npk; do
            if [ "$cc" = gcc ]; then compiler=gcc; else compiler="$npk"; fi
            "$compiler" -std="$std" "-$opt" "audits/findings/$f.c" -o "$audit_work/$f.$cc.$opt"
            "$audit_work/$f.$cc.$opt"
            printf '%s %s %s exit %s\n' "$f" "$cc" "$opt" "$?"
        done
    done
    "$npk" -std="$std" -O0 -S -emit-llvm "audits/findings/$f.c" -o "$audit_work/$f.ll"
done
```

**B2. Conditional evaluation drops the compound literal initializer.** [conditional-sideeffect.c](findings/conditional-sideeffect.c). GCC exits 0 and npkcee exits 1 at both levels. C17 §6.5.15 ¶4 requires evaluation of the controlling operand, and §6.5.2.5 governs the initialized compound literal. The literal has automatic storage and its address is valid. Its initializer increments a separate initialized integer once, with the subsequent read in a later full expression. `truth_of` recognizes the nonnull address and `choice` replaces the conditional with the selected arm, losing the initializer evaluation.

**B3. Logical evaluation drops the pointer offset.** [logical-sideeffect.c](findings/logical-sideeffect.c). GCC exits 0 and npkcee exits 1 at both levels. C17 §6.5.13 ¶3–4 requires the left operand of `&&` to be evaluated first. The pointer addition selects element 1 of a two-element array (§6.5.6 ¶8). It reads no array element and the increment is sequenced before the later test of `n`. `truth_of` reasons about the base of the pointer arithmetic and `logical` drops the computation of the offset along with the left operand.

**B4. Atomic load drops evaluation of the memory-order argument.** [atomic-order.c](findings/atomic-order.c). GCC exits 0 and npkcee exits 1 at both levels. C17 §7.17.7.2 allows a relaxed load and §6.5.2.2 ¶10 requires argument evaluation. The comma in the argument sequences the one increment before it yields `memory_order_relaxed` (§6.5.17 ¶2). The atomic is initialized and accessed in a single thread. The emitted load is `seq_cst` and the increment is absent. `order_of` in `src/lower/built_in.npk` classifies an expression that is not an integer AST constant as sequentially consistent and the load path skips lowering the order operand as a value.

**B5. Atomic fence drops evaluation of the memory-order argument.** [atomic-fence.c](findings/atomic-fence.c). GCC exits 0 and npkcee exits 1 at both levels. C17 §7.17.4.1 ¶2 gives a relaxed fence no ordering effect, while §6.5.2.2 ¶10 and §6.5.17 ¶2 still require the increment. A single thread increments an initialized integer and tests it in a later full expression. The emitted IR has a `seq_cst` fence and no increment. The fence path has the same missing order-operand evaluation as B4.

**B6. Volatile aggregate initialization loses the volatile read.** [volatile-record.c](findings/volatile-record.c). C17 §5.1.2.3 ¶2 and ¶6 and §6.7.3 ¶7 require the access according to the abstract machine on this target. The initialized volatile structure and destination are distinct, the source is read by a volatile-qualified lvalue, and the copy is never used to obtain a value. Both binaries exit 0. At `-O0` the npkcee IR uses `llvm.memcpy` with `isvolatile=false`. At `-O2` its machine code for `main` has no load from `source`. GCC emits that load and Clang marks its front-end copy volatile. The source-read path in `read_place` can return the address of an aligned record without recording the read's volatile qualification. Later initialization uses the destination's qualification. [LLVM 20 volatile accesses and memcpy](https://releases.llvm.org/20.1.0/docs/LangRef.html#volatile-memory-accesses).

```sh
"$npk" -O2 -S audits/findings/volatile-record.c -o "$audit_work/volatile-record.npk.s"
gcc -O2 -S audits/findings/volatile-record.c -o "$audit_work/volatile-record.gcc.s"
clang-20 -S -emit-llvm audits/findings/volatile-record.c -o "$audit_work/volatile-record.clang.ll"
```

### B7. Critical. GNU range designator evaluates its initializer twice

[range-once.c](findings/range-once.c). Run the same reproduction loop above with `std=gnu17`. GCC exits 0 and npkcee exits 1 at both levels. GCC's GNU C specification requires one evaluation of the value for the whole range. C17 §6.7.9 gives the underlying initializer rules and the range syntax extends its grammar. Two in-bounds elements receive the yielded value 4, and the single increment makes the initialized `x` become 5. There is no unsequenced access. `repeat` in `src/parse/initializer.npk` duplicates the initializer item for each index and lowering evaluates each copy independently. [GNU range-initializer semantics](https://gcc.gnu.org/onlinedocs/gcc/Designated-Inits.html).

## Coverage and limits

The blind source record contains full reads of `sema/convert.npk`, `sema/layout.npk`, `abi/sysv.npk` and `parse/initializer.npk`. The review examined conversion and operator handling, lowering, layout, initialization, constants, selected software floating-point paths, calls, LLVM emission and preprocessing. The earlier session opened ABI implementation before finishing the initializer review. The main C17 clause groups were §§6.3, 6.5, 6.7.2.1, 6.7.9 and 6.10.1. A source read and passing probes establish the cases described here. They do not establish a proof for every path.

- The hand-derived ABI matrix (`work/abi-expectations.md`) agreed with the inspected signatures and mixed-object executions at both levels for narrow integer parameters, mixed and all-SSE records, hidden results, register exhaustion, `__int128`, long double, both complex cases, a 128-bit vector, packed unaligned fields and variadic register/overflow arguments. The 160-record generated matrix extended this check. Five IDs failed at least one GCC exchange (`S11`, `S22`, `S66`, `S99`, `S154`), with the unnamed field issue represented by B1. The matrix compares caller/callee combinations independently at both levels. `S99` did not fail the npkcee-to-GCC direction at `-O2`.
- GCC and npkcee agreed across 576 generated integer expressions and the hand-written signed comparison, sequencing, ordinary bit-field assignment, aligned bit-field, selected floating constant and long-double cases. Preprocessor probes covered integer signedness, branch evaluation and character constants. Both compilers rejected a comma expression as the enum value in the diagnostic probe. One exploratory designated copy case returned 1 under both compilers, so it supplied no differential evidence.
- External program jsmn passed its own 16 tests in each of default, strict, parent-link and combined configurations at `-O2` under both compilers (`work/jsmn.log`). The source was recovered by versioned blobs. The chibicc results are below.
- Coverage excludes a full preprocessor/directive survey, all invalid-C diagnostics, exhaustive floating-point or memory-model conformance, differential debugging and an exhaustive driver-option audit. The C/LLVM review does not certify GNU assembly constraint combinations, arbitrary indirect dynamic calls, every over-alignment derivation or mixed-language unwinding. The open features in `STAGES.md` were outside the verdicts.

### IR promises

The inventory is for text npkcee authors in `src/emit/`, with intrinsic attributes canonicalized by LLVM kept identifiable. `-S -emit-llvm` is before user optimization passes, but can already reflect LLVM assembly and canonical printing.

| Emission | Basis and limits |
| --- | --- |
| `nsw` on add/sub/mul | Ordinary signed overflow is outside defined C17 behavior (§6.5 ¶5). The arithmetic lowering sets the wrap bit for unsigned, `-fwrapv`, bit-precise and vector operations. Internal offsets and checked arithmetic are separately marked for wrapping where inspected. No `nuw`, `exact`, `inbounds` or fast-math flags were found in the front-end instruction emitter. |
| Load/store, memcpy/memset, fixed and dynamic alloca, byval/sret, object, string and function alignment | Fixed and variable stack allocations and definitions request storage of the stated alignment. Object alignment comes from declaration/type layout and the target's array rule, with string alignment from element width. Derived place alignment is capped by offsets/packing, copies use a common lower alignment, and byte access can use align 1. ABI memory calls use stack-slot alignment for `byval` and result-type alignment for `sret`. Passing samples exercise ordinary and packed layout. Arbitrarily packed atomic RMW/CAS and dynamically supplied alignment were not established exhaustively. |
| `signext`, `zeroext`, `byval`, `sret` | ABI classifier selects signed and unsigned narrow scalar extension or typed memory slots. Caller, declaration and definition consume the same classifier. Baseline mixed tests passed. Aggregate class selection has the GCC compatibility failure in B1. |
| `volatile`, intrinsic volatility booleans, `atomic` and orderings | Scalar place qualifiers, atomic value paths and memory order supply the flags. `monotonic`, `acquire`, `release`, `acq_rel` and `seq_cst` encode the respective orders, with consume treated as acquire. `syncscope("singlethread")` is reserved for a signal fence. B4–B6 show evaluation or qualifier loss before emission. Complete success/failure order validation, minimum alignment of RMW/CAS and every fallback from runtime orders were not established. |
| `noreturn`, `returns_twice` | Driven by declarations/known builtins, and propagated to direct call sites. `noreturn` relies on the declaration contract and C17 §6.7.4 ¶8. `returns_twice` preserves the LLVM treatment for setjmp-like calls. External assembly and arbitrary attributed indirect calls were outside the proof. |
| `asm sideeffect`, `elementtype`, tied operands, clobbers and `callbr` labels | Parser/lowering carry volatility, memory operand shapes, GNU ties/clobbers and goto targets into LLVM's inline-assembly representation. These properties depend on matching the selected operand constraints to lowering. The full GNU constraint grammar was not proved. |
| `alwaysinline`, `noinline`, `inlinehint`, `uwtable`, `noredzone`, `frame-pointer`, `no-builtins`, `target-cpu` | Inlining flags are mutually exclusive preferences or requirements from parsed declarations. The remaining flags select code generation policy from options and the fixed target. `uwtable` requests unwind-table emission. |
| `nounwind`, `no-trapping-math` | Emitted globally for definitions. The normal C execution model and default floating environment motivate them. External unwinding and nondefault trapping environments were not verified. They remain open promises outside the tested paths. |
| Linkage, visibility, `dso_local`, `thread_local`, `constant`, `unnamed_addr`, sections, ctor/dtor and used lists | Source linkage, inline rules, weak/common markers, storage and visibility plus PIC/PIE choices determine globals and definitions. String addresses may be merged under C17 §6.4.5 ¶7. `constant` is selected from nonvolatile const qualification. Ctor/dtor and used arrays use appending linkage and the LLVM metadata section when needed. Interposition and all attribute combinations were not verified. |
| Module flags and metadata | Target data layout, `wchar_size=4`, unwind-table mode, PIC/PIE levels, DWARF 5 and debug-info version 3 encode the LP64 target, option state and debug emitter format. Location and type metadata derive from source locations and types. `DIFlagBitField`, `DIFlagFwdDecl`, `DIFlagArtificial`, `DIFlagVector`, `DIFlagPrototyped`, `DISPFlagDefinition`, `DISPFlagLocalToUnit` and `DISPFlagOptimized` describe source type shape and definition, linkage or optimization state. Debug fidelity and the fixed `DW_LANG_C11` tag across modes were not verified. |
| Intrinsic attributes, `poison` construction and `unreachable` | LLVM supplies canonical intrinsic declarations and attributes such as `immarg`, `nocapture`, `noalias` and memory effects. Front-end immediates are literals and memory accesses must meet each intrinsic's contract. In splats and paired returns the selected/returned lanes are explicitly filled. `unreachable` models trapping or source-promised unreachable control flow. Full justification of each builtin argument precondition was outside this review. |

### Rebuild evidence

The shell clone of chibicc was blocked by network access. The prior run restored upstream blobs for `90d1f7f199cc55b13c7fdb5839d1409806633fdb` and checked their Git hashes. The local staged tree is `11ae364473575406382b86d78ab3e8b4b4775cb9`. S1 used the diagnostic npkcee, R1 used Clang 20.1.8, and R2/S2/S3 used their predecessor copied to the identical invocation path `./chibicc` from within that source directory. All legs used `-std=c11 -g -fno-common -c` and linked with `clang-20 -no-pie`. An earlier comparison used distinct compiler paths which changed the debug bytes. The final same-path comparison found all nine objects identical across S2, S3 and R2. Each of S1 and S2 passed 41 of 41 upstream C tests. This harness ran chibicc with `-c` and linked with Clang. Each stage also passed 49 upstream driver checks in a scratch copy of the driver script with link sections omitted to honor the brief's compile-only requirement. The omitted sections exercise chibicc's own linking and linker arguments. Their status is untested here.

`work/chibicc-rebuild.sh`, `work/chibicc-cmp.log`, `work/blind/run-chibicc-tests.sh` and `work/chibicc-{S1,S2}-tests.log` contain the exact rebuild and suite evidence. The supplementary driver evidence is in `work/run-chibicc-driver-compile.sh` and `work/chibicc-{S1,S2}-driver-compile.log`. The AT-29 verdict remains open pending a build of record through the Nitpick checksum gate.

## Part 2. Author test coverage

### Would the author’s tests have seen the blind findings?

The assessment covers the in-tree suites and the author’s documented seeds. The complete third-party suites were unavailable for execution.

| Finding | Would the existing tests have seen it? | Evidence and a test that would |
| --- | --- | --- |
| B1 | **No in the author’s GCC run. The generator can expose it.** | `abi.py` can emit unnamed nonzero-width bit-fields and exercises both GCC directions, but all 1,000 prescribed GCC functions passed. Its Clang oracle shares the minimized convention. Pin a record whose first eightbyte is occupied by an unnamed field and follow it with an integer argument. |
| B2 | **No in the inspected tests.** | `pointers.c` checks a compound literal with a constant initializer, `control.c` checks nested conditionals, and `precedence.py` has no address-of compound-literal operand with an effect. Check an increment in the initializer of the known-nonnull condition alongside the selected value. |
| B3 | **No in the inspected tests.** | `control.c` checks side effects in scalar short-circuit expressions. The operands in `precedence.py` use fixed reads or calls without this effect. Check an increment embedded in the offset of a known-nonnull array-derived pointer on the left of `&&`. |
| B4 | **No.** | `atomics.py` supplies fixed order tokens and matches atomic instruction text. An executable C test must observe both the loaded value and the effect of evaluating a runtime order expression. |
| B5 | **No.** | `atomics.py` and `run/atomics.c` use constant order tokens. A relaxed fence can emit no synchronization instruction, so separately assert that its argument still executes. |
| B6 | **No.** | `run/records.c` copies a volatile record and prints a field, an observation that can pass with a nonvolatile copy. `accesses.py` emits scalar operations on member paths and extracts only scalar volatile `load`/`store` text. It cannot distinguish the false and true volatility operands of the aggregate memcpy in this case. Check volatile aggregate IR or an optimized access observable independently of the copied value. |
| B7 | **No in the inspected cases.** | `run/initializers.c` and `run/overrides.c` use constant values in GNU ranges. `data.py` compares static bytes and its array designators cover individual elements. `random_c.py` also uses only single-index designators. A result check needs both the element values and the initializer’s evaluation count. |

I ran the unmodified focused suites from a scratch export of the audit commit. All 43 in-tree C programs passed, as did the 765 atomic IR cases, 500 access programs (8,655 observed accesses), 15,000 precedence expressions, 200 data programs (2,400 variables), 200 Clang exchange functions and the 1,000 GCC exchange functions starting at seed 5000. For `random_c.py`, Python 3.14's multiprocessing fork server was blocked by the sandbox. A scratch launcher used a thread pool for the same generation and subprocess checks. All 100 programs passed. The exact invocations and outcomes are in `work/run-author-focused.sh`, `work/author-*.log` and `work/run-random-thread.py`.

The suite fetch stopped at the first pinned repository because GitHub DNS was unavailable to shell commands. The approval request for the fetch failed in this noninteractive run. The full short and long suites, external project suites, planted mutations and Z3 proofs were not run. Some pinned external cases were available individually through GitHub and were checked as described below.

### Clause coverage and generator boundaries

- **§6.5 expressions.** The precedence and scalar programs cover many value results and some sequencing. The conjunction of compile-time truth and an observable controlling evaluation in §§6.5.13 and 6.5.15 is absent in the inspected cases for B2–B3. I also found no test for re-evaluating the same block-scope compound literal occurrence and observing its single-object identity under §6.5.2.5 ¶8. The integer proof models §6.3.1 promotions and common types for modeled target scalars and checks §6.5 operators over argument values and definedness predicates. It has no model for the evaluation effects or object identity in these findings.
- **§§6.6–6.7 constants and declarations.** Static-data tests check object bytes and relocations, and the diagnostic tests cover some forbidden constant expressions. They cannot establish the execution effects of automatic initializers or volatile accesses in §§6.7.9 and 6.7.3. `run/pointers.c` uses `restrict` through a simple pointer. I found no focused check of the permitted outer-to-inner transfer between restricted pointer objects in §6.7.3.1 ¶4.
- **§§6.8–6.10 statements, external definitions and preprocessing.** `leaving.py` varies cleanup and variable-length-array scopes, `linkage.py` checks selected symbol properties, and `random_pp.py` compares macro tokens and conditional expressions. These are limited oracles. I did not establish a clause-by-clause coverage result for all statements, external definitions or directives.
- **Generator reach.** `random_c.py` builds `?:` and `&&` from generated value expressions. Its expression grammar omits a side-effecting compound literal used as a truth operand and an updating pointer-offset operand. Its array designators are single indexes. `abi.py` can make unnamed bit-fields, but the count is across all generated call forms and includes no guaranteed instance of B1. `data.py` generates bytes and relocations for static objects. It cannot measure evaluation counts or volatile reads in block-scope code.

### Known-failure sample and README claims

I checked 10 entries from each list. The 30 files were retrieved individually from GCC 13.3 revision `b71f1de6e9cf7181a288c0f39f9b1ef6580cf5c8` and verified by blob hash. The comparison compilers were the installed GCC 12.2 and Clang 20.1.8. Exact file names, command lines, exit statuses and diagnostics are under `work/known-sample/`.

| List and sample | Does the recorded reason fit? |
| --- | --- |
| `compiles_known.txt`, first 10 in the nested-function group | **10/10.** GCC accepted the GNU C compile-only cases. Clang and npkcee refused the nested definitions. |
| `diagnoses_known.txt`, six strict-C11 and four strict-C90 cases | **10/10 for the strict-mode exclusion.** With the pinned tests' own options GCC and Clang refused these inputs, and npkcee accepted them. The cases concern extensions or later-language features, matching the brief's documented limits on `-pedantic-errors`. |
| `torture_known.txt`, first 10 in the nested-function group | **10/10.** GCC compiled and ran all ten successfully. Clang and npkcee refused the nested definitions. |

This grouped sample verifies three reasons. It neither validates the other groups nor recomputes the AT-23 ISO-only denominator.

**Note. README test scope.** The README describes what the `gcc.dg` tests say, but `tests/diagnoses.py` checks acceptance or refusal and, where selected, exit status. It suppresses warnings and accepts a refusal for any reason when an error is expected. The integer proof claim also needs its finite operator/type model. `tests/proofs.py` checks IR results under modeled operand domains and assumptions. It does not establish side-effect evaluation for the same operators in arbitrary expressions. The chibicc row should identify the byte-compared legs as S2, S3 and R2. The author’s `tests/bootstrap.sh` does not compare S1 object bytes against those sets.
