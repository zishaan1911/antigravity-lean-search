# antigravity-lean-search

Token-saving code search for Google Antigravity's agent. It finds the exact snippet to change for a feature, bugfix or hotfix in a large repo the way Claude Code does (grep/glob agentic search, no embeddings), tuned to read as few tokens as possible.

## What's inside

| Path | What it is | Token cost |
|---|---|---|
| `skills/locate-code-lean/SKILL.md` | The full procedure. Loaded only when a task matches. | Only when used |
| `skills/locate-code-lean/scripts/find.py` | Search tool: counts first, lines only when ≤15 hits, skips noise/tests/lockfiles, truncates long lines, `--outline` and `--files` modes. Uses ripgrep if installed, otherwise pure Python. | Only its output |
| `rules/lean-search.md` | 4-line always-on rule that points to the skill and sets hard limits. | Every turn (kept tiny) |
| `templates/.rgignore` | Copy into a repo root to drop noise from every search. | Saves tokens |

## Install (global, all workspaces)

Windows:
```powershell
git clone <this repo> ; cd antigravity-lean-search
powershell -ExecutionPolicy Bypass -File .\install.ps1
```
macOS/Linux:
```bash
git clone <this repo> && cd antigravity-lean-search && bash install.sh
```

This copies the skill to `~/.gemini/config/skills/locate-code-lean/` and the rule to `~/.gemini/config/rules/lean-search.md`. Restart Antigravity afterwards. Requires Python 3. ripgrep is optional (`winget install BurntSushi.ripgrep.MSVC`).

## Search tool cheatsheet

```
python ~/.gemini/config/skills/locate-code-lean/scripts/find.py PATTERN [PATH] [-g GLOB] [-t EXT] [-w] [-i] [-F] [-C N] [--tests]
python .../find.py --files "*auth*" src
python .../find.py --outline src/auth/token.py
```
