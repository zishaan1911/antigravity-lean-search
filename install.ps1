# Installs the lean-search skill + rule globally for Google Antigravity (Windows).
# Usage (from the repo folder):  powershell -ExecutionPolicy Bypass -File .\install.ps1
$ErrorActionPreference = "Stop"
$src = $PSScriptRoot
$cfg = Join-Path $HOME ".gemini\config"
$skillDst = Join-Path $cfg "skills\locate-code-lean"
$ruleDst = Join-Path $cfg "rules"

New-Item -ItemType Directory -Force -Path $skillDst, $ruleDst | Out-Null
Copy-Item -Recurse -Force (Join-Path $src "skills\locate-code-lean\*") $skillDst
Copy-Item -Force (Join-Path $src "rules\lean-search.md") $ruleDst

Write-Host "Installed skill -> $skillDst"
Write-Host "Installed rule  -> $ruleDst\lean-search.md"
if (-not (Get-Command rg -ErrorAction SilentlyContinue)) {
  Write-Host "Optional: install ripgrep for faster search:  winget install BurntSushi.ripgrep.MSVC"
}
Write-Host "Restart Antigravity to pick up the changes."
