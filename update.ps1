# update.ps1 - updates this installation to the latest GitHub release, ONLY when you run it.
#
# Run it from this folder (double-click update.cmd, or in PowerShell):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1
#
# Nothing in this package checks for updates by itself. This script:
#   1. refuses while Claude Code, the call window or the phone bridge of THIS folder is running
#   2. runs installer\updater.py (with this folder's .venv Python), which reads update_source.json and VERSION, asks
#      GitHub's public API for the latest release, shows the version and its notes, asks you, downloads the zip and
#      SHA256SUMS, checks the SHA-256, backs up the files it replaces into data\backup\<old version>\ and copies only
#      the package's own files (never settings.json, bridge_projects.json, update_source.json or data\)
#   3. after a successful update, offers to run install.ps1 again (the new version may need other packages)
# On any failure the installation is left as it was. The source of this file is ASCII only; the messages are in
# installer\messages.<ko|en>.json.

$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$App = Join-Path $Root 'app'
$VenvPy = Join-Path $Root '.venv\Scripts\python.exe'

$Lang = 'ko'
try { if ([string](Get-Content -LiteralPath (Join-Path $Root 'settings.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json).language -eq 'en') { $Lang = 'en' } } catch { }
$M = $null
try { $M = Get-Content -LiteralPath (Join-Path $Root ('installer\messages.' + $Lang + '.json')) -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $M = $null }
function T([string]$key) {
  $fmt = $key
  if ($M -and $M.PSObject.Properties[$key]) { $fmt = [string]$M.$key }
  if ($args.Count -gt 0) { return ($fmt -f $args) }
  return $fmt
}
function Ask([string]$question) {
  try { $a = Read-Host ('{0} {1}' -f $question, (T 'yes_no')) } catch { return $false }
  if ($null -eq $a) { return $false }
  $a = $a.Trim().ToLower()
  return ($a -eq 'y' -or $a -eq 'yes' -or $a -eq [string][char]0x315B -or $a -eq [string][char]0xC608)
}
function Say([string]$text) { Write-Host ('  ' + $text) }

# 1. nothing of this folder may be running (Claude Code's voice-call server, the call window, the phone bridge)
$running = @(Get-CimInstance Win32_Process -Filter "Name like 'python%'" -ErrorAction SilentlyContinue |
  Where-Object { $_.CommandLine -and $_.CommandLine.Contains($App) } |
  ForEach-Object { if ($_.CommandLine -match '(server\.py|phone_bridge\.py|transcript_viewer\.pyw)') { $Matches[1] } else { 'python' } } |
  Sort-Object -Unique)
if ($running.Count -gt 0) {
  Write-Host (T 'up_title' $Root) -ForegroundColor Green
  Write-Host ('  ' + (T 'up_busy' ($running -join ', '))) -ForegroundColor Yellow
  exit 3
}

# 2. the updater itself
if (-not (Test-Path -LiteralPath $VenvPy)) { Say (T 'up_no_python'); exit 1 }
& $VenvPy (Join-Path $Root 'installer\updater.py')
$rc = $LASTEXITCODE

# 3. after an update: the installer again (it is the NEW install.ps1), then reopen Claude Code
if ($rc -eq 0) {
  if (Ask (T 'up_run_installer')) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root 'install.ps1')
  }
  Write-Host ('  ' + (T 'up_reopen')) -ForegroundColor Green
}
exit $rc
