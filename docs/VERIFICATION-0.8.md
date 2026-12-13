# OpenPresence v0.8.0 — verification record

## Fresh verification
- `python -m pytest -q`: 80 passed in 8.73s.
- `node --test tests/*.test.js`: 12 passed, zero failures.
- `node --check` on every `web/*.js` and `avatar/*.js`: passed.
- `PYTHONPATH=. python tests/offline_ui.py`: passed (isolated Chromium and controlled API).
- `PYTHONPATH=. python tests/profile_ui.py`: passed (real FastAPI/SQLite bridge; profile, knowledge, conversation and responsive regression).
- `PYTHONPATH=. python tests/aster_ui.py`: passed (bundled 3D geometry, changed morph pixels, disposal).
- `PYTHONPATH=. python tests/voice_ui.py`: passed (Chromium recording, synthetic audio, fixture STT/LLM, playback and Stop).
- `PYTHONPATH=. python tests/delegation_ui.py`: passed (real Chromium and API, fixture meeting engine).
- `PYTHONPATH=. python tests/presence_ui.py`: passed (real BroadcastChannel, waveform mouth movement, disconnect timeout).
- `PYTHONPATH=. python tests/camera_ui.py`: passed (real Chromium avatar compositor, authenticated API transport, fixture virtual device, stop/closure).
- Combined browser test command reached execution timeout during delegation; delegation, presence and camera were rerun separately with exit code 0. No live meeting or real camera tests are implied.
- `git diff --check`: passed.

## New implementation
Persistent SQLite document vector cache, agent/passage/model revision isolation, bounded 128-passage search, transient fallback if model digest unavailable, invalidation and deletion including concurrent clear. Verified using deterministic local HTTP embeddings. Real semantic quality, VRAM and latency unmeasured. SQLite remains unencrypted; secure_delete is not forensic deletion.

Explicitly approved model pulls through local Ollama, three allowed models, bounded progress stream and required completion event, no shell invocation. Controlled HTTP fixture tests; actual daemon and model downloads unavailable. Stopping UI tracking does not guarantee daemon cancellation.

Experimental user-side virtual webcam: bundled SVG or Aster mesh, 640x360 RGB frames, nominal 10 fps, separate camera session token and stale-frame cleanup. Actual browser compositor test checks central avatar pixels, mouth morph, Aster rendering, actual byte transport and global Stop. Inspected screenshot shows Nova on a neutral background with name and AI label. Physical camera sink is a test fixture, not an OS camera. No microphone/screen/chat capture, no audio routing, no imported VRM or direct Joinly bot camera. Optional setup option 9 installs runtime dependencies; compatible OS driver separately required. Stop failure explicitly warns rather than promising closure. CI adds the camera browser test and asset packaging check; remote CI not run.

## Blockers and target machine verification
No Ollama, NVIDIA CLI, Docker or Inno compiler on this environment. No pyvirtualcam package or `/dev/video*` device; pip cache disabled/unavailable, registry DNS resolution failed. Prior direct network/registry and cached optional dependencies also unavailable. Alternative: real browser compositor + controlled camera sink, local HTTP inference/pull/embedding fixtures and bundled renderer. On Windows with explicit consent, install compatible virtual-camera driver separately and run setup option 9; test actual camera in a private meeting, then global Stop, driver closure and recovery. Do not run two producers on the same device. Test actual Ollama pulls and semantic queries; run Windows portable/installer workflow, verify microphone/voice/VRM and actual authorized meetings. See ACCEPTANCE.md. Direct Joinly camera transport, full duplex, phoneme timing, premium humanoid assets, encrypted storage, tray/shortcut integration, autonomous multi-agent coordination and security audit still need work. No public push.

- Fresh subprocess HTTP startup and app/camera asset serving: passed.
