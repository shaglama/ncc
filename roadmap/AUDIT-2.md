# The audit, second part: where npkcee's author is least sure

Read this after the blind part of [AUDIT.md](AUDIT.md) is done and written down.

## What the tests can't tell you

**The author's own eyes made them.** The random programs hold what one language model thought of, and it wrote the compiler too. On the last day four new kinds of comparison were made, for what no running program shows. Each found at least one fault within minutes, in a compiler that already passed everything else ([CHANGES.md](CHANGES.md), 38 to 42). It would be odd if those were the last four kinds.

**A quarter of planted mistakes go by.** `tests/planted.py` changes one small thing in `src/` and runs the tests. In three rounds, 371 were planted. Of those that still built, the tests noticed 55 %, 76 % and 74 %. New tests were written after each round for what could matter. That's a sample of some 15,000 places, and it tries small slips, not a wrong idea of the standard. What got by was mostly in:

- `parse/builtins.npk` and `lower/built_in.npk`: builtins that few programs use, their argument counts, and what they give at the edges;
- `pp/`: `#if` with rare words, trigraphs, prefixes such as `%:`, characters outside of ASCII;
- `parse/attributes.npk`: attributes merged from more than one declaration;
- `npkcee_core.npk` and `source/`: options that come in an unusual form, and where messages point;
- `lower/verify.npk`: npkcee's own check of its steps. Nothing tests that it would speak up.

**Clang is the only witness for much of it.** GCC is asked as well for: 1,000 of the 11,000 exchanged functions, the random and Csmith programs, macros, ways out of a block, one-line programs, names in the object file, and GCC's own suites. **Clang alone** is asked for: atomic orders, alignments, accesses to memory, `asm`, debug information, vectors' values, SSE, complex sums, variables' first bytes, floating constants, precedence, headers. Where Clang is wrong, or only does one of several right things, npkcee was made to follow it.

**LLVM is in both.** npkcee's programs and Clang's go through the same optimizer and code generator, so a fault there looks like agreement. Three are known ([FINDINGS.md](../FINDINGS.md), and 28 in [CHANGES.md](CHANGES.md)), and Clang has them too. They came up by luck.

**The proofs are narrow.** Z3 shows that npkcee's IR for an operator does what `tests/proofs.py` says C asks for. That page of rules was written by the same author, so hold it against C17 6.3.1 and 6.5 yourself. For bit-fields the rule is Clang's code. Adding, multiplying and dividing constants aren't proved, and the calling rules aren't either.

**The lists of known failures rest on trust.** For each test in `tests/*_known.txt` the author gave a reason, and for some groups by comparing with Clang and not by reading each test. Also:

- `tests/diagnoses.py` counts a refusal as right **wherever and for whatever reason** it comes, and never looks at warnings. Options that npkcee doesn't know are left out of a test. So 5,121 of 5,869 is a loose number.
- GCC's torture tests: 1,631 of 1,695 is 96.2 %. The plan's AT-23 asks for 98 % of the ISO ones. The author holds that the 64 aren't ISO C, or fail with Clang too, and hasn't counted that anew by the plan's words.
- Two dozen tests hold mistakes that GCC and Clang both see and npkcee doesn't. They're at the top of `tests/diagnoses_known.txt`.

**One machine.** Everything ran on Ubuntu 24.04 with glibc 2.39, a little with musl, and one kind of processor.

## Parts with the thinnest evidence

- **C23**: GCC 13 has little of it, so mostly Clang 20 and the author's reading.
- **Where GCC and Clang differ**, npkcee often takes what either does. There's no list of which it follows where. One place that's known: bit-fields without a name in calls, where it's GCC ([B1](AUDIT-ANSWERS.md#b1-a-choice)).
- **Calling rules for vectors, `_Complex` and `_BitInt`**: far fewer mixes than for plain structs.
- **`long double` constants**, and rounding twice.
- **What's known early** (`sema/settled.npk`: `const` variables, addresses, `__builtin_constant_p`): it follows compilers' habits more than the standard.
- **Warnings**: npkcee has few, so wrong C that only gets a warning elsewhere passes in silence.
- **Threads, signals, `setjmp`**: only through real programs.

## The plan's gates that weren't met as written

| Gate | What's so |
|---|---|
| AT-25: 10,000 Csmith and YARPGen programs | 1,400 of Csmith's, none of YARPGen's, and 10,000 of npkcee's own |
| AT-22: the Juliet cases | not run |
| AT-29: also with the `--elide` build | done with the plain build only |
| AT-30: `--elide` | not possible yet |
| 320 small tests | 60 larger ones in `tests/run`, 479 mistakes, 556 one-liners |
| contracts frozen by a tag | not frozen |

## Run the author's tests

More packages: `gcc-12 gdb musl-tools`, and for the long round `csmith libcsmith-dev cmake ninja-build autoconf automake libtool bison pkg-config`. The proofs need `python3 -m pip install z3-solver==4.16.0.0`; without it they're left out, and that's said. All of it is free and needs no account. Times are for 4 cores.

```sh
scripts/suites.sh              # fetches C tests and programs of others, 420 MB: about a minute
scripts/test.sh                # what every commit passes: 2 to 3 minutes
scripts/test.sh --long         # more of each, and the real programs: 20 to 30 minutes
scripts/suites.sh --more       # 18 larger programs, 900 MB more
tests/projects.sh more         # 15 of them, with their own tests: about 20 minutes
tests/projects.sh large        # Mbed TLS, Python, git: an hour
tests/planted.py 130 7         # 130 new planted mistakes, seed 7: over an hour
```

Every `tests/*.py` says at its top what it does and what it takes (don't try `-h`: some don't know it). The random ones take a count and a first seed, so other seeds than the author's are one word away. `scripts/nikos.sh` builds the static analyser that `tests/nikos.py` needs (20 minutes). It can be left out.

## Questions to put to the tests

1. For each finding of your blind part: would they have seen it? If not, what kind of test would?
2. Which rules of C17 6.5 to 6.10 does no test ask about? Take the clauses, and look for them in `tests/`.
3. Which generators can't make a certain thing at all? `tests/random_c.py`, `tests/abi.py` and `tests/data.py` matter most.
4. Do ten entries of your choice from each `*_known.txt` deserve their reason?
5. Does a claim in the README say more than its test shows?
