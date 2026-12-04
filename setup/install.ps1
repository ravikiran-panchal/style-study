# style-study setup for Windows (used by the Claude plugin, safe to run by hand).
# Copies the kit into %USERPROFILE%\style-study (or $env:STYLESTUDY_HOME) and downloads the tools and speech
# model there, once. Re-running updates the kit's files and keeps the tools and the model.
# Run:  powershell -ExecutionPolicy Bypass -File setup\install.ps1
param([string]$Src = (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)))
$ErrorActionPreference = "Stop"
$Dest = if ($env:STYLESTUDY_HOME) { $env:STYLESTUDY_HOME } else { Join-Path $env:USERPROFILE "style-study" }
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
Write-Host "style-study: installing to $Dest"
robocopy $Src $Dest /MIR /NFL /NDL /NJH /NJS /NP /XD .git dist _build _tests tools /XF *.bin .last_study | Out-Null
if ($LASTEXITCODE -ge 8) { Write-Host "Copy failed (robocopy code $LASTEXITCODE)"; exit 1 }
& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Dest "windows\install_tools.ps1")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "style-study: ready in $Dest"
