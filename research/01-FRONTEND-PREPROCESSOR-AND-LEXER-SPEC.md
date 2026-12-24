Author: Gemini 4 Carbon
Date: 2026-12-24
Project: `ncc` — Clean-Room ISO C17/C23 Compiler Written in Nitpick
Target Path: `gemini-workspace/gemini-build/ncc/01-FRONTEND-PREPROCESSOR-AND-LEXER-SPEC.md`

# 01 — ISO C17/C23 Translation Phases 1–6: Unified 64-Bit SourceMap, Logical Splicing Cursor & Blue-Paint Preprocessor

This specification governs **Track A (`src/source/` + `src/pp/`, `PORT-04` & `PORT-05`)** and **Track B's Phase 5–6 Lexer (`src/lex/`, `PORT-06`)**. Every rule below maps directly to ISO/IEC 9899:2018 (C17) and ISO/IEC 9899:2024 (C23 N3220) without relying on mutable cyclic pointers.

## 1. Unified 64-Bit `SourceMap` & Macro-Aware Span Chains (`src/source/`, `PORT-04`)

### 1.1 Why 64-Bit Direct-Split `SourceLoc` Beats 32-Bit Linear `SLocEntry`
Clang's classic 32-bit `SourceLocation` packs 1 macro bit + 31 offset bits (`2 GiB` combined physical + virtual macro expansion space) and requires binary searching a global `SLocEntry` table to recover `FileId`. On large single-TU builds (`sqlite3.c` or macro-heavy amalgamation headers), 31 bits can saturate, and binary searches add hot-loop overhead.

In `src/contracts/c_tokens.npk` (`PORT-02`), `SourceLoc` wraps a single `int64:raw_bits` with $O(1)$ arithmetic decoding:
- **Physical File Location (`raw_bits >= 0i64`)**:
  - `FileId.index = (raw_bits / 4294967296i64) =>! int32` (`1 .. 2^31 - 1`; `0` = `file_none()`)
  - `byte_offset  = (raw_bits % 4294967296i64) =>! int32` (`0 .. 2 GiB - 1` per single file)
- **Virtual Macro-Expansion / Token-Paste Location (`raw_bits < 0i64`)**:
  - Let `packed = (0i64 - 1i64) - raw_bits` (`>= 0i64`):
  - `ExpId.index = (packed / 4294967296i64) =>! int32` (`1 .. 2^31 - 1` into `List<ExpansionInfo>`)
  - `tok_offset  = (packed % 4294967296i64) =>! int32` (token/byte offset inside expansion or `paste_buf`)

### 1.2 Arena Tables Inside `SourceMap` (`WP-06`, `WP-07`)
1. `files: List<FileEntry>` (slot `0` reserved dummy):
   - `path_sym: SymId` (canonicalized display path)
   - `dir_sym: SymId` (parent directory for relative `"..."` `#include`)
   - `search_chain_idx: int32` (which `-I`/`-isystem` root matched this file; required by `#include_next`!)
   - `raw_text: string` (UTF-8 normalized buffer with `\r\n` and lone `\r` normalized to `\n` on load)
   - `line_starts: List<int32>` (sorted physical byte offsets of line beginnings for $O(\log L)$ column/line lookup)
   - `line_notes: List<LineNote>` (`#line N "file"` overrides: `{ phys_offset: int32, presumed_line: int32, presumed_file: SymId }`)
   - `dev_id: uint64`, `inode_id: uint64`, `sha256_hex: string` (via `lib/nhash.npk` `sha256_hex`), `controlling_macro: SymId` (for classic `#ifndef FOO_H` `#define FOO_H` `#endif` fast-skip without re-opening the file!).
2. `expansions: List<ExpansionInfo>` (slot `0` reserved):
   - `ExpansionKind`: `ObjectMacro`, `FuncMacroBody`, `MacroArg`, `TokenPaste`.
   -Iterative chain resolvers (guaranteed terminating via `while (...) decreases (max_depth - steps)`):
     - `resolve_call_site(loc)`: walks `expansions[eid].call_site_start` until `raw_bits >= 0i64` (used for diagnostic caret location & `__LINE__` / `__FILE__`).
     - `resolve_spelling_site(loc)`: walks `expansions[eid].spelling_loc` until `raw_bits >= 0i64` (used to extract raw lexeme characters).
3. `paste_buf: List<uint8>`:
   - Append-only synthetic byte buffer holding newly minted tokens formed by `lhs ## rhs` token pasting (`FileId = 1` reserved virtual `<scratch-paste>` file!). Every pasted token's `spelling_loc` points into `<scratch-paste>` so Phase-7 numeric/identifier lexing reads contiguous bytes identically to physical files.

