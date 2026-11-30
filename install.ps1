# install.ps1 - installs the voice-call tool for Claude Code on this Windows PC.
#
# Run it from this folder (double-click install.cmd, or in PowerShell):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
#
# What it does (it asks before anything outside this folder):
#   1. checks Python 3.12+ and Claude Code
#   2. makes a Python environment in .venv inside this folder and installs requirements.txt
#      (and, if you agree and have an NVIDIA card, requirements-gpu.txt)
#   3. creates settings.json from settings.example.json if it does not exist yet, asking the assistant's name, how it
#      addresses you and the wake word (Enter keeps the default); creates bridge_projects.json from its example
#   4. creates data\bridge_token.txt (secret for the phone bridge) if it does not exist yet
#   5. registers the MCP server "voice-call" in Claude Code (user scope)
#   6. copies the /call skill into %USERPROFILE%\.claude\skills\call (asked; an existing folder is never overwritten
#      without asking, and is moved aside, not deleted)
#   7. optionally adds a Startup shortcut for the phone bridge
#   8. prints the Tailscale Serve command for phone calls (it does not run it)
# Running it again is safe: what exists is kept unless you agree to replace it.
# The source of this file is ASCII only; the Korean messages are in installer\messages.ko.json (UTF-8).

$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$App = Join-Path $Root 'app'
$Data = Join-Path $Root 'data'
$Venv = Join-Path $Root '.venv'
$VenvPy = Join-Path $Venv 'Scripts\python.exe'
$VenvPyw = Join-Path $Venv 'Scripts\pythonw.exe'
$ServerPy = Join-Path $App 'server.py'
$BridgePy = Join-Path $App 'phone_bridge.py'
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

# ------------------------------------------------------------------ messages (installer\messages.<ko|en>.json)
function Read-Messages([string]$lang) {
  try { return (Get-Content -LiteralPath (Join-Path $Root ('installer\messages.' + $lang + '.json')) -Raw -Encoding UTF8 | ConvertFrom-Json) }
  catch { return $null }
}
function ConvertTo-LangCode([string]$answer) {
  # 1 / Enter / ko = Korean, 2 / en / english = English
  if ($null -eq $answer) { return 'ko' }
  $a = $answer.Trim().ToLower()
  if ($a -eq '2' -or $a -eq 'en' -or $a -eq 'e' -or $a -eq 'english') { return 'en' }
  return 'ko'
}
function Get-SettingsLang([string]$path) {
  try {
    $s = Get-Content -LiteralPath $path -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
    if ([string]$s.language -eq 'en') { return 'en' }
  } catch { }
  return 'ko'
}
$M = Read-Messages 'ko'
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
  # 'y', 'yes', the y-key on a Korean keyboard (U+315B), or the Korean word for yes (U+C608)
  return ($a -eq 'y' -or $a -eq 'yes' -or $a -eq [string][char]0x315B -or $a -eq [string][char]0xC608)
}
$script:StepNo = 0
function Step([string]$key) {
  $script:StepNo++
  Write-Host ''
  Write-Host (T 'step' $script:StepNo (T $key)) -ForegroundColor Cyan
}
function Say([string]$text) { Write-Host ('  ' + $text) }
function Warn([string]$text) { Write-Host ('  ' + $text) -ForegroundColor Yellow }
function Read-Default([string]$prompt, [string]$default) {
  # Enter alone keeps the default shown in [ ]
  $a = Read-Host ('  ' + $prompt)
  if ($null -eq $a -or $a.Trim() -eq '') { return $default }
  return $a.Trim()
}

