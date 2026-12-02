# get.ps1 - one-line install of Voice-call (hands-free voice calls for Claude Code) on Windows:
#   irm https://raw.githubusercontent.com/keib918-commits/Voice-call/main/get.ps1 | iex
#
# What it does - read it before you run it:
#   1. asks GitHub's public API for the latest release of keib918-commits/Voice-call (no account, no token)
#   2. downloads the release's zip and SHA256SUMS into a new temporary folder; a SHA-256 mismatch stops everything
#   3. unpacks the zip into %USERPROFILE%\Voice-call, the folder the tool lives in; refuses if that folder is not empty
#   4. starts the normal installer (install.ps1, as install.cmd does) in this window; it asks before every change
# It talks only to GitHub over HTTPS, sends nothing about you or this PC, installs no other software, and writes
# only to the temporary folder (removed at the end) and the Voice-call folder.
#
# Optional environment variables (set them before running, e.g.  $env:VOICE_CALL_GET_DEST = 'D:\Voice-call'):
#   VOICE_CALL_GET_DEST=<folder>   install into this folder instead of %USERPROFILE%\Voice-call
#   VOICE_CALL_GET_NO_INSTALL=1    stop after unpacking; do not start the installer
#   VOICE_CALL_GET_TEST_API=<url>  FOR TESTS ONLY: replaces https://api.github.com; accepted only when it is exactly
#                                  http://127.0.0.1:<port> (anything else is ignored)
# Exit code ($LASTEXITCODE): 0 done, 1 failed (nothing installed), 2 the folder is not empty (nothing changed),
# otherwise the installer's own exit code. Windows PowerShell 5.1 or newer. The source is ASCII only.
# Everything runs inside one script block: a cut-off download does not parse, so nothing runs, and no variables or
# functions are left behind in your PowerShell session.