## 2. Translation Phases 1–3: Logical Splicing Cursor & PP-Tokenizer (`WP-07`, `WP-08`)

### 2.1 Phase 1 & Phase 2 Single-Pass Logical Cursor
Rewriting a 9 MiB source buffer solely to strip `\` + `\n` destroys physical byte offsets for diagnostics and IDE/DWARF spans. Instead, implement a two-function lookahead cursor over `FileEntry.raw_text`:

1. **`peek_logical_byte(buf, pos) -> (uint8, next_pos)`**:
   - Loop `while` `pos + 1 < buf.len && buf[pos] == '\\'`:
     - **Strict ISO splice**: If `buf[pos + 1] == '\n'`, advance `pos += 2` and continue looping (handles consecutive `\\\n\\\n` splices!).
     - **Trailing horizontal whitespace before `\n` (GNU/Clang compatibility)**: Scan `k = pos + 1` past `' '` and `'\t'`; if `buf[k] == '\n'`, emit `-Wbackslash-newline-escape` (`NCC-LEX-004`), set `pos = k + 1`, and continue looping.
     - Otherwise break and return `('\\', pos + 1)`.
   - **Double-backslash trap (`\\\n\n`)**: On `\` `\` `\n` `\n`, the first `\` is **not** followed by `\n` (it is followed by `\`), so `peek_logical_byte` returns the first `\`! When the caller advances past that `\` and peeks again, the second `\` + first `\n` is spliced, exposing the second `\n`. Because Phase 2 is single-pass, the already-consumed first `\` **never** re-splices with the second `\n`.
   - **Missing trailing newline at EOF**: If `buf.len > 0` and the final physical byte is not `\n` (or ends in `\\\n`), emit pedantic warning `NCC-LEX-005` and yield one virtual `\n` before `EOF`.
   - **Trigraphs (`??=`, `??/`, etc.)**: Removed in C23 (`ISO/IEC 9899:2024`); disabled by default in `ncc` and enabled only when `-std=c17 -trigraphs` is explicitly passed.

### 2.2 Phase 3 PP-Tokenization Edge Cases (`C17/C23 §5.1.1.2p1(3)`, `§6.4`)
- **Comments replace with ONE logical space**:
  - `/* ... */` and `// ...` (where `// foo \\\n bar` consumes `bar` because Phase-2 splicing runs inside `peek_logical_byte`!) **must** set `PP_FLAG_LEADING_WS` on the following token (`a/**/b` lexes as two tokens `a` and `b`, never `ab`).
