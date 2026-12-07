#!/usr/bin/env bash
# Installs the lean-search skill + rule globally for Google Antigravity (macOS/Linux).
# Usage (from the repo folder):  bash install.sh
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
cfg="$HOME/.gemini/config"
mkdir -p "$cfg/skills/locate-code-lean" "$cfg/rules"
cp -R "$src/skills/locate-code-lean/." "$cfg/skills/locate-code-lean/"
cp "$src/rules/lean-search.md" "$cfg/rules/"
echo "Installed skill -> $cfg/skills/locate-code-lean"
echo "Installed rule  -> $cfg/rules/lean-search.md"
command -v rg >/dev/null || echo "Optional: install ripgrep (brew install ripgrep / apt install ripgrep) for faster search."
echo "Restart Antigravity to pick up the changes."
