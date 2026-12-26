# What npkcee found out

## About Nitpick

npkcee is a test of the language it's written in: 14,000 lines, 51 files, and programs of a quarter of a million lines to read. The compiler is the pinned one in [WORKSPACE.md](WORKSPACE.md).

**No wrong code has turned up.** Every wrong answer so far was npkcee's own mistake. When npkcee did go wrong inside, Nitpick's checks stopped it: 55,000 damaged C files ended in a message or a program, except for four, where the stack or the memory ran out, and there Nitpick's `failsafe` gave the exit code that says so.

1. **`npkg` can't build a project outside Nitpick's own tree.** The details are in [WORKSPACE.md](WORKSPACE.md). Without it there's no `npkg verify --record`, and so no way to an `--elide` build.
2. **A template takes `\n` as it stands.** In `` `…\n` `` the backslash and the n are two characters, and in `"…\n"` they're one. Nothing is said about it. npkcee writes `` `…` + "\n" ``. Every new writer of Nitpick is likely to meet this once, so a note from the compiler would save them the search.
3. **`is (c) : a : b` can't stand after an operator, or in a `for`'s range, without brackets.** nitsm83 found the same (its finding 2).
4. **A bare `break` in a `pick` arm is refused**, and the message says to name the loop. That's the opposite of C, where it would leave the switch without a word. It cost nothing, and saved at least one mistake.
5. **`raw f()` for functions that never fail.** Nearly all of npkcee's are `never fails`, so nearly every call has a `raw`, a `drop` or a `discard` in front: about 5,400 of them. It's clear and it's checked, but it's the largest part of the noise in the code.

What fitted well: `pick` over an enum that has to name every case, when a new kind of expression meant going through a list of errors rather than looking for the places; numbers that trap when they overflow, in a program that works out other programs' numbers; and the borrow checker, in code that grows lists while it reads them.

## About LLVM

**`va_copy` just before `va_end` loses the arguments.** [findings/va_copy.c](findings/va_copy.c). In LLVM 20.1.8, when a function copies its `va_list` and ends the first one with nothing between, the optimizer removes the `va_start` along with the `va_end`, and the copy is of nothing. The program is correct C: Clang 20 at `-O0` and GCC print 42, and Clang 20 at `-O1` and `-O2` prints whatever was in memory. npkcee isn't affected, since it copies a `va_list` as the 24 bytes it is. It isn't known here whether a later LLVM has it corrected, and it hasn't been reported from here.

**A product with zero that isn't zero.** [findings/times_nothing.c](findings/times_nothing.c). With vectors of two `int`s, one of them multiplied by a constant 0, LLVM 20.1.8's code generator can leave the other factor where the 0 should be. The optimizer's LLVM IR is still right, and `llc -O0` makes a right program of it; `llc -O2` doesn't. Clang 20 at `-O2` prints 2147483648 for 0, and so does npkcee. It turned up once in 40,000 random statements (`tests/vectors.py`), and npkcee does nothing about it. It isn't known here whether a later LLVM has it.

**`x - x` where numbers are rounded down.** [findings/minus_itself.c](findings/minus_itself.c). With `FENV_ACCESS` on and `FE_DOWNWARD` set, `3.0 - 3.0` is `-0.0`. LLVM 20.1.8's optimizer works it out early as `0.0`, since nothing had to be rounded, and it doesn't look at the sign. So Clang and npkcee print `0x0p+0` at `-O2`, and `-0x0p+0` at `-O0`. GCC 13 does the same at `-O2`.