- **Spliced identifiers, keywords, and directives**:
  - `in\\\nt` -> lexeme `"int"` (assembled into a stack scratch buffer only when a splice occurred mid-token; fast-path slice when no `\` appeared inside `[tok_start .. tok_end)`!).
  - `#\\\ninclude` -> valid `#` at `AT_BOL` followed by `include`.
- **Context-sensitive `header-name` lexing (`<...>` and `"..."`)**:
  - Enabled **only** immediately after `#include`, `#include_next`, `#embed`, `__has_include(`, or `__has_include_next(` (after macro expansion if the directive argument starts with an identifier!).
  - Inside `<...>`, `/*` and `//` are ordinary header-path characters (NOT comments), and `\` does NOT start an escape sequence (though Phase-2 `\`+`\n` splicing still applies).
- **Maximal-Munch `pp-number` (`C17 §6.4.8` + `C23 digit separator '`)**:
  - Grammar: `.?[0-9] ( [0-9a-zA-Z_.] | '[0-9a-zA-Z_] | [eEpP][+-] )*`.
  - Crucial trap: `0x1E+2` is **one** `pp-number` (`0x1E+2` -> syntax error in Phase 7 unless `0x1p+2`!), whereas `0x1F+2` is **three** tokens (`0x1F`, `+`, `2`) because only `e`/`E`/`p`/`P` may consume a trailing `+` or `-`!

## 3. Phase 4 Preprocessor & Corrected Dave Prosser Blue-Paint Engine (`src/pp/`, `PORT-05`)

### 3.1 Persistent Arena `HideSetTable` (`WP-09`)
Every `HideSetId` (`int32`, `0` = empty set `{}`) indexes a canonical deduplicated sorted slice of `MacroId`s in `HideSetTable`:
- `hideset_contains(tbl, hs, m) -> bool`
- `hideset_add(tbl, hs, m) -> HideSetId`
- `hideset_union(tbl, a, b) -> HideSetId`
- `hideset_intersect(tbl, a, b) -> HideSetId`

Because macro nesting depth rarely exceeds 8–16 elements, sorted small-slice merge + FNV-1a interning guarantees $O(k)$ set operations with zero per-token heap allocations on cache hit!

### 3.2 Corrected Dave Prosser Algorithm (Closing Both Classic Prosser Bugs, `WP-10`)

Naive transcriptions of Prosser's 1986 X3J11 working note fail two famous real-world regressions (`glue(xgl, ue)(1, 2)` and `j(kk(k), kk(k))(l)`). `ncc` implements the exact corrected Clang/`slimcc` rules:

1. **Blue-Paint Check on Next Token `t`**:
   - If `(t.flags & PP_FLAG_NO_EXPAND) != 0` OR `hideset_contains(t.hideset, M)`: mark `t.flags |= PP_FLAG_NO_EXPAND` permanently and emit `t` unexpanded.
   - *(Why permanent `PP_FLAG_NO_EXPAND` matters)*: In `#define f a+f`, `#define A(x) (x+2)`, `#define B(x) A(x)+1`, expanding `B(f)` expands argument `f` -> `a + f(blue)`. Even if `f(blue)` later passes through another macro substitution with a narrower hideset intersection, its `PP_FLAG_NO_EXPAND` bit stays sticky so `f` never re-expands (`(a+f+2)+1`, matching GCC & Clang!).
2. **Object-Like Macro `M`**:
   - Compute `hs_new = hideset_add(t.hideset, M)`.
   - Perform `##` pasting on body tokens first (see Step 4), then stamp every output body token `r` with `r.hideset = hideset_union(r.hideset, hs_new)` and push back onto the rescan input stack.
3. **Function-Like Macro `M(p1, ..., pn)` with Closing Paren Token `rparen`**:
   - Collect raw balanced-paren argument token slices `raw_args[0..n]`. (If EOF hits before `)` -> diagnostic `NCC-PP-012`; if next token is not `(`, `M` is **not** invoked and emits as an ordinary identifier!).
   - For each parameter `pi`:
     - If `pi` appears as an operand of `#` -> pre-compute `stringized_arg[i]` from `raw_args[i]` (before macro expansion!).
     - If `pi` appears as an operand of `##` -> keep `raw_args[i]` unexpanded for paste sites (substituting a single `PpTokKind.Placemarker` if `raw_args[i]` is empty!).
     - If `pi` appears in a normal (non-`#`, non-`##`) body position -> recursively expand `raw_args[i]` in an isolated sub-stream to produce `expanded_args[i]`.
   - **Prosser Fix #1 (Name-vs-RParen Intersection)**:
     - Compute `hs_call = hideset_add(hideset_intersect(t_name.hideset, rparen.hideset), M)`.
4. **Prosser Fix #2 (`##` Token-Pasting Hide-Set Intersection & Placemarker Algebra)**:
   - Evaluate `##` left-to-right across the substituted macro body **before** stamping `hs_call`:
     - `Placemarker ## X -> X` (preserving `X`'s exact hideset!)
     - `X ## Placemarker -> X` (preserving `X`'s exact hideset!)
     - `Placemarker ## Placemarker -> Placemarker`
     - `L ## R` (two real tokens): concatenate raw spellings of `L` and `R` into `paste_buf`, re-lex as a single Phase-3 `PpToken` `P`. (If re-lexing yields `0` or `>= 2` tokens -> hard error `NCC-PP-018: pasting formed invalid preprocessing token`, except empty result yields `Placemarker`). Set **`P.hideset = hideset_intersect(L.hideset, R.hideset)`** (NEVER union!).
   - Strip all surviving `Placemarker` tokens.
   - Stamp every resulting token `r` with `r.hideset = hideset_union(r.hideset, hs_call)` and push onto the rescan stack (preserving `t_name`'s `PP_FLAG_AT_BOL` and `PP_FLAG_LEADING_WS` on the very first emitted token, or propagating `LEADING_WS` onto the next token in stream if the macro expanded to zero tokens!).

### 3.3 Directive & C23 Extension Rules (`WP-11`, `WP-12`, `WP-13`)
- **`#` Stringizing (`C17 §6.10.3.2`)**: Trim leading/trailing whitespace; collapse internal whitespace/newlines between tokens in `raw_arg` to a single `' '`; inside `CharConst` and `StringLit` tokens only, escape `\` -> `\\` and `"` -> `\"`; wrap in `"..."`.
- **`__VA_ARGS__` & C23 `__VA_OPT__(...)` (`C23 §6.10.3.5`)**:
  - Inside a variadic macro, `__VA_OPT__(body)` expands its variadic arguments in a trial check: if the trial expansion produces **at least one non-`Placemarker` token**, substitute `body` (which then participates normally in `##` pasting and rescanning!); if empty, substitute a single `PpTokKind.Placemarker` (so `, __VA_OPT__(foo)` or `, ## __VA_ARGS__` GNU comma-deletion both work cleanly!).
- **`#include` & `#include_next`**:
  - Maintain an ordered `search_roots: List<IncludeRoot>` tagged `{ QuoteDir, IPath, SystemPath }`:
    1. For `"foo.h"`: check current file's `dir_sym` first (unless `-I-`), then `QuoteDir` (`-iquote`), then `IPath` (`-I`), then `SystemPath` (`include/ncc`, `/usr/local/include`, `/usr/include/x86_64-linux-gnu`, `/usr/include`).
    2. For `<foo.h>`: start at `IPath` -> `SystemPath`.
    3. For `#include_next "foo.h"` / `<foo.h>`: start at `current_file.search_chain_idx + 1`! (Crucial for compiler-supplied `<limits.h>` / `<stdint.h>` wrapping libc's `<limits.h>`!).
- **`_Pragma("...")` (`C17 §6.10.9`)**: Recognized anywhere in Phase 4 (including macro expansion output); destringizes `"..."` (`\"` -> `"`, `\\` -> `\`), lexes as a synthetic `#pragma ...` directive (`once`, `pack(push/pop, N)`, `GCC diagnostic`, `STDC FP_CONTRACT`).
- **C23 `#embed` Fast-Path (`C23 §6.10.4`)**:
  - Supports `limit(N)`, `prefix(...)`, `suffix(...)`, `if_empty(...)`, plus `__has_embed(...)` returning `0` (`__STDC_EMBED_NOT_FOUND__`), `1` (`__STDC_EMBED_FOUND__`), or `2` (`__STDC_EMBED_EMPTY__`).
  - If the embedded byte slice is `> 64` bytes and appears outside macro-argument stringizing/pasting, emit `prefix` tokens + a single `PpTokKind.EmbedBlob` carrying `(blob_id, offset, len)` + `suffix` tokens. `parse_initializer` (`02` §4) copies `EmbedBlob` straight into `unsigned char[]` / `char[]` initializers in $O(1)$ AST nodes instead of allocating millions of `0..255` integer tokens! (Under `ncc -E`, `EmbedBlob` formats out as comma-separated decimal integers `0x00..0xFF`).
- **`#if` / `#elif` / `#elifdef` / `#elifndef` (C17 §6.10.1 + C23 §6.10.1)**:
  - Evaluate `defined X` / `defined(X)`, `__has_include(...)`, `__has_embed(...)`, and `__has_c_attribute(...)` before general macro substitution on those operator arguments; expand remaining macros; map C23 `true` -> `1`, `false` -> `0`, and any remaining identifier -> `0i64`.
  - Parse constant expression with recursive-descent precedence climbing over dual `{ bits: uint64, is_unsigned: bool }` (`intmax_t` / `uintmax_t` 64-bit two's-complement math, short-circuiting unevaluated arms of `0 && (1/0)` and `1 ? 42 : (1/0)` without dividing by zero!).

## 4. Phases 5–6 Character Constants, String Encodings & Concatenation (`src/lex/`, `PORT-06`, `WP-14`)

| Prefix | C17 Type | C23 Type | Element Width | Concatenation Rule (`"a" PRE"b"`) |
| :--- | :--- | :--- | :--- | :--- |
| *(none)* | `char[N]` (`int` for `'a'`) | `char[N]` (`int` for `'a'`) | `1 B` (UTF-8) | Adopts partner's prefix if partner is prefixed. |
| `u8` | `char[N]` | `unsigned char[N]` (`unsigned char` for `u8'a'`) | `1 B` (UTF-8) | Combines with unprefixed or `u8`; error with `L`/`u`/`U`. |
| `u` | `char16_t[N]` (`uint_least16_t`) | `char16_t[N]` | `2 B` (UTF-16LE) | Combines with unprefixed or `u`; error with `L`/`u8`/`U`. |
| `U` | `char32_t[N]` (`uint_least32_t`) | `char32_t[N]` | `4 B` (UTF-32LE) | Combines with unprefixed or `U`; error with `L`/`u8`/`u`. |
| `L` | `wchar_t[N]` (`int32` on Linux) | `wchar_t[N]` | `4 B` (UTF-32LE) | Combines with unprefixed or `L`; error with `u8`/`u`/`U`. |

- **Escape sequences**: `\a` (`7`), `\b` (`8`), `\e` (`27`, GNU ext for system/terminal code), `\f` (`12`), `\n` (`10`), `\r` (`13`), `\t` (`9`), `\v` (`11`), `\\`, `\'`, `\"`, `\?`, octal `\0`..`\377` (at most 3 octal digits!), hex `\xH+` (unbounded hex digits, range-checked to element width -> `NCC-LEX-014` on overflow), and UCNs `\uXXXX` / `\UXXXXXXXX` (rejecting surrogates `D800..DFFF` and `> 10FFFF` per C17 §6.4.3p2).
