---
name: locate-code-lean
description: Finds the exact code to change for a feature, bugfix or hotfix in a large repository with grep-style agentic search, reading as few tokens as possible. Use before editing code in a large or unfamiliar codebase, or when asked to fix a bug, add a feature, or apply a hotfix.
---

# Locate Code (Token-Lean)

Goal: find and change the exact snippet with the fewest tokens read and written.
Optimize for **tokens, not time**. Several small, precise calls beat one large one.
Prefer exact-string search over semantic/embedding codebase search whenever an identifier or literal exists.

## The search tool
Use the bundled script for every content search. It prints counts when there are many hits and lines only when there are few, skips noise dirs, test files and lockfiles, and cuts long lines:

```
python "$HOME/.gemini/config/skills/locate-code-lean/scripts/find.py" PATTERN [PATH] [options]
```
(On Windows use `py` if `python` is not found. Below, `find` means this command.)

| Need | Command |
|---|---|
| Literal error/UI text | `find -F "Invalid token format"` |
| Where is X defined | definition pattern (below) |
| Who calls X | `find -w X src` |
| Restrict | add a sub-PATH, `-g "*.ts"`, `-t py` |
| Include tests | `--tests` |
| A few lines of context | `-C 2` (only applied when hits are few) |
| Files by name | `find --files "*auth*" src` |
| File structure (instead of reading it) | `find --outline path/to/file.py` |

Definition pattern (replace X):
```
find "(def|function|class|interface|type|func|fn) X\b|\bX\s*[:=]\s*(async\s*)?\(" src
```

Only use raw `rg`/`grep` if the script is unavailable, and then always with `-c` or `-l` first, a scoped path, and `-m 5 --max-columns 160`.

## Core rules
1. **Count before you read.** If the output says "N matches in M files", narrow (sub-path, glob, `-w`, definition pattern) and search again. Don't open the files yet.
2. **Read ranges, not files.** Never view a whole file over ~150 lines. Run `--outline` first, then view only the target line range.
3. **Never read the same range twice.** Keep track of file + lines already seen.
4. **Stop when found.** Once you've confirmed the target and its direct callers, stop exploring.

## Procedure
1. **Pull an anchor out of the request (no tool calls).** In order of preference: stack-trace file:line → open that range directly. Exact error/log/UI string. Function/class/route/config-key name. A similar existing feature to copy. If there's no anchor and the repo is large, ask the user one question (error text, file, screen) instead of exploring.
2. **Orient only if the layout is unknown.** Read the first ~40 lines of `AGENTS.md`/`GEMINI.md`/README. List the top level plus one relevant dir, never recursively.
3. **Search** with the tool. Narrow until there are ≤15 hits.
4. **Read minimally**: outline → target function's range. Read callers only if the change affects a signature, return value or behavior they rely on.
5. **Bugs: trace backwards** from the symptom, one hop at a time (who passed this value?). For regressions, check history first:
   `git log --oneline -S "text" -- path | head -5`, `git show --stat <sha>`, `git show <sha> -- file`.
6. **Edit the smallest exact chunk.** Replace only the changed lines plus enough context to be unique. Group a file's changes into one multi-chunk edit. Match the existing style, and don't reformat, reorder imports or tidy untouched code. Don't re-read a file after a successful edit.
7. **Verify narrowly.** Run one targeted test (`pytest path::test -q`, `npx jest file -t "name"`), always piped through `| tail -30` (PowerShell: `| Select-Object -Last 30`). Lint/type-check only the changed files.
8. **Report in a few lines**: file + line range changed, cause/approach in one line, test command + result. Don't paste the diff unless asked.

## Never
- `cat`/view whole large files, `ls -R`, `tree`, `find .`/`Get-ChildItem -Recurse` at the repo root.
- Search `node_modules`, `dist`, `build`, `vendor`, `.git`, lockfiles, minified or generated files.
- Open several candidate files "just to see".
- Dump full build/test/install logs.
- Narrate the search at length in chat.
