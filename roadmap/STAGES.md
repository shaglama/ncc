# Stages

From the [round 2 plan](../research/round2/05-MASTER-PARALLEL-EXECUTION-PLAN.md), with what's done. What was changed from the plan, and why, is in [CHANGES.md](CHANGES.md).

| Stage | What | State |
|---|---|---|
| 0 | the build, and the tables all parts share | done, but for `npkg`, which can't build ncc ([WORKSPACE.md](../WORKSPACE.md)) |
| 1 | a whole compiler for programs of numbers, pointers and calls | done |
| 2 | structs, unions, bit-fields, initializers, the calling rules, `va_arg`, inline assembly, labels as values | done |
| 3 | conformance: c-testsuite, the torture tests, debug information, NIKOS | c-testsuite 220 of 220, torture tests 1,573 of 1,695. No debug information yet, and NIKOS not tried |
| 4 | scale: random programs, Lua, SQLite, chibicc, DOOM | Lua, SQLite, chibicc and random programs done. Not yet: 10,000 random programs in one go, 100,000 damaged ones, DOOM |
| 5 | chibicc through ncc rebuilds itself, the `--elide` build, and the independent audit (WP-47), which is for another model family | the first is done. `--elide` needs `npkg` |

## Next

1. Debug information, so that `gdb` can show lines and variables.
2. `-MD` and the other options that build systems use.
3. Planted faults: mistakes put into ncc on purpose, to see that the tests notice.
4. Proofs with Z3 for the parts that are arithmetic: the calling rules, layout, constants, softfloat.
5. NIKOS on ncc's output, more random programs, more damaged ones.
6. DOOM (doomgeneric), drawn into files and compared with Clang's.
7. Vectors and complex numbers.

After that: a game inspired by DOOM, once in Nitpick and once in C, with the C built by ncc and by a standard compiler, and all of them compared.

## The contracts

The plan freezes `src/contracts/` with a tag, `v0.1.0-ncc-contracts`. They've carried a whole compiler now, but debug information and vectors will still add to them, so nothing is frozen yet. Tags can't be pushed from where ncc is being built.