# ------------------------------------------------------------------ JSON text helpers (keep settings.json's layout)
function Format-JsonString([string]$s) {
  $sb = New-Object System.Text.StringBuilder
  [void]$sb.Append('"')
  foreach ($ch in $s.ToCharArray()) {
    $code = [int]$ch
    if ($code -eq 34) { [void]$sb.Append('\"') }
    elseif ($code -eq 92) { [void]$sb.Append('\\') }
    elseif ($code -lt 32) { [void]$sb.Append(('\u{0:x4}' -f $code)) }
    else { [void]$sb.Append($ch) }
  }
  [void]$sb.Append('"')
  return $sb.ToString()
}
function Set-JsonValue([string]$text, [string]$key, [string]$json) {
  # replaces the value of one top-level "key": <string | [list] | number | null | true | false>
  $pattern = '("' + [regex]::Escape($key) + '"\s*:\s*)(\[[^\]]*\]|"(?:[^"\\]|\\.)*"|null|true|false|-?[0-9.]+)'
  $rx = New-Object System.Text.RegularExpressions.Regex($pattern)
  return $rx.Replace($text, ('${1}' + $json.Replace('$', '$$')), 1)
}
function New-SettingsText([string]$example, [string]$lang, [string]$name, [string]$title, [string]$wake) {
  # settings.example.json with the chosen language, name, form of address and wake word filled in
  $t = Set-JsonValue $example 'language' (Format-JsonString $lang)
  $t = Set-JsonValue $t 'assistant_name' (Format-JsonString $name)
  $t = Set-JsonValue $t 'user_title' (Format-JsonString $title)
  return (Set-JsonValue $t 'wake_words' ('[' + (Format-JsonString $wake) + ']'))
}

# ------------------------------------------------------------------ helpers
function Get-PyInfo([string]$exe, [string[]]$pre) {
  $code = "import sys;print('%d.%d|%s' % (sys.version_info[0], sys.version_info[1], sys.executable))"
  try { $out = & $exe @pre -c $code 2>$null } catch { return $null }
  if ($LASTEXITCODE -ne 0 -or -not $out) { return $null }
  $line = [string]($out | Select-Object -Last 1)
  $parts = $line.Split('|')
  if ($parts.Count -lt 2) { return $null }
  try { $v = [version]$parts[0] } catch { return $null }
  return [pscustomobject]@{ Version = $v; Exe = $parts[1].Trim() }
}

function Find-Python {
  $cands = @()
  if (Get-Command py -ErrorAction SilentlyContinue) {
    $cands += [pscustomobject]@{ Exe = 'py'; Pre = @('-3.12') }
    $cands += [pscustomobject]@{ Exe = 'py'; Pre = @('-3') }
  }
  foreach ($n in @('python', 'python3')) {
    $c = Get-Command $n -ErrorAction SilentlyContinue
    if ($c -and $c.Source -and $c.Source -notlike '*\WindowsApps\*') { $cands += [pscustomobject]@{ Exe = $c.Source; Pre = @() } }
  }
  foreach ($c in $cands) {
    $i = Get-PyInfo $c.Exe $c.Pre
    if ($i -and $i.Version -ge [version]'3.12') { return $i }
  }
  return $null
}

function Find-Claude {
  # Application only: an npm install also has claude.ps1, which would swallow the '--' of 'mcp add'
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

function Get-BridgeProcess {
  Get-CimInstance Win32_Process -Filter "Name like 'python%'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -and $_.CommandLine.Contains($BridgePy) }
}

function Get-Port {
  try {
    $s = Get-Content -LiteralPath (Join-Path $Root 'settings.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($s.bridge_port) { return [int]$s.bridge_port }
  } catch { }
  return 3791
}

# ------------------------------------------------------------------ 0. language (asked first, only on a first install)
$settingsFile = Join-Path $Root 'settings.json'
if (Test-Path -LiteralPath $settingsFile) {
  $Lang = Get-SettingsLang $settingsFile
} else {
  Write-Host (T 'lang_ask') -ForegroundColor Cyan
  $Lang = ConvertTo-LangCode (Read-Host ('  ' + (T 'lang_prompt')))
}
$Mlang = Read-Messages $Lang
if ($Mlang) { $M = $Mlang }
Write-Host (T 'title' $Root) -ForegroundColor Green
if (-not (Test-Path -LiteralPath $settingsFile)) { Say (T 'lang_chosen') }

# ------------------------------------------------------------------ 1. Python
Step 'py_check'
$pyInfo = $null
if (Test-Path -LiteralPath $VenvPy) { $pyInfo = Get-PyInfo $VenvPy @() }
if (-not $pyInfo -or $pyInfo.Version -lt [version]'3.12') { $pyInfo = Find-Python; $haveVenv = $false } else { $haveVenv = $true }
if (-not $pyInfo) { Warn (T 'py_missing'); Write-Host (T 'abort'); exit 1 }
Say (T 'py_found' $pyInfo.Version $pyInfo.Exe)
if ($pyInfo.Version -gt [version]'3.12') { Warn (T 'py_newer') }

# ------------------------------------------------------------------ Claude Code
Step 'claude_check'
$Claude = Find-Claude
if ($Claude) { Say (T 'claude_found' $Claude) }
else {
  Warn (T 'claude_missing')
  Write-Host '    irm https://claude.ai/install.ps1 | iex'
  if (-not (Ask (T 'claude_missing_go'))) { Write-Host (T 'abort'); exit 1 }
}

# ------------------------------------------------------------------ 2. environment and packages
Step 'venv'
if ($haveVenv) { Say (T 'venv_exists' $Venv) }
else {
  Say (T 'venv_create' $Venv)
  & $pyInfo.Exe -m venv $Venv
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $VenvPy)) { Warn (T 'venv_fail'); exit 1 }
}

