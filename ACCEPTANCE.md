# Acceptance gates — v0.5.0

## Verified with real code or controlled fixtures
- [x] Core loopback HTTP and local-only security checks.
- [x] Real local HTTP inference stream contracts, bounds and completion markers (test model fixtures, no real LLM).
- [x] Real OS-generated WAV and browser playback/amplitude lip-sync.
- [x] Original animated vector character picker; bundled 3D Aster CPU-rendered mesh and morph changes in Chromium.
- [x] Persistent independent agent profiles, scoped lexical retrieval and reference excerpts, explicit chat snapshot save/restore/delete, text/Markdown/PDF/DOCX preview tests.
- [x] Browser profile/knowledge/saved-chat flow through real FastAPI/SQLite bridge, deterministic model fixture.
- [x] Meeting invite/consent, source-reviewed Joinly contract, passcode/mute/chat/interruption, failed leave warning, stale draft guard, local-only opt-in addressed-question drafting; controlled meeting fixtures only.
- [x] Initial dark/light and narrow-width browser checks; syntax tests.
- [x] Optional local neural TTS contract/WAV tests (fake inference fixture); desktop host lifecycle/fallback tests (fake GUI host).

## Open release gates
- [ ] Real GPU/CPU model inference benchmark, memory/latency and OOM recovery on target hardware.
- [ ] Real local neural voice and faster-whisper; streaming STT/TTS, natural barge-in and audio-device selection.
- [ ] Full external VRM renderer, official asset validation, phoneme timing, more refined customizable human avatars, GPU/CPU benchmarks.
- [ ] Authorized live Google Meet, Zoom and Teams admission/transcript/speech/chat/mute/leave tests; supported animated camera output.
- [ ] External-agent MCP interface, least-privilege integrations, richer knowledge/semantic retrieval, memory retention, multi-agent isolation and coordination, human approvals for all tool actions.
- [ ] Actual native Windows UI, verified portable EXE, double-click installer, optional dependency/model onboarding, overlay/tray/shortcut controls, cross-platform release.
- [ ] Full keyboard, contrast, assistive-tech, responsive, performance, real browser-server and security audit.
- [ ] Dependency lockfiles, supply-chain and model/asset license review, signed release. Remote CI not run yet.
