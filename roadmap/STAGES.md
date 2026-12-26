# Stages

From the [round 2 plan](../research/round2/05-MASTER-PARALLEL-EXECUTION-PLAN.md), with what's done. What was changed from the plan, and why, is in [CHANGES.md](CHANGES.md).

| Stage | What | State |
|---|---|---|
| 0 | the build, and the tables all parts share | done, but for `npkg`, which can't build npkcee ([WORKSPACE.md](../WORKSPACE.md)) |
| 1 | a whole compiler for programs of numbers, pointers and calls | done |
| 2 | structs, unions, bit-fields, initializers, the calling rules, `va_arg`, inline assembly, labels as values | done |
| 3 | conformance: c-testsuite, the torture tests, debug information, NIKOS | c-testsuite 220 of 220, torture tests 1,631 of 1,695, debug information compared with Clang's in gdb, and NIKOS's own tests on npkcee's code |
| 4 | scale: random programs, Lua, SQLite, chibicc, DOOM | Lua, SQLite, chibicc, DOOM and random programs done. 100,000 damaged programs in one go: npkcee itself failed on none |
| 5 | chibicc through npkcee rebuilds itself, the `--elide` build, and the independent audit (WP-47), which is for another model family | the first is done, and the audit has been, on 26 December ([answers](AUDIT-ANSWERS.md)). `--elide` needs `npkg` |

## Next

1. Planted faults: mistakes put into npkcee on purpose, to see that the tests notice. In the second round of 111 they noticed 59 of the 107 that built. Tests for what got past them found seven mistakes of npkcee's own, all corrected: in `#embed`, the types of an enum's constants, `typeof_unqual` of arrays, the spaces that `#` shows, transparent unions, `goto` in a `({ })` with cleanups, and `__float128`. In the third round of 130, with those tests, they noticed 94 of the 123 that built (76 %), and in the fourth, other ones again, 92 of 124 (74 %). Tests for the rest that can matter are in `tests/run/small_things.c`, `tests/precedence.py`, `tests/type_texts.py`, `tests/long.py`, `tests/run/round_four.c`, `tests/run/letters.c` and `tests/command.py`.
2. Proofs with Z3: the operators, bit-fields and conversions of constants are done. Not yet: adding, multiplying and dividing constants, and the calling rules.
3. More random programs: 10,000 of npkcee's own have been compared, and 1,400 of Csmith's.

## Open

What's known to be missing, on 26 December 2026. npkcee gives an error for what it doesn't have, but for the ones marked *quiet*.

| What | State |
|---|---|
| Adding, multiplying, dividing and rounding constants | tested with 1.2 million numbers and by `tests/softfloat.py`, and not proved: Z3 doesn't come to an end |
| The independent audit (WP-47) | done on 26 December for commit `269c5d5`, with [this brief](AUDIT.md). It found seven things, six of them *quiet* wrong results, which are corrected: [the answers](AUDIT-ANSWERS.md). The rebuild has yet to be done again by the auditor |
| A struct that's given by value, with a bit-field that has no name in a half of its own | *quiet*: as Clang does, and GCC does it another way. [A choice](AUDIT-ANSWERS.md#b1-a-choice) |
| `--elide` | needs `npkg`, which can't build npkcee ([WORKSPACE.md](../WORKSPACE.md)) |
| Changing an `_Atomic` complex number with `+=` and the like, and `_Atomic` vectors | not begun. The other complex numbers and structs of any size work, with `-latomic` |
| `_BitInt` above 64 bits, decimal floating point, `__float128` and the `_FloatN` types | not begun |
| Functions inside functions, members with a variable length, declarations of parameters ahead of the list | GNU's, and not begun |
| `R"(…)"`, a string as it stands, which GNU has from C99 on, and C2y's additions but for the few that are there | not begun |
| Variables of the whole program that are a register: `register long sp asm("rsp");` | not begun |
| AVX and later | not begun. MMX, SSE to SSE4.2, AES, BMI are there |
| `-pedantic-errors` | *quiet*: most extensions are taken without a word |
| Warnings | few of them, and `-Wall` and the like change nothing (*quiet*). Neither does `__attribute__((unavailable))` on a type or a member: with functions and variables it's an error to use them |
| `-finstrument-functions`, `-ftrapv`, `scalar_storage_order` and `ms_struct`, `__builtin_clear_padding`, `__builtin_va_arg_pack`, and small ones that few programs use: `__builtin_addc`, `clzg`, `ctzg`, `stdc_rotate_left`, `iseqsig`, `remquo` | not there |
| The tests in `tests/*_known.txt` | each has its reason beside it |

After that: a game inspired by DOOM, once in Nitpick and once in C, with the C built by npkcee and by a standard compiler, and all of them compared.

## The contracts

The plan freezes `src/contracts/` with a tag, `v0.1.0-npkcee-contracts`. They've carried a whole compiler now, but the list above can still add to them, so nothing is frozen yet. Tags can't be pushed from where npkcee is being built.