& {
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue'   # the progress bar makes downloads in Windows PowerShell 5.1 very slow

  $Repo = 'keib918-commits/Voice-call'
  $GitHubApi = 'https://api.github.com'
  # the hosts a release download may come from - the same list as installer\updater.py
  $GitHubHosts = @('api.github.com', 'github.com', 'objects.githubusercontent.com',
                   'release-assets.githubusercontent.com', 'github-releases.githubusercontent.com')
  $UserAgent = 'voice-call-get'
  $MaxJson = 2MB
  $MaxZip = 200MB
  $MaxUnzipped = 500MB
  $MaxEntries = 5000

  function Say([string]$text) { Write-Host ('  ' + $text) }

  function Resolve-ApiBase {
    # the test hook: only exactly http://127.0.0.1:<port> (optionally with one trailing /) is accepted
    $t = [string]$env:VOICE_CALL_GET_TEST_API
    if ($t) {
      $p = 'http://127.0.0.1:'
      $rest = ''
      if ($t.StartsWith($p, [StringComparison]::Ordinal)) { $rest = $t.Substring($p.Length) }
      if ($rest.EndsWith('/')) { $rest = $rest.Substring(0, $rest.Length - 1) }
      if ($rest -match '^[0-9]{1,5}$') { return ($p + $rest) }
      Write-Host '  note: VOICE_CALL_GET_TEST_API ignored (only http://127.0.0.1:<port> is accepted)' -ForegroundColor Yellow
    }
    return $GitHubApi
  }

  function Test-Url([string]$url) {
    # https on a GitHub host only (no user name, no other port); plain http to 127.0.0.1 only in test mode
    $u = $null
    if (-not [Uri]::TryCreate($url, [UriKind]::Absolute, [ref]$u)) { return $false }
    if ($u.UserInfo) { return $false }
    if ($u.Scheme -eq 'https' -and $u.IsDefaultPort -and ($GitHubHosts -contains $u.Host)) { return $true }
    if ($TestMode -and $u.Scheme -eq 'http' -and $u.Host -eq '127.0.0.1') { return $true }
    return $false
  }

  function Get-HttpMessage([int]$code, [string]$label) {
    if ($code -eq 404 -and $label -eq 'releases/latest') {
      return ('GitHub has no published release of ' + $Repo + ' (HTTP 404). The repository may not be public yet.')
    }
    if ($code -eq 403 -or $code -eq 429) {
      return ('GitHub refused the request (HTTP ' + $code + ') - usually the hourly limit for requests without an account. Try again later.')
    }
    return ('HTTP ' + $code + ' for ' + $label)
  }

  function Get-Bytes([string]$url, [string]$accept, [long]$limit, [string]$label) {
    # one request at a time: every address, redirects included, is checked BEFORE anything is sent to it
    for ($hop = 0; $hop -le 5; $hop++) {
      if (-not (Test-Url $url)) { throw ('refused address (not a GitHub download address): ' + $url) }
      $p = @{ Uri = $url; UseBasicParsing = $true; UserAgent = $UserAgent; Headers = @{ Accept = $accept };
              MaximumRedirection = 0; TimeoutSec = 300; ErrorAction = 'SilentlyContinue'; ErrorVariable = 'webErr' }
      if ($PSVersionTable.PSVersion.Major -ge 7) { $p['SkipHttpErrorCheck'] = $true }   # PowerShell 7: return 3xx/4xx
      # Windows PowerShell 5.1: a 3xx comes back as the response plus a non-terminating error (SilentlyContinue);
      # a 4xx/5xx or no connection is a terminating error (catch)
      $webErr = $null
      $r = $null
      $err = $null
      try { $r = Invoke-WebRequest @p } catch { $err = $_ }
      if (-not $err -and $webErr) { $err = $webErr[0] }
      $code = 0
      if ($r) { $code = [int]$r.StatusCode }
      elseif ($err -and $err.Exception.Response) {
        try { $code = [int]$err.Exception.Response.StatusCode } catch { $code = 0 }
      }
      if ($code -eq 0) {
        $why = 'no answer'
        if ($err) { $why = $err.Exception.Message }
        throw ('could not reach ' + ([Uri]$url).Host + ' (' + $label + '): ' + $why)
      }
      if (@(301, 302, 303, 307, 308) -contains $code) {
        $loc = ''
        if ($r) { $loc = [string](@($r.Headers['Location'])[0]) }
        if (-not $loc) { throw ('redirect without an address (' + $label + ')') }
        $url = (New-Object System.Uri -ArgumentList ([Uri]$url), $loc).AbsoluteUri
        continue
      }
      if ($code -ne 200) { throw (Get-HttpMessage $code $label) }
      $bytes = $r.RawContentStream.ToArray()
      if ($bytes.Length -gt $limit) { throw ($label + ' is larger than expected') }
      return ,$bytes
    }
    throw ('too many redirects (' + $label + ')')
  }

  function Find-Sum([string]$text, [string]$name) {
    # SHA256SUMS lines: "<sha256> *<file>" or "<sha256>  <file>" (as installer\updater.py reads them)
    $want = $null
    foreach ($line in ($text -split "`r?`n")) {
      $m = [regex]::Match($line, '^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$')
      if ($m.Success -and $m.Groups[2].Value -ceq $name) { $want = $m.Groups[1].Value.ToLowerInvariant() }
    }
    return $want
  }

  function Get-VersionKey([string]$v) {
    # "v0.1.1" and "0.1.1" match, so do "0.2" and "0.2.0"
    $s = ([string]$v).Trim()
    if ($s.StartsWith('v') -or $s.StartsWith('V')) { $s = $s.Substring(1) }
    $s = ($s -split '[-+]', 2)[0]
    if ($s -notmatch '^[0-9]+(\.[0-9]+){0,3}$') { throw ('unexpected version text: ' + $v) }
    while ($s -match '\.0$') { $s = $s.Substring(0, $s.Length - 2) }
    return $s
  }

  function Expand-Safely([string]$zipPath, [string]$to) {
    # like installer\updater.py: refuse absolute paths, "..", drive letters, ":" and links before writing anything
    try { Add-Type -AssemblyName System.IO.Compression } catch { }
    try { Add-Type -AssemblyName System.IO.Compression.FileSystem } catch { }
    [void][IO.Directory]::CreateDirectory($to)
    $root = [IO.Path]::GetFullPath($to).TrimEnd('\') + '\'
    $zip = [IO.Compression.ZipFile]::OpenRead($zipPath)
    try {
      $entries = @($zip.Entries)
      if ($entries.Count -gt $MaxEntries) { throw 'the zip has too many entries' }
      [long]$total = 0
      foreach ($e in $entries) {
        $n = $e.FullName.Replace('\', '/')
        if (-not $n -or $n.StartsWith('/') -or $n.Contains(':') -or $n.Contains([string][char]0) -or (@($n.Split('/')) -contains '..')) {
          throw ('unsafe path in the zip: ' + $e.FullName)
        }
        $attr = 0
        if ($e.PSObject.Properties['ExternalAttributes']) { $attr = [int]$e.ExternalAttributes }
        if ((($attr -shr 16) -band 0xF000) -eq 0xA000) { throw ('link in the zip: ' + $e.FullName) }
        $total += $e.Length
      }
      if ($total -gt $MaxUnzipped) { throw 'the zip unpacks larger than expected' }
      foreach ($e in $entries) {
        $n = $e.FullName.Replace('\', '/')
        $target = [IO.Path]::GetFullPath([IO.Path]::Combine($to, $n.Replace('/', '\')))
        if (-not ($target + '\').StartsWith($root, [StringComparison]::OrdinalIgnoreCase)) { throw ('unsafe path in the zip: ' + $e.FullName) }
        if ($n.EndsWith('/')) { [void][IO.Directory]::CreateDirectory($target); continue }
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
        [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $target, $false)
      }
    } finally { $zip.Dispose() }
    # the package may sit in one top folder ("Voice-call-0.2.0\...")
    if (Test-Path -LiteralPath (Join-Path $to 'VERSION') -PathType Leaf) { return $to }
    $tops = @(Get-ChildItem -LiteralPath $to -Force)
    if ($tops.Count -eq 1 -and $tops[0].PSIsContainer -and (Test-Path -LiteralPath (Join-Path $tops[0].FullName 'VERSION') -PathType Leaf)) {
      return $tops[0].FullName
    }
    throw 'the zip holds no VERSION file - not a Voice-call package'
  }

  function Get-Dest {
    $d = [string]$env:VOICE_CALL_GET_DEST
    if (-not $d) {
      $h = [Environment]::GetFolderPath('UserProfile')
      if (-not $h) { $h = [string]$env:USERPROFILE }
      if (-not $h) { throw 'no user profile folder; set VOICE_CALL_GET_DEST to the folder to install into' }
      $d = Join-Path $h 'Voice-call'
    }
    return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($d)
  }

  function Test-Occupied([string]$path) {
    if (Test-Path -LiteralPath $path -PathType Leaf) { return $true }
    if (Test-Path -LiteralPath $path -PathType Container) {
      return ($null -ne (Get-ChildItem -LiteralPath $path -Force | Select-Object -First 1))
    }
    return $false
  }

  function Write-AlreadyThere([string]$path) {
    Write-Host ('  ' + $path + ' already exists and is not empty: Voice-call seems to be there already. Nothing was changed.') -ForegroundColor Yellow
    Say ('To update it, run update.cmd in that folder (to finish or repair an installation: install.cmd there).')
    Say ('To install into another folder, set VOICE_CALL_GET_DEST to a new or empty folder and run this again.')
  }

  function Copy-Package([string]$from, [string]$to) {
    $created = $false
    if (-not (Test-Path -LiteralPath $to)) { [void][IO.Directory]::CreateDirectory($to); $created = $true }
    try {
      foreach ($item in @(Get-ChildItem -LiteralPath $from -Force)) {
        Copy-Item -LiteralPath $item.FullName -Destination $to -Recurse -Force
      }
    } catch {
      # take back what was copied: the folder was new or empty before
      if ($created) { Remove-Item -LiteralPath $to -Recurse -Force -ErrorAction SilentlyContinue }
      else { Get-ChildItem -LiteralPath $to -Force -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue }
      throw
    }
  }

  function Start-Installer([string]$dir) {
    # what install.cmd does (powershell -NoProfile -ExecutionPolicy Bypass -File install.ps1), in this console window.
    # Start-Process -NoNewWindow keeps the installer's questions on this console; WaitForExit waits for the installer
    # only (not for the phone bridge it may start).
    $ps = $null
    $c = Get-Command powershell.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($c) { $ps = $c.Path }
    if (-not $ps) { $ps = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe' }
    $installer = Join-Path $dir 'install.ps1'
    Write-Host ''
    Write-Host ('Starting the installer: ' + $installer) -ForegroundColor Cyan
    $proc = Start-Process -FilePath $ps -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $installer + '"')) -NoNewWindow -PassThru
    $null = $proc.Handle   # keeps the exit code readable after the process ends
    $proc.WaitForExit()
    $rc = [int]$proc.ExitCode
    Write-Host ''
    if ($rc -eq 0) {
      Say ('Voice-call lives in ' + $dir + ' - keep the folder there. update.cmd in it updates, uninstall.cmd removes.')
    } else {
      Write-Host ('  The installer stopped (exit code ' + $rc + '). The files stay in ' + $dir + '; after fixing the problem, run install.cmd in that folder.') -ForegroundColor Yellow
    }
    return $rc
  }

  function Invoke-Get {
    try {
      [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch { }
    $noInstall = ([string]$env:VOICE_CALL_GET_NO_INSTALL) -and ([string]$env:VOICE_CALL_GET_NO_INSTALL -ne '0')
    $dest = Get-Dest
    Say ('install folder: ' + $dest)
    if (Test-Occupied $dest) { Write-AlreadyThere $dest; return 2 }

    $tmp = Join-Path ([IO.Path]::GetTempPath()) ('voice-call-get-' + [guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($tmp)
    try {
      $relUrl = $ApiBase + '/repos/' + $Repo + '/releases/latest'
      Say ('asking GitHub for the latest release: ' + $relUrl)
      $json = [Text.Encoding]::UTF8.GetString((Get-Bytes $relUrl 'application/vnd.github+json' $MaxJson 'releases/latest'))
      $rel = $json | ConvertFrom-Json
      if (-not $rel -or -not $rel.tag_name) { throw 'GitHub did not answer with a release' }
      # the same choice as installer\updater.py: exactly one .zip (several -> the one named voice-call*), and SHA256SUMS
      $assets = @($rel.assets | Where-Object { $_ -and $_.name -and $_.browser_download_url })
      $zips = @($assets | Where-Object { ([string]$_.name).ToLowerInvariant().EndsWith('.zip') })
      if ($zips.Count -gt 1) {
        $vc = @($zips | Where-Object { ([string]$_.name).ToLowerInvariant().StartsWith('voice-call') })
        if ($vc.Count -gt 0) { $zips = $vc }
      }
      if ($zips.Count -ne 1) { throw 'the release does not have exactly one zip file' }
      $sums = @($assets | Where-Object { @('SHA256SUMS', 'SHA256SUMS.txt') -ccontains [string]$_.name })
      if ($sums.Count -lt 1) { throw 'the release has no SHA256SUMS file' }
      $zipName = [string]$zips[0].name
      Say ('latest release: ' + $rel.tag_name + ' (' + $zipName + ')')

      $sumText = [Text.Encoding]::UTF8.GetString((Get-Bytes ([string]$sums[0].browser_download_url) 'application/octet-stream' $MaxJson 'SHA256SUMS'))
      $want = Find-Sum $sumText $zipName
      if (-not $want) { throw ('SHA256SUMS has no line for ' + $zipName) }
      $zipBytes = Get-Bytes ([string]$zips[0].browser_download_url) 'application/octet-stream' $MaxZip $zipName
      $zipPath = Join-Path $tmp 'release.zip'
      [IO.File]::WriteAllBytes($zipPath, $zipBytes)
      $got = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash.ToLowerInvariant()
      if ($got -ne $want) { throw ('SHA-256 mismatch: the zip is ' + $got + ', SHA256SUMS says ' + $want + '. The download is damaged or not the published file.') }
      Say ('SHA-256 verified: ' + $got)

      $pkg = Expand-Safely $zipPath (Join-Path $tmp 'x')
      $inner = [IO.File]::ReadAllText((Join-Path $pkg 'VERSION'))
      if ((Get-VersionKey $inner) -ne (Get-VersionKey ([string]$rel.tag_name))) {
        throw ('the release is ' + $rel.tag_name + ' but its VERSION file says ' + $inner.Trim())
      }
      if (Test-Occupied $dest) { Write-AlreadyThere $dest; return 2 }   # appeared while downloading
      Copy-Package $pkg $dest
      Say ('unpacked into: ' + $dest)
    } finally {
      Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }
    if ($noInstall) {
      Say ('The installer was not started (VOICE_CALL_GET_NO_INSTALL is set). To install: run install.cmd in ' + $dest)
      return 0
    }
    return (Start-Installer $dest)
  }

  Write-Host 'Voice-call one-line install' -ForegroundColor Green
  $ApiBase = Resolve-ApiBase
  $TestMode = ($ApiBase -ne $GitHubApi)
  $code = 1
  try { $code = [int](Invoke-Get) }
  catch {
    Write-Host ('  Voice-call was not installed: ' + $_.Exception.Message) -ForegroundColor Red
    $code = 1
  }
  $global:LASTEXITCODE = $code
  # run as a file (powershell -File get.ps1): end with the exit code. Under "irm ... | iex" exit would close the
  # PowerShell window, so the result is left in $LASTEXITCODE instead.
  if ($PSCommandPath) { exit $code }
}