Step 'pip'
& $VenvPy -m pip install --disable-pip-version-check -r (Join-Path $Root 'requirements.txt')
if ($LASTEXITCODE -ne 0) { Warn (T 'pip_fail'); exit 1 }

$gpu = Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'NVIDIA' } | Select-Object -First 1
if ($gpu) {
  Say (T 'gpu_found' $gpu.Name)
  & $VenvPy -m pip show -q nvidia-cublas-cu12 >$null 2>$null
  if ($LASTEXITCODE -eq 0) {
    Say (T 'kept' 'requirements-gpu.txt')
  } elseif (Ask (T 'gpu_ask')) {
    & $VenvPy -m pip install --disable-pip-version-check -r (Join-Path $Root 'requirements-gpu.txt')
    if ($LASTEXITCODE -ne 0) { Warn (T 'gpu_fail') }
  } else { Say (T 'gpu_skip') }
} else { Say (T 'gpu_none') }

# ------------------------------------------------------------------ 3-4. settings, project list, data, token
Step 'files'
# settings.json: asked once (language was asked first) - the assistant's name, how it addresses you, the wake word,
# with the defaults of the chosen language. Never asked again.
if (Test-Path -LiteralPath $settingsFile) {
  Say (T 'kept' $settingsFile)
  Say (T 'names_change' $settingsFile)
} else {
  $example = [System.IO.File]::ReadAllText((Join-Path $Root 'settings.example.json'), [System.Text.Encoding]::UTF8)
  $defName = T 'default_name'
  $defTitle = T 'default_title'
  Say (T 'names_intro')
  $name = Read-Default (T 'ask_name' $defName) $defName
  $title = Read-Default (T 'ask_title' $defTitle) $defTitle
  $wake = Read-Default (T 'ask_wake' $name) $name
  $text = New-SettingsText $example $Lang $name $title $wake
  [System.IO.File]::WriteAllText($settingsFile, $text, $Utf8NoBom)
  Say (T 'created' $settingsFile)
  Say (T 'names_saved' $name $title $wake)
  Say (T 'names_change' $settingsFile)
}
$projFile = Join-Path $Root 'bridge_projects.json'
if (Test-Path -LiteralPath $projFile) { Say (T 'kept' $projFile) }
else { Copy-Item -LiteralPath (Join-Path $Root 'bridge_projects.example.json') -Destination $projFile; Say (T 'created' $projFile) }
New-Item -ItemType Directory -Force -Path (Join-Path $Data 'calls') | Out-Null
$tok = Join-Path $Data 'bridge_token.txt'
if (Test-Path -LiteralPath $tok) { Say (T 'kept' $tok) }
else {
  $bytes = New-Object byte[] 32
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  $rng.GetBytes($bytes)
  $rng.Dispose()
  $s = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
  [System.IO.File]::WriteAllText($tok, $s, $Utf8NoBom)
  Say (T 'token_created' $tok)
}

