# Stage 5 cross-family recheck

Sol (OpenAI GPT family) rechecked Claude-family work at `daef481415d9961b339adf0574b88bb9f1537c67` on x86-64 Linux, System V LP64. GCC 12.2.0 (Debian 12.2.0-14+deb12u1), Clang/opt/llc/LLD 20.1.8 (LLVM `87f0227cb60147a26a1eeb4fb06e3b505e9c7261`), Python 3.14.11, GNU binutils 2.40, glibc 2.36, Git 2.39.5, Bash 5.2.15, coreutils 9.1, Linux 6.1.0-58-amd64 and Codex CLI 0.177.4.

## AT-29 — pass

S1 used the prepared `build/npkcee` to build chibicc at `90d1f7f199cc55b13c7fdb5839d1409806633fdb`. The pinned Nitpick tree at `2165e9add77dfcb881ee70b976468a9aaa153e56` contains `nitpick.toml`, and I verified that the existing `npkc.ll` has the required SHA-256 `820ee6253cfe4bed2972d26ae8a7d919dcf63b08515a592924347f57cb56213b`. S2 used S1, S3 used S2, R1 used Clang 20, and R2 used R1. Every leg used the same source directory and `-std=c11 -g -fno-common -c`, with self-builds invoked as `./chibicc` and linking by `clang-20 -no-pie`. All nine object files matched byte for byte across S2, S3 and R2. S1 and S2 each passed 41 of 41 upstream C tests and 49 driver checks under the compile-only protocol. The supplementary driver run omitted the upstream linker-dependent checks. Scripts, checksums and logs are in the job's `work/at29/`.

AT-30 remains open and was not attempted.

## Original findings — all corrected on the eight programs

The eight sources match the first audit byte for byte. I reran its commands with the supplied source paths and the build of record. Evidence is in the job's `work/rechecked-findings/`.

| Finding | Verdict and evidence at `-O0` and `-O2` |
| --- | --- |
| B1 · unnamed bit-field caller and callee | **Corrected.** GCC/npkcee exchanges exit 0 in both directions, as do the GCC/GCC and npkcee/npkcee controls. Both Clang/npkcee exchanges exit 1, as expected under the chosen GCC ABI. |
| B2 · compound literal condition | **Corrected.** GCC and npkcee both exit 0, including the initializer's side-effect check. |
| B3 · logical pointer operand | **Corrected.** GCC and npkcee both exit 0, including the pointer offset's side-effect check. |
| B4 · load order argument | **Corrected.** GCC and npkcee both exit 0, including the order argument's side-effect check. |
| B5 · fence order argument | **Corrected.** GCC and npkcee both exit 0, including the order argument's side-effect check. |
| B6 · volatile record | **Corrected.** Both programs exit 0 at both levels. npkcee's front-end IR has `llvm.memcpy` with `i1 true`, and its `-O2` assembly reads `source`, as GCC's does. |
| B7 · GNU range initializer | **Corrected.** GCC and npkcee both exit 0 in GNU17 mode, observing one evaluation for the range. |

## New blind finding — critical

**`__builtin_assume_aligned` drops the optional offset argument's side effect.** On the audited commit, npkcee silently exits 1 at `-O0` and `-O2`. GCC and Clang both exit 0 at both levels. The front-end IR from npkcee returns the given pointer but leaves `n` at zero. The `Builtin.AssumeAligned` parse arm returns only the first operand. Clang's IR increments `n` and uses the offset in its alignment assumption. [Reproducer](findings/builtin-assume-aligned.c), [parse arm](../src/parse/builtins.npk#L969).

The GNU builtin returns its pointer and accepts a third argument giving the byte misalignment. Here `x + 1` is inside the 16-byte-aligned array and the evaluated offset is 1. No array byte is read. The initialized counter is incremented once, and the following full expression checks the counter and pointer. The argument-evaluation rule is C17 §6.5.2.2 ¶10, with the builtin's contract supplied by GNU C. GCC also exits 0 under AddressSanitizer and UndefinedBehaviorSanitizer with leak detection disabled for the sandbox. [GCC builtin documentation](https://gcc.gnu.org/onlinedocs/gcc-12.2.0/gcc/Other-Builtins.html), [WG14 N2310](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n2310.pdf).

Run from the repo root with the installed toolchain.

```sh
export PATH="$HOME/muse/tools/LLVM-20.1.8-Linux-X64/bin:$PATH"
out=$(mktemp -d)
src=audits/findings/builtin-assume-aligned.c
for opt in O0 O2; do
    for cc in ./build/npkcee gcc clang-20; do
        "$cc" -std=gnu17 "-$opt" "$src" -o "$out/repro" || exit
        status=0
        "$out/repro" || status=$?
        printf '%s %s exit %s\n' "$cc" "$opt" "$status"
    done
done
./build/npkcee -std=gnu17 -O0 -S -emit-llvm "$src" -o "$out/npkcee.ll"
clang-20 -std=gnu17 -O0 -S -emit-llvm "$src" -o "$out/clang.ll"
```

## Sibling hunt and author coverage

I saved the 14 cases and results in the job's `work/sibling-hunt/` and hashed the blind evidence at 23:27:07 UTC before opening the three author files. The author coverage below is from reading those files.

| Shape | Blind cases and results | Author coverage |
| --- | --- | --- |
| Known outcome | Pointer/null comparison, double negation of an updating pointer, and known-true `while` and `do` conditions. All four agree with GCC and Clang at both levels. | `evaluated.c` covers known-pointer comparisons, negation and offset effects, plus conditionals, short circuiting and other folds. The known-true loop conditions extend that coverage. |
| Volatile access | Discarded scalar, bit-field read, packed copy, nested array-member copy and comma-result copy. All five retain reads at both levels. | `unseen.py` covers discarded scalars and aggregate reads, packed and bit-field records, and comma-result copies at `-O2`. The blind nested-member and direct bit-field reads and front-end IR checks extend that coverage. |
| Builtin arguments | Prefetch, cache clear and overflow keep their side effects, and the object-size control stays unevaluated. Alignment offset drops its increment at both levels. | `evaluated.c` covers many atomic order arguments, other builtin operands and the unevaluated object-size case. It has no `__builtin_assume_aligned` offset, prefetch, cache-clear or overflow probe. |
| ABI | B1 replays one record with a trailing sentinel at both levels. | `unnamed.py` extends this to 1,050 generated records, checking GCC exchanges both ways for arguments and returns at `-O1`, with Clang comparisons. |

The prescribed meter helper could not start its app-server under the read-only configuration, and the escalation request failed. I checked the same 10,080-minute weekly counter from the active session log at each checkpoint and recorded the readings in the job's `work/meter.log`.
