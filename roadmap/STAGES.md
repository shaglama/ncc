# Stages

From the [round 2 plan](../research/round2/05-MASTER-PARALLEL-EXECUTION-PLAN.md), with what's done. What was changed from the plan, and why, is in [CHANGES.md](CHANGES.md).

| Stage | What | State |
|---|---|---|
| 0 | the build, and the tables all parts share | done, but for `npkg`, which can't build npkcee ([WORKSPACE.md](../WORKSPACE.md)) |
| 1 | a whole compiler for programs of numbers, pointers and calls | done |
| 2 | structs, unions, bit-fields, initializers, the calling rules, `va_arg`, inline assembly, labels as values | done |
| 3 | conformance: c-testsuite, the torture tests, debug information, NIKOS | c-testsuite 220 of 220, torture tests 1,633 of 1,695, debug information compared with Clang's in gdb, and NIKOS's own tests on npkcee's code |
| 4 | scale: random programs, Lua, SQLite, chibicc, DOOM | Lua, SQLite, chibicc, DOOM and random programs done. 100,000 damaged programs in one go: npkcee itself failed on none |
| 5 | chibicc through npkcee rebuilds itself, the `--elide` build, and the independent audit (WP-47), which is for another model family | the first is done. `--elide` needs `npkg` |

## Next

1. Planted faults: mistakes put into npkcee on purpose, to see that the tests notice. In the second round of 111 they noticed 59 of the 107 that built. Tests for what got past them found seven mistakes of npkcee's own, all corrected: in `#embed`, the types of an enum's constants, `typeof_unqual` of arrays, the spaces that `#` shows, transparent unions, `goto` in a `({ })` with cleanups, and `__float128`. In the third round of 130, with those tests, they noticed 94 of the 123 that built (76 %), and in the fourth, other ones again, 92 of 124 (74 %). Tests for the rest that can matter are in `tests/run/small_things.c`, `tests/precedence.py`, `tests/type_texts.py`, `tests/long.py`, `tests/run/round_four.c`, `tests/run/letters.c` and `tests/command.py`.
2. Proofs with Z3: the operators, bit-fields and conversions of constants are done. Not yet: adding, multiplying and dividing constants, and the calling rules.
3. More random programs.
4. `__builtin_expect_with_probability`'s weights.

After that: a game inspired by DOOM, once in Nitpick and once in C, with the C built by npkcee and by a standard compiler, and all of them compared.

## The contracts

The plan freezes `src/contracts/` with a tag, `v0.1.0-npkcee-contracts`. They've carried a whole compiler now, but the list above can still add to them, so nothing is frozen yet. Tags can't be pushed from where npkcee is being built.
