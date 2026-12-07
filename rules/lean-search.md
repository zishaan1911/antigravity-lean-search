---
trigger: always_on
description: Token-saving limits for searching and reading code
---
- Before changing code, use the `locate-code-lean` skill.
- Search with `python "$HOME/.gemini/config/skills/locate-code-lean/scripts/find.py"` (counts first, lines only when few). Never read a whole file over ~150 lines: outline, then a line range.
- Never search or list node_modules/dist/build/vendor/.git, and never re-read a range you already saw.
- Pipe test/build output through `| tail -30` (PowerShell: `| Select-Object -Last 30`).
