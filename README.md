# ncc

A C compiler written in [Nitpick](https://github.com/alternative-intelligence-cp/nitpick). **Experimental, and not finished:** what works so far is the preprocessor. [roadmap/STAGES.md](roadmap/STAGES.md) says what's next.

The aim is C17 with the parts of C23 and GNU C that real programs use, down to building Lua, SQLite and another C compiler. ncc writes LLVM IR, and LLVM 20 makes the program from it.

```sh
scripts/build.sh src/ncc_core.npk    # makes build/ncc_core
```

That needs 64-bit x86 Linux, git and [LLVM 20](https://github.com/alternative-intelligence-cp/nitpick/blob/main/INSTALL.md). The first run fetches and builds the pinned Nitpick compiler, about a minute.

- [research/](research): the plan, by Gemini, and its second round.
- [roadmap/](roadmap): what's done, what's next, and what was changed from the plan.
- [WORKSPACE.md](WORKSPACE.md): the versions of everything.

It's written from the C standard and public documentation. No code comes from another C compiler. Clang and GCC are used to compare with.

Apache-2.0. See [LICENSE](LICENSE).
