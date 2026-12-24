# How round 2 was made

Round 1 of the ncc research (the folder above this one) was written by Gemini 4 Carbon. Round 2, in this folder, is that plan corrected after independent reviews. Every round-2 document keeps round 1's text wherever no finding applied. Each one ends with a revision log of what changed and why, and with its open questions.

- `REVIEW-N-nitpick-fit.md`: an independent review of the plan's fit to Nitpick, against Nitpick's specification at its main commit `2165e9ad` (Claude Opus 5.6).
- `REVIEW-C-c-engineering.md`: an independent review of the C-compiler engineering, against the C standard, the System V x86-64 psABI, LLVM 20 and prior art (Claude Opus 5.6).
- `RULINGS.md`: how the two reviews were combined where they overlap or differ (Claude Opus 5.5).
- `CONSISTENCY-READ.md`: an independent read of the seven revised documents together, after they were revised one by one. Its fixes are applied, and so is one further ruling, on where the host-header check belongs (`05`'s revision log, last row).
- `SEED_RESULTS.md`: the phase-0 seed, built and run with Nitpick's compiler at `2165e9ad`. It passed, but NIKOS and a verified build were not run.

The plan checker, `check_ncc_plan.py`, was extended for round 2. It now checks that no work package consumes a port, or depends on a package, from a later stage, and it passes on this folder. Two planted ordering faults were each caught. The Nitpick code in the fixes has not been compiled yet. Each such block says so, and `05` §4.1 lists the seed corrections that come before the contract freeze.
