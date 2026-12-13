# Current architecture

OpenPresence is a single-user, local-first developer preview. `run.py` starts a loopback FastAPI/Uvicorn service, served by a browser or optional pywebview host. Plain JavaScript/CSS needs no mandatory frontend build. SQLite holds agent profiles, knowledge and saved conversations locally, without live-storage encryption. `ACCEPTANCE.md` distinguishes actual runtime, controlled-fixture and pending verification.

## Runtime and data

- `app.py`, `request_limits.py`: owner bootstrap capability, local token, host/origin checks and authentication/body limits before parsing. External inference and private-content disclosure require explicit opt-in. This is a trusted local OS boundary, not multi-user isolation.
- `providers.py`, `model_admission.py`: bounded Ollama/OpenAI-compatible streaming, one app-owned response/embedding/download slot, explicit response closure, no silent cloud fallback or side-effect retries. Daemon work can outlive a disconnected client.
- `diagnostics.py`, `model_setup.py`: CPU/RAM/data-volume/NVIDIA inventory, bounded local model discovery, heuristic recommendations, explicit downloads and synthetic timing checks. These are not physical GPU benchmarks.
- `library.py`, `semantic.py`, `preferences.py`: agent-scoped SQLite profiles, voice and machine-local engine settings, knowledge/chat retention and durable bounded embedding caches. Cache entries require content/model-revision matches. Retrieved excerpts stay untrusted user content. Saved engine settings contain no API key and are excluded from portable backups.
- `documents.py`, `backup.py`: bounded local text/Markdown/PDF/DOCX previews; authenticated encrypted exported backups and transactional restore as a new agent. Parser bounds are not a sandbox; backups do not encrypt the live database.

## Voice and presentation

- `voice.py`, `audio_input.py`, `speech_work.py`: system TTS, optional Kokoro and faster-whisper, bounded audio decoding and native-work admission. Native jobs retain their slots until they finish even if the request is cancelled.
- `web/speech-segments.js`, `voice-turn.js`, `app.js`: incremental phrase TTS, ordered playback and generation-scoped cancellation, half-duplex recording and an experimental headphone amplitude interruption detector. No streaming STT, onset buffer, voice classifier or certified acoustic echo cancellation.
- `espeak_timing.py`, `sapi_timing.py`, `neural_timing.py`: actual eSpeak timing, predicted neural duration mapping, experimental native SAPI PCM offsets. Validated poses follow the audio clock; unsupported/invalid timing falls back to amplitude. Strict Windows phoneme timing remains unresolved.
- Original SVG characters and procedural Aster provide offline fallback. `avatar/validate.js` bounds imported GLB/VRM geometry and references before Three-VRM loads it. `avatar/vrm.js` blends facial/bone poses and limits rendering frequency/resolution; this is not broad avatar certification or a GPU performance result. No premium third-party humanoid is bundled.
- `presentation-channel.js`, `presence.js`: read-only bounded visual metadata over same-browser BroadcastChannel, without raw audio, transcript or owner actions. `camera.py` and `camera-output.js` optionally send bundled-character RGB frames to a user-side virtual camera with consent/session tokens and stale-frame timeout. This is not direct bot-camera transport.

## Meetings and agents

- `meetings.py` owns one trusted loopback Joinly MCP connection and a bounded serialized command queue. `joinly_http.py` implements the bounded stateful HTTP contract; installed FastMCP remains optional. Preflight checks advertised schemas without joining. Every bot name receives an `(AI)` suffix; the owner attests that all participants explicitly agreed. Names/rosters do not authenticate people or prove consent/admission.
- Speech and chat need an explicit owner action. Drafts, addressed-question assistance and meeting briefs remain private review material; external transcript disclosure requires separate permission. Transcript excerpts remain bounded untrusted text, not a complete record.
- Uncertain transport failures/timeouts stop participation and discard queued actions. Active-command cancellation leaves; cancelled queued commands are skipped. Departure is attempted even after failed admission. Shielding prevents a cancelled stop request from cancelling cleanup. An unconfirmed departure blocks another join and requires checking the actual call/engine. Forceful process termination cannot guarantee departure.
- `delegation.py`, `delegate_client.py`, `mcp_bridge.py`, `agent_worker.py`: up to four expiring meeting-scoped clients, independent transcript/local-worker permissions, revision-checked task assignments and owner review. The one-shot local worker uses allowlisted loopback Ollama models and the shared execution slot. It cannot speak, join, send chat or execute general tools. Real independent-agent floor control is unfinished.

## Desktop and packaging

`CharacterWindowHost` exposes only a validated read-only companion-window operation. `desktop_controls.py` adds optional Windows tray open/hide/quit and opt-in Ctrl+Alt+O window reopening through RegisterHotKey, with no keyboard hook or audio capability. Close still quits; hiding does not leave a meeting. Missing dependencies/conflicts preserve ordinary window access. Shutdown unregisters the shortcut and removes the tray.

Windows PyInstaller/Inno Setup recipes build an unsigned per-user preview. npm renderer dependencies use a committed lockfile and `npm ci --ignore-scripts`; renderer notice collection checks actual bundled inputs. `collect_desktop_sources.py` keeps LGPL pystray source replaceable outside the frozen archive and includes corresponding source/license texts plus new dependency notices. Python/transitive/model/container locks, complete distribution compliance, production signing and independent security review remain open.

Historical implementation and evidence belong in `HANDOFF.md` and `docs/VERIFICATION-*.md`, rather than superseded architecture claims here.
