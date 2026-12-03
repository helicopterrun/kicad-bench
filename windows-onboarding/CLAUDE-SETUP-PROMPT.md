# Let Claude set you up

If you'd rather have Claude do the setup than follow the README yourself, do this once.

1. Install **Claude Desktop** from https://claude.ai/download and sign in.
2. Open the **Code** tab. When it asks for a folder, pick your home folder
   (`C:\Users\<you>`).
3. Copy everything in the box below, paste it into the chat, and send it.

Claude does the typing. You'll still need to click **Yes** on a few Windows permission
pop-ups, open KiCad a couple of times, and answer a few questions. Plan on about
30–45 minutes, mostly waiting for downloads.

When it's done, start any later Claude session **in your board's folder** and just ask
for what you want. The `kicad-coach` skill the setup installs tells Claude how to help
you.

---

```text
I'm setting up our KiCad PCB-design toolchain on this Windows computer, and I'm new to
KiCad. Please do the setup for me, explain each step in plain words, and stop whenever
you need me to click or decide something. Do one step at a time, and tell me what you
are about to do before you run anything that installs software.

The toolchain's setup script and docs are in the public repo
https://github.com/helicopterrun/kicad-bench, in the folder windows-onboarding/.
Read windows-onboarding/README.md, windows-onboarding/FIRST-HOUR.md and
windows-onboarding/CAPABILITIES.md from GitHub first, so you know what the pieces are
and what they can and can't do.

Step 1. Check the basics: this is Windows 10 or 11, and `winget` works. If winget is
missing, tell me to install "App Installer" from the Microsoft Store, and wait.

Step 2. Download and run the setup script. Use these exact commands, because the script
must run in Windows PowerShell with -NonInteractive (it would otherwise wait for typed
answers you can't give):

  irm https://raw.githubusercontent.com/helicopterrun/kicad-bench/main/windows-onboarding/bootstrap.ps1 -OutFile $env:TEMP\kb-bootstrap.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File $env:TEMP\kb-bootstrap.ps1 -NonInteractive

The second command can take 20+ minutes (KiCad is a big download), so run it in the
background and check on it. Before you start it, tell me that Windows will show
"Do you want to allow this app to make changes" pop-ups and that I should click Yes.
If the script prints [X] or a red error, stop and show me the lines around it.
Warnings ([!]) about things not being on PATH "in this window" are expected.

Step 3. Your shell won't see the new programs yet, because PATH changed after it
started. At the start of EVERY command from now on, refresh it:

  $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User'); $env:PYTHONUTF8 = '1'

Step 4. Ask me to open KiCad once from the Start menu and close it again (that creates
its settings). Wait for me. Then run `kp register-house`, `kb doctor` and `kp doctor`,
and tell me in plain words whether everything is OK. If something has a red ✗, use the
troubleshooting tables in the two docs to fix it.

Step 5. My details. If `git config --global user.email` prints nothing, ask me for the
name and email to put on my commits and set both with `git config --global` (saving a
release fails without them). Then the title block (optional): ask me for my company
name, and whether I have a drawing-sheet file (.kicad_wks). Explain that KiCad sets
these per project under File > Page Settings, and that I'll do it when I make a board.

Step 6. Shared design blocks. Walk me through registering
%USERPROFILE%\kicad-stack\kicad-design-blocks\lvds-driver-v1.kicad_blocks in KiCad
(Preferences > Manage Design Block Libraries > Global Libraries > folder icon). One
click at a time; wait for me to say done.

Step 7. My first board. Ask what I want to call it (suggest "my-first-board"). Have me
create it in KiCad with File > New Project, saved inside %USERPROFILE%\kicad-stack\.
Then run `kb init . --in-repo` and `kb audit` in that folder, and explain the result.
A new, empty board can show a few findings; tell me which ones matter.

Step 8. Finish. Tell me in a short list what is installed, the main things I can do
now and the ones that need extra setup (from CAPABILITIES.md), what the Cockpit dashboard
is (`kp cockpit --host 127.0.0.1`, then http://127.0.0.1:8765), and that next time I
should start Claude in my board's folder and just ask. Also mention I can re-run the
setup script any time to update everything.

Don't change any .kicad_sch or .kicad_pcb file during setup. If you get stuck on
something twice, stop and tell me what to send to the person who set this toolchain up.
```
