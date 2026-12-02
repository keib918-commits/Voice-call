# Update

English | [한국어](../ko/update.md) · [Back to the README](../../README.md)

Voice-call never checks for new versions by itself. Only when you run the update command does it ask GitHub for the latest version (what is sent is described in [SECURITY.md](../../SECURITY.md)).

## Before you start

`update_source.json` in the install folder must name the GitHub repository the new versions come from, as `"repo": "owner/repository-name"`. If the package you received already has it filled in, leave it as it is. While it still says `"OWNER/NAME"`, the update command only says that no update source is set, and does nothing. The installed version is in the `VERSION` file.

## Steps

1. Close Claude Code (VS Code too), the call window and the phone bridge. If any of them is still running, the update command does not start and tells you what is running. (To stop a bridge that was started automatically, end pythonw.exe in Task Manager > Details, or run the update right after restarting the PC.)
2. Double-click `update.cmd` in the install folder. (PowerShell: `powershell -NoProfile -ExecutionPolicy Bypass -File .\update.ps1`. macOS and Linux: `sh update.sh`; see [macOS and Linux](macos-linux.md).)
3. It shows the installed version, the latest version and the release notes written by the publisher. Read them, and press `y` to update. If you already have the latest version, it says so and stops.
4. The update command downloads the release's zip file and its `SHA256SUMS` file, and checks with SHA-256 that the zip has not been altered or damaged. If the values differ, or one of the two files is missing, it stops without changing anything.
5. It first copies the current versions of the files it will replace into `data\backup\<old version>\`, then replaces only the package's own files: the `app`, `skills`, `installer`, `tests` and `docs` folders; the install, uninstall and update scripts; the one-line install scripts `get.ps1` and `get.sh`; the requirements files; the example files; `VERSION` and `.gitignore`; and `README.md`, `README_KO.md`, `LICENSE.md`, `SECURITY.md`, `THIRD_PARTY.md`, `CHANGELOG.md` and `CHECKLIST.md`. Old files inside those five folders that are no longer in the new version are removed (they are kept in the backup too). `settings.json`, `bridge_projects.json`, `update_source.json` and the `data` folder are never touched. An update started from version 0.1.1 or older is done by the old update command, which does not bring `README.md` and the `docs` folder; to get them, take them from the release zip.
6. It asks whether to run the installer again. The new version may need different packages, so yes is recommended (your settings and records are kept).
7. Open Claude Code again. If you use phone calls, restart the phone bridge too and reload the page on the phone.

## If something fails, and going back

If any step fails, the installation stays as it was before the update, and the screen says what failed. To go back after an update, copy the files in `data\backup\<old version>\` into the same places in the install folder.

## Updating by hand (when the update command cannot be used)

Download the new version's zip file and `SHA256SUMS`, and check in PowerShell that the value printed by `Get-FileHash <zip file> -Algorithm SHA256` matches the value in `SHA256SUMS`. Close Claude Code, the call window and the phone bridge, unpack the zip over the same folder, and run `install.cmd` again. Your settings (`settings.json`, `bridge_projects.json`) and call records (the `data` folder) are not part of the release files, so they are not overwritten. The phone page also comes from the files on your PC, so after unpacking the new version over the old one, reload the page on the phone to see the changes.
