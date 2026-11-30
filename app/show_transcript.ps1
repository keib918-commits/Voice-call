# Voice call - open the PC call window (animation + live transcript) for one call.
# Closes an earlier call window of this install (only pythonw processes running this folder's transcript_viewer.pyw),
# then opens a new one that follows the given transcript file.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File "<install>\app\show_transcript.ps1" -Path "<call folder>\transcript.md"
param([Parameter(Mandatory = $true)][string]$Path)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Path)) { throw "transcript not found: $Path" }
$viewer = Join-Path $PSScriptRoot "transcript_viewer.pyw"
Get-CimInstance Win32_Process -Filter "Name like 'python%'" |
  Where-Object { $_.CommandLine -and $_.CommandLine.Contains($viewer) } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
# The window computes its picture with numpy, so it runs on the Python environment made by install.ps1.
$pyw = Join-Path (Split-Path -Parent $PSScriptRoot) ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $pyw)) { throw "pythonw of the voice-call environment not found: $pyw (run install.ps1)" }
$p = Start-Process -FilePath $pyw -ArgumentList @("`"$viewer`"", "`"$Path`"") -PassThru
Start-Sleep -Milliseconds 1500
if ($p.HasExited) { throw "the call window closed at once (exit $($p.ExitCode))" }
"OK transcript window pid $($p.Id)"
