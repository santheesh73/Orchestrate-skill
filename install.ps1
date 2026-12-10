# Install the Orchestrate skills into Claude Code's user skill folder.
# Usage: ./install.ps1 [-Agents]   (-Agents also copies into ~/.agents/skills)
param([switch]$Agents)
$ErrorActionPreference = "Stop"
$src = Join-Path $PSScriptRoot "skills"
function Install-To($dest) {
  New-Item -ItemType Directory -Force -Path $dest | Out-Null
  Get-ChildItem -Directory $src -Filter "hackerrank-orchestrate*" | ForEach-Object {
    $target = Join-Path $dest $_.Name
    if (Test-Path $target) { Remove-Item -Recurse -Force $target }
    Copy-Item -Recurse $_.FullName $target
    Write-Output "installed $target"
  }
}
Install-To (Join-Path $HOME ".claude/skills")
if ($Agents) { Install-To (Join-Path $HOME ".agents/skills") }