# ------------------------------------------------------------------ 5. MCP server registration
Step 'mcp'
$claudeShown = 'claude'
if ($Claude) { $claudeShown = '"' + $Claude + '"' }
$mcpShown = '& ' + $claudeShown + ' mcp add --scope user voice-call -- "' + $VenvPy + '" "' + $ServerPy + '"'
if (-not $Claude) {
  Warn (T 'mcp_manual')
  Write-Host ('    ' + $mcpShown)
} else {
  & $Claude mcp get voice-call >$null 2>$null
  $exists = ($LASTEXITCODE -eq 0)
  $doAdd = $true
  if ($exists) {
    if (Ask (T 'mcp_exists')) { & $Claude mcp remove voice-call >$null 2>$null }
    else { $doAdd = $false; Say (T 'mcp_kept') }
  }
  if ($doAdd) {
    & $Claude mcp add --scope user voice-call '--' $VenvPy $ServerPy
    if ($LASTEXITCODE -eq 0) { Say (T 'mcp_added') }
    else { Warn (T 'mcp_fail'); Write-Host ('    ' + $mcpShown) }
  }
}

# ------------------------------------------------------------------ 6. the /call skill
Step 'skill'
$skillDir = Join-Path $env:USERPROFILE '.claude\skills\call'
$skillText = [System.IO.File]::ReadAllText((Join-Path $Root 'skills\call\SKILL.md'), [System.Text.Encoding]::UTF8)
$skillText = $skillText.Replace('__VOICE_CALL_DIR__', $Root)
$skillFile = Join-Path $skillDir 'SKILL.md'
$same = $false
if (Test-Path -LiteralPath $skillFile) {
  try { $same = ([System.IO.File]::ReadAllText($skillFile, [System.Text.Encoding]::UTF8) -ceq $skillText) } catch { $same = $false }
}
if ($same) { Say (T 'kept' $skillFile) }
elseif (Ask (T 'skill_ask' $skillDir)) {
  $go = $true
  if (Test-Path -LiteralPath $skillDir) {
    $bak = $skillDir + '.bak-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
    if (Ask (T 'skill_exists' $skillDir $bak)) { Move-Item -LiteralPath $skillDir -Destination $bak }
    else { $go = $false }
  }
  if ($go) {
    New-Item -ItemType Directory -Force -Path $skillDir | Out-Null
    [System.IO.File]::WriteAllText($skillFile, $skillText, $Utf8NoBom)
    Say (T 'skill_done' $skillFile)
  } else { Say (T 'skill_skipped') }
} else { Say (T 'skill_skipped') }

# ------------------------------------------------------------------ 7. phone bridge at sign-in
Step 'startup'
$startupDir = [Environment]::GetFolderPath('Startup')
if (-not $startupDir) {
  # no Startup folder for this profile (seen in a redirected test profile): skip the shortcut instead of failing
  $lnk = Join-Path $Root 'data\no-startup-folder.lnk'
  Warn 'Startup folder not found - skipped. Start the bridge by hand when you need phone calls (see README).'
}
else { $lnk = Join-Path $startupDir 'voice-call phone bridge.lnk' }
if (-not $startupDir) { }
elseif (Test-Path -LiteralPath $lnk) { Say (T 'startup_exists' $lnk) }
elseif (Ask (T 'startup_ask')) {
  $ws = New-Object -ComObject WScript.Shell
  $sc = $ws.CreateShortcut($lnk)
  $sc.TargetPath = $VenvPyw
  $sc.Arguments = '"' + $BridgePy + '"'
  $sc.WorkingDirectory = $App
  $sc.WindowStyle = 7
  $sc.Description = 'voice-call phone bridge'
  $sc.Save()
  Say (T 'startup_done' $lnk)
}
if (Test-Path -LiteralPath $lnk) {
  if (Get-BridgeProcess) { Say (T 'start_now_running') }
  elseif (Ask (T 'start_now_ask')) {
    Start-Process -FilePath $VenvPyw -ArgumentList ('"' + $BridgePy + '"') -WorkingDirectory $App
    Say (T 'start_now_done')
  }
}

# ------------------------------------------------------------------ 8. phone part (printed, not run)
Write-Host ''
Write-Host (T 'tailscale_title') -ForegroundColor Cyan
Say (T 'tailscale_1')
Say (T 'tailscale_2')
Write-Host ('    tailscale serve --bg --https=8443 http://127.0.0.1:' + (Get-Port))
Say (T 'tailscale_3')
Say (T 'projects_note' (Join-Path $Root 'bridge_projects.json'))

Write-Host ''
Write-Host (T 'done') -ForegroundColor Green
Say (T 'first_call_note')
