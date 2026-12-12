# OpenPresence v0.9.0 — verification record

## Fresh verification
- `python -m pytest -q`: 87 passed in 11.35s (before version-only and documentation changes; final rerun below).
- `node --test tests/*.test.js`: 14 passed, zero failures.
- `node --check` on all `web/*.js` and `avatar/*.js`: passed.
- `PYTHONPATH=. python tests/offline_ui.py`: passed (real eSpeak WAV/timeline with isolated Chromium; observed timed mouth poses; model/meeting fixtures).
- `PYTHONPATH=. python tests/profile_ui.py`: passed (actual FastAPI/SQLite, encrypted browser download, file restore, policy, erase, scope, ordinary chat/knowledge flows, narrow viewport).
- `PYTHONPATH=. python tests/aster_ui.py`: passed (actual bundled mesh and facial morph pixels).
- `PYTHONPATH=. python tests/voice_ui.py`: passed (real browser synthetic microphone, STT/LLM fixture, playback).
- `PYTHONPATH=. python tests/delegation_ui.py`: passed (actual API and browser, controlled meeting fixture).
- `PYTHONPATH=. python tests/presence_ui.py`: passed (real BroadcastChannel and waveform animation).
- `PYTHONPATH=. python tests/camera_ui.py`: passed (real avatar compositor and authenticated bytes to controlled camera sink).

## Changes and decisions
Backup crypto uses installed cryptography 46.0.4; authenticated password-derived AES-GCM, randomized salt/nonce, schema validation and 32 MiB maximum. Restore always creates a new agent. Retention defaults to manual deletion, with 7/30/90-day choices, enforced on library access. Existing SQLite remains unencrypted, and no forensic deletion is promised. Backup and erase UI block while the owner has an active conversation or unresolved meeting departure. Password not stored in configuration. Launcher fingerprints core requirements and repairs missing modules; existing users need to install the added dependency. No new autonomous meeting behavior.

Local eSpeak ABI was checked against the public header. Actual worker output was 22,050 Hz WAV with timestamped phoneme events; playback used the generated timestamps rather than guessed text. Six coarse mouth shapes, browser bounds and fallback, shared visual pose only (no text). Linux eSpeak timing tested; Windows SAPI, Kokoro and frozen builds remain on amplitude fallback. Imported VRM mapping and live camera driver remain unverified.

## Remaining blockers
Rechecked installed runtimes: no Ollama, Docker, NVIDIA CLI, FastMCP, faster-whisper, Kokoro, pywebview, pyvirtualcam or SQLCipher. Previous registry, direct-download and offline-cache attempts were documented in earlier checkpoints; no new network installation was attempted for these unchanged prerequisites. The tested alternative for lip-sync is the installed eSpeak shared library, and the alternative for portable data protection is the installed cryptography library; neither proves Windows hardware or database encryption. Use the local target machine for real provider/GPU/voice/VRM/camera verification, clean installation, native UI and actual meeting admission/departure. No public push or remote CI. The user-requested direct bot camera, full-duplex voice, premium humanoid avatars, native tray/hotkeys, full live database encryption, and broad agent coordination remain unfinished.

Final rerun after version/documentation changes: 87 Python tests passed (11.84s), 14 JavaScript tests passed, git diff --check clean, fresh subprocess HTTP health and current UI serving passed.
