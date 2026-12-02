# Phone call setup

English | [한국어](../ko/phone-calls.md) · [Back to the README](../../README.md)

This optional feature lets you call your PC from your phone when you are out and give it work. The phone acts as the microphone and speaker, and Claude Code on your PC at home or at the office does the work. The PC must be switched on and signed in to Windows.

You need: a Tailscale account (there is a free personal plan), and the Tailscale app installed on both the PC and the phone.

## 1. Set up Tailscale

- Sign up at https://tailscale.com.
- Install Tailscale for Windows on the PC and sign in.
- Install the Tailscale app on the phone (Play Store or App Store) and sign in with the same account. Turn the connection on in the app.
- In the Tailscale admin console (https://login.tailscale.com/admin/dns), check that MagicDNS and HTTPS Certificates are on. Turn them on if they are off. (The command in step 3 may also ask you to turn them on the first time you run it.)

## 2. Start the phone bridge

- If you answered yes to automatic start during installation, it is already running (and it starts by itself at every sign-in from then on).
- If not, start it yourself in PowerShell (for an install folder of `C:\voice-call`):

  ```powershell
  & "C:\voice-call\.venv\Scripts\pythonw.exe" "C:\voice-call\app\phone_bridge.py"
  ```

  No window opens; it runs in the background. If you want automatic start later, run `install.cmd` again.
- How to start it on macOS and Linux is in [macOS and Linux](macos-linux.md).

## 3. Open the way in from the phone (once)

Run this command once in PowerShell on the PC:

```powershell
tailscale serve --bg --https=8443 http://127.0.0.1:3791
```

The command prints your address. It looks like `https://<PC name>.<your tailnet name>.ts.net:8443/`. To see the address again later, run `tailscale serve status`, or look up the PC name in the Machines list of the Tailscale admin console and the tailnet name on its DNS page. The address opens only on devices in your tailnet (see the warning below).

## 4. Choose the projects shown on the phone

Open `bridge_projects.json` in the install folder with Notepad.

- Under `projects`, write a `name` (the name shown on the screen) and a `path` (the full path of that project folder) for each project. Write every backslash in the path twice, for example `"path": "C:\\Users\\hong\\Documents\\my-project"`.
- Delete or change the two example entries. A call cannot start for a folder that does not exist.
- If your project folders are all in one place, you do not have to list them one by one. Add `"auto_projects": { "root": "C:\\Users\\hong\\Documents", "marker": "CLAUDE.md" }` to the same file, and every folder directly under that folder that contains a `CLAUDE.md` appears in the list under its folder name. A new folder shows up when you reload the page on the phone, and a deleted one disappears. To leave a folder out, add `"exclude": ["folder name"]`. Write a folder under `projects` only if you want it shown under a different name. Folders whose names start with `_` or `.` never appear by themselves.
- `models` is the list of "models that do the work" you can pick on the phone. Remove any model your plan cannot use (if you are not sure, keeping only Sonnet is fine).
- Save, then reload the page on the phone to see the change.

## 5. Open the page on the phone

- Open the address from step 3 in Chrome on the phone (Safari on an iPhone).
- The first time you tap Start call, the browser asks for microphone access. Tap "Allow".
- Add the page to the home screen and it works like an app. Android Chrome: the three dots at the top right > "Add to Home screen" (depending on the Chrome version, "Install app"). iPhone Safari: the Share button > "Add to Home Screen". The app name and the page title show the assistant's name you set (if you rename the assistant later, delete the home-screen icon and add it again to change the app name).

## 6. Calls

- Pick a project and a model and tap "Start call". The greeting plays within a few seconds; from then on, just talk.
- During the call, what both of you say and what the PC is doing appear line by line at the bottom of the screen.
- On Android phones the voice plays as media sound, so its loudness follows the phone's media volume.
- To finish, tap "Hang up" or say "end call".
- The "Call history" button at the top shows earlier calls (the records are kept only on the PC, nothing stays on the phone).

## 7. Change settings from the phone

- Tap the gear button "Settings" at the top ("설정" on the Korean page) to open the settings view. You can change three things only: the language (한국어 / English), the assistant's name and how it addresses you. The name and the form of address are 1 to 20 characters each.
- "Save" writes them into `settings.json` on the PC and reopens the page in the new language and with the new name. The voice, speech recognition and the spoken phrases follow the new language from the next call. If the wake word was the old name, it changes to the new name too.
- Saving does not work during a call (the page says "Settings cannot be changed during a call. Hang up first."). Hang up and save again.
- Voice keys (API keys) and all other settings cannot be entered or changed from the phone. Keys go only into `settings.json` on the PC ([Your own voice](voices.md)).

## What a phone call does on the PC

When a call starts, a new Claude Code conversation opens on the PC in that project folder (in the background, without a window) and does the work. Since nobody is there to press permission prompts, it runs in the permission mode `auto` (Claude Code decides for itself and goes ahead). Work that gets blocked is not done and is noted in the record. About a minute after the call ends this conversation closes by itself, and it stays in that project's conversation list.

## Good to know

- Keep the phone's screen on and the call page in front (switching to another app can stop the microphone).
- The PC must be on and signed in, with the phone bridge running.
- Nobody can press a permission prompt during a phone call, so some work gets stuck. A call cannot be moved to another project (hang up and call again).

## Warning: who can open this address

Anyone who is in your Tailscale network (tailnet) can open this address, and whoever opens it can give your PC's Claude Code work. If you share your tailnet with other people, put only your own Tailscale login e-mail in `phone_allowed_logins` in `settings.json`. Do not give the address to anyone.

## To stop using phone calls

Run this in PowerShell on the PC:

```powershell
tailscale serve --https=8443 off
```
