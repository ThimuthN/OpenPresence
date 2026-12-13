# OpenPresence v0.6 verification

## Executed in the Linux development environment

- `python -m pytest -q`: 61 passed.
- `node --test tests/speech_segments.test.js tests/voice_turn.test.js tests/presentation.test.js`: 12 passed.
- `node --check web/app.js`, `web/presence.js`, `web/aster.js`, `avatar/vrm.js`: passed.
- `git diff --check`: passed.
- Both GitHub Actions workflow YAML files parsed successfully. This does not establish that their remote jobs pass.
- `PYTHONPATH=. python tests/offline_ui.py`: Chromium interface, character switching, text chat, consent, draft/speak/transcript/local-assist/leave and narrow viewport; controlled model and meeting fixtures.
- `PYTHONPATH=. python tests/profile_ui.py`: Chromium via actual FastAPI/SQLite bridge; profiles, isolation, document retrieval and citations, save/restore/delete chat, light theme and narrow viewport; deterministic model fixture.
- `PYTHONPATH=. python tests/aster_ui.py`: real bundled mesh, facial morph changed pixels and disposal removed canvas.
- `PYTHONPATH=. python tests/voice_ui.py`: real Chromium MediaRecorder with synthetic audio input, detected speech and silence, deterministic STT and LLM responses, early ordered playback of real system WAV, microphone release between turns, stop and remote-mode refusal.
- `PYTHONPATH=. python tests/delegation_ui.py`: actual Chromium/FastAPI review-only pairing, transcript scope and revocation; controlled meeting engine.
- `PYTHONPATH=. python tests/presence_ui.py`: actual Chromium BroadcastChannel between same-origin document and iframe, real waveform mouth movement, centered framing and disconnect timeout; window.open intercepted for isolated rendering.
- Real `python run.py --no-browser --port 18765` HTTP process: `/health` available without secrets, unauthorized owner bootstrap rejected (403), authorized bootstrap returned v0.6.0 and all nine tested app/presentation assets returned HTTP 200. Test process terminated.

## Failure reproduced and fixed

Leaving during an active speech command could strand its request future and temporarily mark the session connected while departure was underway. The first regression run timed out, exposing the stranded future. The cancellation branch now resolves the active future with an error, preserves disconnecting state, and drains queued commands. The dedicated regression and complete Python suite passed afterward.

## Explicitly not verified

Actual microphone and noisy-room performance, real STT/LLM/GPU/Kokoro inference, full duplex/barge-in, natural phoneme/viseme accuracy, external VRM rendering, direct browser navigation to the real localhost service in this restricted environment, native WebView and standalone window sharing, live provider admission/audio/transcripts/speech/departure, FastMCP stdio client handshake, OBS/virtual camera or direct animated meeting-bot camera, Windows portable/installer/signing/uninstall, GitHub Actions remote runs. No Windows EXE, upstream model weights, or external asset/skill bundles included. The source, original assets, and build instructions are included.

The release remains a developer preview. See HANDOFF.md, ACCEPTANCE.md, SECURITY.md and docs/SKILLS.md for specific continuation work.
