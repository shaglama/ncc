# Answers to the audit of 26 December 2026

The report is on the branch `audit/stage5-cross-family`, as `audits/STAGE5-CROSS-FAMILY-AUDIT.md`. It's about commit `269c5d5`, of 25 December. This page is by npkcee's author. The report stays as the auditor left it.

| Finding | Is it so? | State on 26 December |
|---|---|---|
| B1. After a bit-field without a name, the rest of a struct goes in other registers than GCC's | yes. npkcee did as Clang does, and Clang and GCC differ | the owner chose GCC's way on 26 December, below. Corrected ([CHANGES.md](CHANGES.md), 85) |
| B2. A condition drops what starts a compound literal | yes | corrected in `b2c72f0` |
| B3. `&&` drops what's added to a pointer | yes | corrected in `b2c72f0` |
| B4. An atomic load doesn't work out its order | yes, and no other atomic work did either | corrected in `b2c72f0` |
| B5. Nor does an atomic fence | yes | corrected in `b2c72f0` |
| B6. A volatile struct isn't read | yes | corrected in `b2c72f0` |
| B7. The value of a range is worked out for each element | yes | corrected in `fad0add`, before the report came |
| AT-29. The Nitpick compiler had another checksum, so this wasn't decided | the pin is right | **the cause is known**, below. The auditor has yet to run it again |
| AT-30. `--elide` | not possible yet ([WORKSPACE.md](../WORKSPACE.md)) | open |
| The tests wouldn't have seen any of the seven | yes | `tests/run/evaluated.c` (B2 to B5), `tests/unseen.py` (B6), `tests/run/ranges.c` (B7), `tests/unnamed.py` (B1) |

What each correction is, and what else had the same fault, is in [CHANGES.md](CHANGES.md), 77 and 83.

The author's long round (`scripts/test.sh --long`) ran on `7376ec7`, with all of these corrections in it, and nothing gave a wrong result. For a second look, take the newest commit of `main`.

## The checksum: a file was missing

The auditor's IR of the Nitpick compiler had the SHA-256 `45f1bab9…`, and `scripts/common.sh` has `820ee625…`. The auditor had no network, and put Nitpick's sources together file by file. **`nitpick.toml` wasn't among them.** With every other file of the pinned commit and without that one, the result is `45f1bab958b98e0e1a9a7d8f0cf0393fc228b4e525fda3d0a8cc9468b66f6e54`, the auditor's to the last digit.

`npkc` writes the name of each source file into its IR, from the folder that `nitpick.toml` is in. When there's none it writes the bare name: `npkc.npk` for `src/npkc.npk`. In the 42 MB, 5,836 of those names are all that differs, and no instruction does. So the auditor's compiler did the same work as the pinned one, and what it showed about npkcee holds.

Neither the folder, nor how the file is named on the command line, nor git makes a difference. A new clone of npkcee from GitHub, built by its own scripts, passes the check, and its `npkcee_core.ll` is the author's byte for byte (at `b2c72f0`: `0e428176…`). The pin and the check stay as they were. The script's message now says to look for that file.

## B1: a choice

```c
struct S { long : 64; long x; };      /* x is in rsi for GCC, and in rdi for Clang */
```

It matters when a struct of 16 bytes or fewer is given or returned by value, *and* one of its two halves has bits without a name beside nothing else, or beside `float` and `double` only. With a whole number that has a name in the same half, all agree. A width of 0 is no matter: since GCC 12 all agree there.

- **What the ABI says.** Section 3.2.3 of the System V psABI sorts each half by its *fields*, and has NO_CLASS for padding. It doesn't say which of the two this is. In 2022 it was settled that a width of 0 is NO_CLASS. C says that a bit-field without a name isn't a member (C17 6.7.2.1 and 6.7.9), which is for Clang's reading.
- **What compilers do.** GCC 12 and 13, in C and in C++, say it's a number. Clang 18 and 20, in both, say it's padding. `tests/unnamed.py` makes 1,050 such structs, and GCC and Clang differ on 368.
- **Who's affected.** On Linux, libraries are nearly always GCC's. None of the headers in `/usr/include` on the author's machine is known to have such a struct in a call: those with bits without a name (`timex`, `bpf`) are large, or go by address. None of the programs that were built shows a difference.

| | For | Against |
|---|---|---|
| **as GCC** (now) | the libraries npkcee's programs are linked with are GCC's, and the brief asks for GCC | no longer as Clang, which is what the rest of the tests compare with |
| **as Clang** (before) | C's own words are for it | a wrong result without a word, in a rare struct, with a library that GCC built |

**The choice: as GCC does.** npkcee is for Linux, and has to get along with what's there. It's one line in `src/abi/sysv.npk`. All 1,050 are as GCC gives and returns them, both ways, and `tests/unnamed.py` holds npkcee to it. The tests of calls against Clang leave such structs out.

## To pick up next

In this order:

1. The audit's AT-29 with a whole Nitpick checkout: `git clone` it, or set `NITPICK` to one that's built. The auditor's other results don't need to be done again for it.
2. A second look by the auditor at the corrections, on the newest commit.
3. What the auditor says wasn't looked at, and that npkcee's tests see little of: atomic vectors, inline assembly with rare constraints, and `no-trapping-math` where a program asks which errors happened (partly done since: CHANGES 82). Looked at since: `restrict` promises LLVM nothing in npkcee, an order that's only known at run time is always the strictest, and `_Atomic` members of packed structs were *quiet* in a rare case (CHANGES 84).
4. The rest under "Open" in [STAGES.md](STAGES.md).
