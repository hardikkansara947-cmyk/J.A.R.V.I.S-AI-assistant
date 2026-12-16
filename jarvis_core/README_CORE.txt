# J.A.R.V.I.S — first integrated build

## Included
- `jarvis_dashboard.py`: flat, dark Iron-Man-inspired desktop dashboard (no hologram/orb).
- `jarvis_bridge.py`: preserves existing `voice_jarvis` processing and emoji-safe Piper speech.
- `jarvis_startup.py`: preserves Qwen/Whisper/Piper/PC action startup and changes llama.cpp defaults to the previously tested `-ngl 20 -c 4096`. Override using `JARVIS_GPU_LAYERS` and `JARVIS_CONTEXT`.
- `jarvis_link_server.py`: same-Wi-Fi pairing prototype. Phone can pair with a temporary PIN and send text commands to the existing JARVIS pipeline. It exposes no arbitrary shell endpoint.

## Install into your existing project
1. Back up the current three files.
2. Copy these four `.py` files into the existing JARVIS project directory, replacing the matching files.
3. Keep your existing `voice_jarvis.py`, `tools/`, `.venv/`, `voices/`, and llama.cpp installation unchanged.
4. Activate your existing virtual environment and run:
   `python3 jarvis_dashboard.py`

## Important current limitations
- This is the PC-side current J.A.R.V.I.S build integration milestone, not a finished Android APK.
- The Link prototype uses HTTP on the local network with a temporary pairing PIN and bearer token. It is intended only for a trusted private Wi-Fi network; do not port-forward it or use it on public Wi-Fi. TLS/certificate pinning and device revocation UI are required before treating it as production-secure.
- Android client must call `/pair` with `{"pin":"..."};` then call `/command` with `{"command":"..."}` and `Authorization: Bearer <token>`.
- Android screen selection / Circle-to-Search-like capture is not implemented in this PC build. It requires a native Android companion using user-approved screen capture and accessibility/media projection APIs, plus Google search integration.
- Existing Android auto-connect via `tools.android_wifi` is no longer auto-started by this build; the new local Link server is the intended replacement.
- Google Lens private APIs are not assumed. Visual search should use supported Google Search/Lens entry points.
- Test the PC core before connecting a phone. The user's local file paths and installed dependencies are machine-specific.
