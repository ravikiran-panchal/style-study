# style-study: fetch the tools into windows\tools and the Whisper model into models\ (Windows 10/11, 64-bit).
# The launchers run this by themselves the first time, so a plain "Code > Download ZIP" copy works.
# Downloads the ready-made tools from this project's GitHub release (~250 MB: Python, ffmpeg, whisper.cpp,
# yt-dlp, Deno) and the Whisper small model (~490 MB).
# Manual run:  powershell -ExecutionPolicy Bypass -File windows\install_tools.ps1
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root = Split-Path -Parent $Here
$Rel = "https://github.com/ravikiran-panchal/style-study/releases/latest/download"
$Models = Join-Path $Root "models"
New-Item -ItemType Directory -Force -Path $Models | Out-Null
Write-Host "style-study: first-time setup (needs internet, about 750 MB). This happens only once."

$Py = Join-Path $Here "tools\python\python.exe"
$Cli = Join-Path $Here "tools\bin\whisper-cli.exe"
if (-not (Test-Path $Py) -or -not (Test-Path $Cli)) {
  Write-Host "Downloading the tools (Python, ffmpeg, whisper.cpp, yt-dlp, Deno) ..."
  $zip = Join-Path $Root "_tools.zip"
  Invoke-WebRequest "$Rel/style-study-windows-tools.zip" -OutFile $zip
  $old = Join-Path $Here "tools"
  if (Test-Path $old) { Remove-Item $old -Recurse -Force }
  Expand-Archive $zip -DestinationPath $Root -Force
  Remove-Item $zip
}

if (-not (Get-ChildItem $Models -Filter "ggml-*.bin" -ErrorAction SilentlyContinue)) {
  Write-Host "Downloading the Whisper small model (~490 MB) ..."
  $part = Join-Path $Models "ggml-small.bin.part"
  try { Invoke-WebRequest "$Rel/ggml-small.bin" -OutFile $part }
  catch { Invoke-WebRequest "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin" -OutFile $part }
  Move-Item $part (Join-Path $Models "ggml-small.bin") -Force
}

Get-ChildItem $Root -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
& $Py -I (Join-Path $Root "engine\stylestudy.py") doctor
exit $LASTEXITCODE
