# npkcee

A C compiler written in [Nitpick](https://github.com/alternative-intelligence-cp/nitpick). **Experimental:** it compiles real programs and passes their tests, but it's days old, and nobody else has reviewed it yet. There's [a brief for whoever does](roadmap/AUDIT.md).

It reads C17, much of C23, and the parts of GNU C that real programs use. It writes LLVM IR, and LLVM 20 makes the program from that. It's for 64-bit x86 Linux only.

It was called ncc until 25 December 2026, and `npkc` is another program: Nitpick's own compiler.

## Try it

You need git, [LLVM 20](https://github.com/alternative-intelligence-cp/nitpick/blob/main/INSTALL.md), and a C library with its headers (`libc6-dev` on Debian and Ubuntu).

```sh
scripts/build.sh src/npkcee_core.npk    # the compiler
scripts/build.sh src/npkcee.npk         # the command, which runs it, LLVM and the linker
build/npkcee -O2 hello.c -o hello
./hello
```

The first build fetches and builds the pinned Nitpick compiler, about a minute. After that both take a few seconds.

`npkcee` takes the options that `gcc` and `clang` have for the same things: `-c -S -E -o -O0 … -O3 -g -I -D -U -L -l -MMD -std= -shared -static -fPIC -pthread` and more. So `make CC=/path/to/build/npkcee` works for many programs. With `--target=x86_64-linux-musl` it uses musl's headers and library in place of glibc's.

## What it does today

| | |
|---|---|
| [c-testsuite](https://github.com/c-testsuite/c-testsuite) | 220 of 220, at `-O0` and `-O2` |
| GCC 13's torture tests (the ones that run) | 1,631 of 1,695. [The rest, with the reason for each](tests/torture_known.txt); Clang 20 refuses or fails more than half of those as well |
| The programs that GCC's tests only compile | 1,859 of 1,927 at `-O0 -g` and `-O2`. [The rest](tests/compiles_known.txt) are functions inside functions, members of variable length, and mistakes that Clang refuses too |
| GCC's tests of what a compiler takes, refuses and says (`gcc.dg`) | 5,121 of 5,869 are taken or refused as they should be, and give what they should. Most of [the others](tests/diagnoses_known.txt) want an error only for `-pedantic-errors`, or something that Clang doesn't have either |
| Lua 5.4.7, LZ4, xxHash, QOI | pass their own tests |
| SQLite 3.50.4 | gives the same answers as when Clang builds it, and passes its `fuzzcheck` |
| [chibicc](https://github.com/rui314/chibicc), another C compiler | passes its tests, and builds itself: three generations of it are the same, byte for byte, and the same as when Clang builds the first |
| zlib, zstd, Brotli, cJSON, Jansson, Expat, PCRE2, libpng, LibTomMath, QuickJS, Janet, Wren, Tcl 9.2, Redis, and TinyCC | pass [their own tests](tests/projects.sh), at `-O0` and `-O2`: all of them, or the larger part that's run here. Redis is tested by the Tcl that npkcee built. In TinyCC's `tcctest.c` there's one `asm` that LLVM's assembler refuses |
| Python 3.12, git 2.47, Mbed TLS 3.6 | pass [their own tests](tests/projects.sh) at `-O0` and `-O2`: the 29,420 of git's that run here, all 26,960 of Mbed TLS's, and 489 of Python's 490 files of tests. The last one, about sockets, fails on the machine that was used when GCC builds Python as well. At `-O0` nine of them need more than the usual stack, as they do with Clang |
| 49 of Ubuntu's packages, among them PostgreSQL, OpenSSL, PHP, Perl, Ruby, bash, coreutils, util-linux, rsync, tar and GMP | build at `-O2`, and 39 pass their own tests, but for [a few](tests/packages_known.txt) that fail with GCC on the same machine too, or for a reason that isn't the compiler. The others were only built: curl, FreeType, HAProxy, less, musl, nginx, OCaml, strace and vim, and bash, whose tests don't say what fails |
| Headers | Of the 3,070 on the machine that was used, there's none that Clang takes and npkcee doesn't |
| [DOOM](https://github.com/ozkl/doomgeneric), with [Freedoom](https://freedoom.github.io)'s data | five games of 3,000 pictures each, and [every picture](tests/doom.py) is the same as when Clang builds it |
| Structs, calls and `...` | 10,000 random functions, called between npkcee's code and Clang's in both directions: no difference |
| Complex numbers | 60,000 random sums give what Clang's do, bit for bit, infinities and minus zeros included |
| Macros | 50,000 random uses of macros and of `#if` give the tokens that Clang or GCC gives, and the same spaces where `#` shows them |
| Types | Of 80,000 pairs of random types, npkcee says which go together as Clang or GCC does |
| Long programs | with 20,000 cases, `else if`s, functions, strings or members in one go: right, and in seconds |
| Which operator goes first | 45,000 random expressions with few brackets are read as Clang reads them |
| Vectors | 40,000 random statements give what Clang's do, and vectors go in and out of 8,000 random functions as Clang's and GCC's do |
| Numbers | [every operator between every two of 23 types](tests/number_pairs.py), 116,000 uses in constants and at run time, and [84 kinds of bit-field, each used in 37 ways](tests/bitfields.py), give the types and values that Clang's do |
| The tests of other C compilers | none of LLVM's 172 larger programs gives a wrong result, and those of Clang, TinyCC, lacc, cproc, 8cc, cake and slimcc (some 10,000 files) show no wrong result any more. What's refused is under "What it doesn't do" |
| MMX, SSE to SSE4.2, AES | [each of the 536 functions](tests/sse.py) gives what Clang's gives |
| Ways out of a block | break, continue, goto and return in 1,200 random functions with cleanups and arrays of variable length do what Clang's and GCC's do, in the same order |
| Structs, unions, arrays and pointers | 700 random programs about them do what Clang's and GCC's do, at `-O0` and `-O2` |
| Values for designators | 550 random programs give the same bytes as Clang's or GCC's |
| Random programs | 10,000 of npkcee's own and 1,400 by Csmith, each run as npkcee and Clang build it. They found one mistake in npkcee, now corrected |
| What variables hold | 72,000 with random types and values: the same bytes in the object file as Clang's, after three mistakes were corrected |
| Proofs | [Z3 proves](tests/proofs.py) that every operator on every pair of C's integer types gives what the standard says, for all values, and that 6,720 writes to bit-fields and packed members leave the same memory as Clang's code. Of npkcee's own arithmetic for `float` and `double` constants, comparing and converting are proved, and adding, multiplying and dividing aren't yet |
| Debugging | gdb says the same of npkcee's programs as of Clang's, word for word, in [two long talks](tests/debug) about lines, scopes, variables and types |
| [NIKOS](https://github.com/alternative-intelligence-cp/nikos), a static analyser | reads npkcee's code. Its own 436 tests in C have the right answers, but for two where [npkcee's code says more or less than Clang's](tests/nikos.py) |
| Atomic work, and what LLVM is told about memory | [765 kinds of atomic work](tests/atomics.py) keep the order that Clang's code keeps, and [86,000 random accesses](tests/accesses.py) are as wide as Clang's and promise no more about their address. Mistakes in these are seldom seen when a program runs: one was found in each, and both are corrected |
| Assembly in C | [4,000 random `asm` statements](tests/asm_words.py) ask LLVM for the same registers, memory and constants as Clang's |
| Names in the object file | [2,592 mixes](tests/linkage.py) of `static`, `extern`, `inline` and attributes: the same names, bound in the same way, as in Clang's or GCC's file |
| Programs of one line | [556 of them](tests/lines), right ones and wrong ones: npkcee takes and refuses what Clang or GCC does, variables start with the same bytes and programs print the same, but for five that are marked with the reason |
| Broken C | 479 mistakes get the right message on the right line. Of 55,000 files damaged at random, 4 made npkcee itself fail. Both causes are corrected, and none of another 100,000 did |

Programs built by npkcee run as fast as Clang's and GCC's at `-O2` ([tests/speed.py](tests/speed.py)): the optimizer is LLVM's in both of the first two. npkcee itself turns SQLite's 263,000 lines into LLVM IR in under 2 seconds, with 131 MB.

## What it doesn't do

- AVX, functions inside functions, decimal floating point.
- Options that change what a program does, such as `-m32`, `-fshort-enums` or `-fsanitize`: they're refused, and not left out without a word. `-frounding-math` is the exception: the optimizer always counts on rounding to the nearest.
- Most of what `-pedantic-errors` asks for: extensions are taken without a word.
- `_BitInt` with more than 64 bits.
- Anything but x86-64 Linux.

It says so when a program needs one of these: it doesn't guess.

## Finding faults without running anything

```sh
scripts/nikos.sh                               # builds NIKOS, once: 20 minutes
PATH=$PWD/build/nikos/bin:$PATH build/npkcee --nikos-verify program.c
```

That compiles the program and has NIKOS look for reads past the end, null pointers, divisions by zero, overflows, memory used after it's freed and more. `--sarif FILE` writes what it finds as SARIF.

## The tests

`scripts/suites.sh` fetches the programs and test suites that aren't npkcee's own (once, about 420 MB), and `scripts/test.sh` runs everything that a commit has to pass, in two to three minutes. With `--long` it runs the rest too. Clang 20 and GCC are needed for those that compare.

## More

- [roadmap/STAGES.md](roadmap/STAGES.md): what's done and what's next. [roadmap/CHANGES.md](roadmap/CHANGES.md): what was changed from the plan, and why.
- [research/](research): the plan, by Gemini, and its second round.
- [FINDINGS.md](FINDINGS.md): what npkcee found out about Nitpick, and about LLVM.
- [WORKSPACE.md](WORKSPACE.md): the versions of everything.

It's written from the C standard, the x86-64 ABI and public documentation. No code comes from another C compiler. Clang and GCC are used to compare with.

Apache-2.0. See [LICENSE](LICENSE).
