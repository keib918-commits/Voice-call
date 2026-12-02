# Uninstall

English | [한국어](../ko/uninstall.md) · [Back to the README](../../README.md)

## Steps

1. Close every open Claude Code window (VS Code too) and the call window.
2. Double-click `uninstall.cmd` in the install folder. It asks about each item before removing it: stopping the phone bridge, removing the Claude Code registration, removing the call skill (only if this installation put it there), the automatic-start shortcut, `.venv`, the downloaded speech recognition models, the call records (`data`) and the settings files. Whatever you answer no to is kept. Call records cannot be recovered once removed.
3. If you used phone calls, run `tailscale serve --https=8443 off` in PowerShell.
4. Finally, delete the install folder.

## macOS and Linux

Run `sh uninstall.sh` in the folder; it asks about the same items one by one, except the automatic-start shortcut. If you registered a service that starts the phone bridge at sign-in (systemd on Linux, launchd on macOS), the uninstaller does not remove it; it only shows the commands that do. Run those commands before deleting the folder. If you used phone calls, run `tailscale serve --https=8443 off` in a terminal.
