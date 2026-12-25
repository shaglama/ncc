# Stages

From the [round 2 plan](../research/round2/05-MASTER-PARALLEL-EXECUTION-PLAN.md), with what's done. What was changed from the plan, and why, is in [CHANGES.md](CHANGES.md).

| Stage | What | State |
|---|---|---|
| 0 | the build, and the tables all parts share | under way |
| 1 | a whole compiler for programs of numbers, pointers and calls | under way: the preprocessor works |
| 2 | structs, unions, bit-fields, initializers, the calling rules, `va_arg`, inline assembly, labels as values | |
| 3 | conformance: c-testsuite, the torture tests, debug information, NIKOS | |
| 4 | scale: random programs, Lua, SQLite, chibicc, DOOM | |
| 5 | chibicc through ncc rebuilds itself, the `--elide` build, and the independent audit (WP-47), which is for another model family | |

After that: a game inspired by DOOM, once in Nitpick and once in C, with the C built by ncc and by a standard compiler, and all of them compared.
