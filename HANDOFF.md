# Verified checkpoint — OpenPresence 0.3.0

## State
Source is self-contained in this folder except for package/model/runtime dependencies. No public repository or external deployment was created. Preserve the existing implementation; don't regenerate the app from scratch.

## Verified in the current Linux environment
- `python -m pytest -q`: 30 passing tests. Covers loopback/origin controls, session token, real OS-generated RIFF/WAV, local HTTP streaming fixtures for Ollama and compatible providers, endpoint validation, meeting link allowlist, consent, explicit cloud transcript approval, mocked MCP lifecycle and errors, diagnostics, original SVG parsing and structural checks on the VRM binary.
- Real local HTTP server smoke: index, session, Aster asset delivery and meeting status passed.
- `node --check web/app.js`, `node --check avatar/vrm.js`: passed.
- `PYTHONPATH=. python tests/offline_ui.py`: passed. Actual Chromium rendering with in-memory fixtures, actual synthesized WAV playback, audio-reactive mouth motion, stop, avatar switching, streaming fixture response, mocked meeting join/draft/speak/read/leave, and no horizontal overflow on narrow viewport. The fixture isolates the UI from localhost navigation restrictions; it is not a test of actual model inference or a live provider.
- `scripts/create_avatar.py`: generates Aster (310,408 bytes, 39 nodes, 20 meshes, seven expression presets). Structural tests pass; no claim that a VRM runtime has rendered it.

## Blockers and attempts
1. Missing Three.js/VRM dependencies: offline npm install failed ENOTCACHED, npm registry lookup failed EAI_AGAIN, direct GitHub retrieval failed DNS resolution. Workaround: original dependency-free vector avatars and locally generated VRM binary. Remaining Codex/local task: `npm install --ignore-scripts && npm run vendor`, import Aster, test arbitrary trusted VRMs, validate using an official VRM/glTF validator, test WebGL resource cleanup and facial animation. Fix model/exporter if validator or renderer reports errors.
2. Live meeting engine: FastMCP missing, Python package download failed (no distribution available in this environment), Docker executable not installed, direct upstream code download failed DNS. Alternative paths tested: inspect upstream published documentation, validate adapter against controlled async client, run UI against fixture. Remaining local task: install optional meeting package, launch Docker image, inspect actual MCP schema/results and correct adapter as needed, then join/leave authorized test calls for all three providers. Confirm bot identity, admission, transcript format, speech, cancellation, failure handling. The adapter's `join_meeting` signature and header are assumptions based on upstream examples, not a verified contract. A tool success response must not substitute for checking actual meeting admission. Try supported native SDK or another provider-specific adapter if upstream cannot connect; do not bypass host restrictions. Animated camera video is a separate task; upstream lists camera capability on roadmap.
3. Actual GPU inference/STT: no Ollama executable, no NVIDIA device utility, no faster-whisper package. Direct dependency download unavailable. Alternatives: real local HTTP model fixtures, real OS speech engine, CPU-independent UI tests. Remaining local task: pull a small model, verify real GPU inference, install/test local STT with consented recording, measure latency, VRAM, CPU load, OOM recovery. No fabricated metrics.
4. Windows release: no Windows runtime or PyInstaller; Windows builds cannot be certified from this Linux environment. Alternatives: verified Python web app on Linux, double-click Windows source launcher, optional portable Windows build recipe. Local task: run launch scripts on clean Windows, build PyInstaller portable folder, verify assets and optional features, consider native shell and signed installer. Do not call this a prebuilt installer.
5. Browser localhost test: direct navigation hit administrator policy. Alternative isolated `about:blank` fixture test passed; static syntax and HTTP backend tests also passed. Remaining local task: run `tests/browser_smoke.py` against real server on Windows/Linux with permitted localhost access. No admin controls were changed.

## Next development (not blocked, not claimed done)
- Persistent multi-agent profiles, RAG and local memory, permissions and knowledge scoping.
- True low-latency conversational pipeline (streaming STT/TTS, barge-in) and better neural voice; current OS voice is utterance-based and microphone is push-to-talk.
- Accurate viseme timing and improved gesture blending, native desktop companion overlay, premium accessibility/UI iteration.
- On-demand meeting assistant with approved automatic response policy, safe tool integrations, multi-agent floor control, meeting recording and retention policy. Current join/draft/speak is user-controlled only.
- Native meeting video adapter, provider compatibility matrix, packaged cross-platform installer, dependency lockfiles and release pipeline.

## Continue efficiently
Read AGENTS.md and this file first. Prioritize real local tests, fix the first failing gate, then move to next milestone. Never label mocked results as live. Update the acceptance checklist and exact commands after each checkpoint. Do not create a new repository unless asked.
