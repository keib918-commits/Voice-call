# uninstall.ps1 - removes what install.ps1 set up for the voice-call tool. It asks before every step.
#
# Run it from this folder (double-click uninstall.cmd, or in PowerShell):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1
#
# Steps (each one asked, default = keep): stop the phone bridge, remove the MCP registration "voice-call",
# remove the /call skill folder (only if it is the one this install wrote), remove the Startup shortcut, remove
# .venv, remove downloaded speech-recognition models, remove data (call records and logs), remove settings.
# The program folder itself is left for you to delete. Tailscale Serve is not touched; the command to turn it off
# is printed. The source of this file is ASCII only; the Korean messages are in installer\messages.ko.json (UTF-8).

$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$App = Join-Path $Root 'app'
$Data = Join-Path $Root 'data'
$Venv = Join-Path $Root '.venv'
$BridgePy = Join-Path $App 'phone_bridge.py'

$Lang = 'ko'   # the messages follow the language in settings.json
try { if ([string](Get-Content -LiteralPath (Join-Path $Root 'settings.json') -Raw -Encoding UTF8 | ConvertFrom-Json).language -eq 'en') { $Lang = 'en' } } catch { }
$M = $null
try { $M = Get-Content -LiteralPath (Join-Path $Root ('installer\messages.' + $Lang + '.json')) -Raw -Encoding UTF8 | ConvertFrom-Json } catch { $M = $null }
function T([string]$key) {
  $fmt = $key
  if ($M -and $M.PSObject.Properties[$key]) { $fmt = [string]$M.$key }
  if ($args.Count -gt 0) { return ($fmt -f $args) }
  return $fmt
}
function Ask([string]$question) {
  $a = Read-Host ('{0} {1}' -f $question, (T 'yes_no'))
  if ($null -eq $a) { return $false }
  $a = $a.Trim().ToLower()
  return ($a -eq 'y' -or $a -eq 'yes' -or $a -eq [string][char]0x315B -or $a -eq [string][char]0xC608)
}
function Say([string]$text) { Write-Host ('  ' + $text) }
function Remove-Path([string]$path) {
  try {
    Remove-Item -LiteralPath $path -Recurse -Force -ErrorAction Stop
    Say (T 'u_removed' $path)
  } catch { Write-Host ('  ' + (T 'u_fail' $path)) -ForegroundColor Yellow }
}
function Find-Claude {
  $c = Get-Command claude -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($c -and $c.Source) { return $c.Source }
  $paths = @(
    (Join-Path $env:USERPROFILE '.local\bin\claude.exe'),
    (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links\claude.exe'),
    (Join-Path $env:APPDATA 'npm\claude.cmd')
  )
  foreach ($p in $paths) { if ($p -and (Test-Path -LiteralPath $p)) { return $p } }
  return $null
}
Write-Host (T 'u_title' $Root) -ForegroundColor Green
Say (T 'u_intro')
Write-Host ''

# phone bridge and call windows started from this folder
$procs = Get-CimInstance Win32_Process -Filter "Name like 'python%'" -ErrorAction SilentlyContinue |
  Where-Object { $_.CommandLine -and ($_.CommandLine.Contains($BridgePy) -or $_.CommandLine.Contains((Join-Path $App 'transcript_viewer.pyw'))) }
if ($procs -and (Ask (T 'u_bridge_stop'))) {
  $procs | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Say (T 'u_bridge_stopped')
}

# MCP registration
if (Ask (T 'u_mcp')) {
  $Claude = Find-Claude
  $ok = $false
  if ($Claude) {
    & $Claude mcp remove voice-call --scope user >$null 2>$null
    $ok = ($LASTEXITCODE -eq 0)
  }
  if ($ok) { Say (T 'u_mcp_done') } else { Say (T 'u_mcp_none') }
}

# the /call skill - only the one this install wrote (it names this folder)
$skillDir = Join-Path $env:USERPROFILE '.claude\skills\call'
$skillFile = Join-Path $skillDir 'SKILL.md'
if (Test-Path -LiteralPath $skillFile) {
  $mine = $false
  try { $mine = ([System.IO.File]::ReadAllText($skillFile, [System.Text.Encoding]::UTF8)).Contains($Root) } catch { $mine = $false }
  if (-not $mine) { Say (T 'u_skill_foreign' $skillDir) }
  elseif (Ask (T 'u_skill' $skillDir)) { Remove-Path $skillDir }
  else { Say (T 'u_kept' $skillDir) }
}

# Startup shortcut
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'voice-call phone bridge.lnk'
if (Test-Path -LiteralPath $lnk) {
  if (Ask (T 'u_startup' $lnk)) { Remove-Path $lnk } else { Say (T 'u_kept' $lnk) }
}

# Python environment
if (Test-Path -LiteralPath $Venv) {
  if (Ask (T 'u_venv')) { Remove-Path $Venv } else { Say (T 'u_kept' $Venv) }
}

# downloaded speech-recognition models (Hugging Face cache, faster-whisper models only)
$hub = $env:HF_HUB_CACHE
if (-not $hub) {
  if ($env:HF_HOME) { $hub = Join-Path $env:HF_HOME 'hub' } else { $hub = Join-Path $env:USERPROFILE '.cache\huggingface\hub' }
}
if (Test-Path -LiteralPath $hub) {
  $models = @(Get-ChildItem -LiteralPath $hub -Directory -Filter 'models--*faster-whisper*' -ErrorAction SilentlyContinue)
  if ($models.Count -gt 0) {
    $bytes = 0
    foreach ($m in $models) { $bytes += (Get-ChildItem -LiteralPath $m.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum }
    if (Ask (T 'u_models' $models.Count ([int]($bytes / 1MB)) $hub)) { foreach ($m in $models) { Remove-Path $m.FullName } }
  }
}

# call records and logs
if (Test-Path -LiteralPath $Data) {
  if (Ask (T 'u_data')) { Remove-Path $Data } else { Say (T 'u_kept' $Data) }
}

# settings
$settingsFiles = @((Join-Path $Root 'settings.json'), (Join-Path $Root 'bridge_projects.json')) | Where-Object { Test-Path -LiteralPath $_ }
if ($settingsFiles -and (Ask (T 'u_settings'))) { foreach ($f in $settingsFiles) { Remove-Path $f } }

Write-Host ''
Say (T 'u_tailscale')
Write-Host ('    tailscale serve --https=8443 off')
Write-Host ''
Say (T 'u_restart')
Write-Host (T 'u_done' $Root) -ForegroundColor Green
