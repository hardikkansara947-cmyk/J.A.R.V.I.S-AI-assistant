J.A.R.V.I.S — PLASMA EDITION (PC UI)

This is the current J.A.R.V.I.S build plasma-interface replacement. It uses the original
previous plasma interface animation as its visual foundation,
renamed for current J.A.R.V.I.S build. It does NOT replace your existing previous build file.

INSTALL:
1. Keep this file in your existing folder:
   ~/jarvis/jarvis_core/
2. Make sure that folder still contains the current J.A.R.V.I.S build versions of:
   jarvis_bridge.py
   jarvis_startup.py
3. Keep your existing ~/jarvis/voice_jarvis.py, ~/jarvis/tools/,
   ~/jarvis/voices/, .venv and llama.cpp files unchanged.
4. Activate your existing environment:
   source ~/jarvis/.venv/bin/activate
5. From the current J.A.R.V.I.S build folder, launch:
   PYTHONPATH=/home/hardik/jarvis python jarvis_plasma.py

CONTROLS:
SPACE = listen
ENTER = send typed command
F11 = toggle fullscreen
ESC = quit
1/2/3/4 = preview standby/listening/thinking/speaking states

NOTES:
- This restores the animated plasma particle sphere as the centrepiece.
- The old flat jarvis_dashboard.py is left untouched.
- The PC-to-phone link and Circle-to-Search feature are not part of this
  UI replacement; those should be added after the PC plasma build is tested.
- If startup fails, copy the complete terminal error. Do not overwrite previous build.
