# The audit of npkcee (WP-47)

A brief for a reviewer who hasn't seen this work and can't ask about it. Nothing here needs another document but the ones it names.

npkcee is a C compiler written in Nitpick, 18,700 lines, made in three days by one language model, which also wrote its tests. So the same misreading of the standard can be in both, and no outsider has looked yet. That's what the audit is for.

**What the plan asks** ([WP-47, AT-29 and AT-30](../research/round2/05-MASTER-PARALLEL-EXECUTION-PLAN.md)): a blind review by another model family of three things: soundness (does a program do what C says it does?), the System V calling rules, and a compiler that rebuilds itself, "0 defects". The plan had one of the author's own family as the auditor. As that family wrote npkcee, the auditor has to be of another one. AT-30 also wants an `--elide` build, which can't be made yet ([WORKSPACE.md](../WORKSPACE.md)): report it as not done, not as passed.

**Read-only.** Change nothing in `src/`, `include/`, `scripts/` or `tests/`. Correctness as a compiler is the subject. Broken C only matters where npkcee fails on it instead of giving an error. Please don't write anything that attacks a program or a machine.

## Two parts, in this order

1. **Blind.** Until its results are written down, don't open `tests/`, [FINDINGS.md](../FINDINGS.md), [CHANGES.md](CHANGES.md), [AUDIT-2.md](AUDIT-2.md), or the table of results in the README. They say what the author thought of, and the audit is after the rest.
2. **With the author's tests.** Then open [AUDIT-2.md](AUDIT-2.md): where the author is least sure, what the tests are known to miss, and how to run them.

## Build it

Tried on Ubuntu 24.04, x86-64, 4 cores and 15 GB. Other versions of LLVM than 20.1.8 aren't supported.

- Packages: `git python3 libc6-dev gcc binutils`, and `clang-20 llvm-20 lld-20` at 20.1.8 from apt.llvm.org's package source for your system. `gcc` was 13.3. `clang` without a number may be another version: say `clang-20`.
- Then, from an empty folder:

```sh
git clone https://github.com/shaglama/npkcee && cd npkcee
scripts/build.sh src/npkcee_core.npk     # the compiler. The first time, this also fetches and builds Nitpick's: 1 to 2 minutes
scripts/build.sh src/npkcee.npk          # the command: seconds
build/npkcee -O2 hello.c -o hello        # a C file of yours
build/npkcee -S -emit-llvm hello.c -o -  # what npkcee writes itself, before LLVM changes it (leave out -O2)
build/npkcee --help
```

Write down `git rev-parse HEAD`. All of the audit is about that commit.

## How it's made

`npkcee` (the command) runs `npkcee_core`, then LLVM's `opt` and `llc`, then `ld.lld`. `npkcee_core` reads one C file and writes LLVM IR. All that's npkcee's own ends at that IR: what comes after is LLVM's, and the same for Clang.

| In `src/` | What it does |
|---|---|
| `contracts/` | the types that the parts share, one table of builtins, the limits |
| `source/`, `pp/`, `lex/` | files and names; macros, directives, `#if`, `#embed`; numbers and texts |
| `parse/` | the grammar. It builds the typed tree as it reads: there's no second pass |
| `sema/` | types, layout, conversions, operators, constants, and floating point done in whole numbers (`softfloat.npk`) |
| `abi/sysv.npk` | how arguments and results travel |
| `lower/` | from the tree to CIR, npkcee's own steps, which work on bytes and addresses. `verify.npk` checks them |
| `emit/` | from CIR to LLVM's text, with variables' bytes and debug information |
| `npkcee.npk`, `driver/` | the command, its options, predefined macros |

## Where a fault would hurt most

In this order, since nobody notices the first ones until much later:

1. **A wrong program, without a word.** Conversions and operators (`sema/convert.npk`, `sema/operators.npk`, `lower/values.npk`), order and number of evaluations, bit-fields, layout (`sema/layout.npk`), what variables start with (`sema/static_data.npk`, `parse/initializer.npk`, `emit/data_text.npk`), and `softfloat.npk`.
2. **Calls to code from another compiler** (`abi/sysv.npk`, `lower/calls.npk`): structs in registers, `...`, `va_arg`, `long double`, `__int128`, `_Complex`, vectors.
3. **A promise to LLVM that isn't true** (`emit/function_text.npk`): `nsw`, alignments, orders of atomic work, `noreturn`, `signext`, `asm` constraints. The program may work today and not at another level or version.
4. **The preprocessor** (`pp/`): a wrong `#if` compiles the wrong program.
5. **Right C that's refused**, and an option that's ignored though it matters.
6. **Wrong C that's taken**, where the standard asks for a message (a "constraint").

## The blind part

Work from the C17 text (the free draft N2310 is close to it), the System V x86-64 ABI, and LLVM 20's Language Reference. Choose your own cases, and at least these:

1. **Calling rules.** From the ABI's text alone, write down how a set of functions passes and returns its values, structs and `...` included. Then see whether npkcee's IR does that, and exchange calls with GCC's code in both directions.
2. **Promises.** List every flag, attribute and alignment that npkcee can write in its IR, and say for each why it always holds.
3. **Reading.** Take the files above in the order given, and hold each rule in them against the clause it stands for. Read `sema/convert.npk`, `sema/layout.npk`, `abi/sysv.npk` and `parse/initializer.npk` whole.
4. **Programs of your own**, by a way of making them that you choose, with GCC to compare with. Compare with GCC and not only with Clang: Clang shares LLVM with npkcee, so a fault of LLVM's looks right there.
5. **A real program or two** that the README doesn't name, with their own tests.
6. **The rebuild (AT-29).** npkcee builds [chibicc](https://github.com/rui314/chibicc) at commit `90d1f7f199cc55b13c7fdb5839d1409806633fdb` (S1). S1 builds it again (S2), and S2 once more (S3). Clang 20 builds it too (R1), and R1 builds R2. All object files of S2, S3 and R2 must be the same, byte for byte, and chibicc's tests pass with S1 and S2. Use the same folder names and flags throughout. Let chibicc compile only (`-c`, in its own folder, where it finds its headers) and link with `clang-20`.

What npkcee doesn't do on purpose is under "Open" in [STAGES.md](STAGES.md). An error for one of those is no finding. Silence is, unless it's marked *quiet* there.

## A finding

It has to stand by itself:

- a C program, as small as you can make it, that compiles alone (or two files, for calls), without undefined behaviour. Say why it has none: `gcc -fsanitize=undefined,address` is a help, and not a proof;
- the exact command, what came out, and what should have;
- why: the clause of C17 (or C23), the ABI or LLVM's reference. "GCC does otherwise" isn't enough, though it's worth saying;
- the commit, and whether it's at `-O0`, `-O2` or both. If npkcee's IR is right and the program isn't, it's LLVM's fault: see whether Clang has it, and report it apart.

Rank it:

| | |
|---|---|
| **Critical** | right C gives a wrong or crashing program, without a word, or calls between compilers go wrong |
| **Major** | right C that ordinary programs use is refused, npkcee itself fails, or an untrue promise to LLVM that you can't show going wrong yet |
| **Minor** | wrong C is taken, rare C is refused, a wrong or misplaced message, wrong debug information |
| **Note** | documentation, a test that doesn't test what it says, a claim that's larger than its evidence |

## The report

`audits/STAGE5-CROSS-FAMILY-AUDIT.md`, as the plan has it, with each program in `audits/findings/`. Add those files and touch no others. If you can't push, hand them to the repository's owner. It says:

1. who audited (model family), the commit, the versions of the tools;
2. the verdict on each of the three things: soundness, calling rules, rebuild. Pass, fail, or not decided;
3. the findings, most serious first, with those of the blind part marked;
4. **what was looked at and found right, and what wasn't looked at.** "No defects" only means something beside that list;
5. for each finding of the blind part, whether the author's tests would have seen it. That says more about the tests than any number in the README.
