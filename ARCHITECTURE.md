# Architecture

Single-user local-first architecture. `run.py` launches a loopback FastAPI/Uvicorn service and either the optional native pywebview host or a system browser. No central account or broker. Web app is plain JS/CSS; no mandatory node build. Original characters are SVG or bundled Aster CPU mesh rendering. Optional external VRM loader uses Three.js/Three-VRM.

- `providers.py`: bounded async Ollama/OpenAI-compatible streams; endpoint validation, no redirects, no implicit cloud fallback.
- `voice.py`: system TTS or optional Kokoro CPU WAV synthesis, optional faster-whisper recording transcription. Web Audio amplitude drives mouth morphs. Speech is utterance-based, not full duplex.
- `library.py`: SQLite identity, scoped knowledge and explicit chat snapshots. Lexical retrieval returns source excerpts; no cloud embeddings, no cross-device sync. Scope is a single-user data boundary, not multi-user authorization.
- `documents.py`: bounded local text/Markdown/PDF/DOCX extraction for preview. Strict parser limits, not a complete sandbox.
- `meetings.py`: one local Joinly MCP session, bounded command queue, lifecycle/leave recovery and transcript processing. Local-only direct-address assist drafts, never speaks. Human explicitly sends speech/chat. No general tool calling or native camera output.
- `app.py`: local token, host/origin checks, request contracts, API routes and static serving. Explicit external knowledge/transcript approval.
- `diagnostics.py`: hardware and installed-runtime discovery, no guaranteed benchmark.

Rationale: choose minimal dependencies for distribution and protect GPU headroom; avoid native-stack migration until a measured requirement justifies it. SQLite is local and unencrypted. Existing JS/CSS requires modularization before a larger feature surface. Real GPU, neural voice, full VRM, live meetings and native Windows packaging have not been certified.

## v0.6 additions
- `web/speech-segments.js`: bounded incremental sentence segmentation and ordered speech worker; `web/voice-turn.js`: deterministic half-duplex speech/silence detector. `web/app.js` owns cancellation, tracks, and streaming UI.
- `openpresence/delegation.py`: one in-memory, expiring meeting-scoped pairing and review inbox; `delegate_client.py`: loopback-only HTTP client; `mcp_bridge.py`: optional FastMCP stdio adapter, runtime unverified. Owner bootstrapping now requires a separate launcher capability.
- `web/presence.html` / `presence.js` / `presentation-channel.js`: read-only character view and bounded same-browser visual state, separate from raw audio/transcripts or owner actions. Not a virtual-camera driver or direct meeting camera.
- `packaging/OpenPresence.iss`: per-user installer recipe on verified portable output; Windows CI configured to test install/launch/uninstall. No Windows build run in this environment.

## v0.7 additions
- `semantic.py`: optional bounded ephemeral local Ollama embeddings, cosine ranking and agent-scoped excerpts. Keyword remains default. No persistent index.
- `delegation.py`: up to four named clients with independent capabilities and review-only queue. `mcp_bridge.py`: core-dependency stdio protocol subset, optional SDK path retained.
- `run.py`: narrow optional native character window bridge; actual platform validation pending. Character studio moves the existing stage between views rather than duplicating the renderer. Audio input selection is explicit.
- Meeting draft checks lifecycle before and after asynchronous retrieval. Meeting and character studio layouts prioritize active work and keep non-live previews explicit.

## v0.8 additions
- `semantic.py` and `library.py`: bounded persistent agent/document/passage vector cache, model digest and content checks, clear generation guard; transient search if digest unavailable. No persisted query vectors or remote embeddings.
- `model_setup.py`: consent-gated, fixed-loopback, allowlisted Ollama pull stream with bounded progress/completion and single active request.
- `camera.py` and `web/camera-output.js`: isolated user-side virtual webcam, independent character rendering, fixed RGB frames, owner/session tokens and stale-frame timeout. Optional physical driver unverified; no Joinly bot camera, audio or screen capture.

## v0.9 privacy and voice timing
`library.privacy` provides per-agent retention, enforced in SQLite on library access; `backup.py` performs versioned authenticated portable backups using `cryptography`, and restores a distinct agent in a transaction. `POST /api/agents/{id}/erase` removes saved documents/chats/cache, not identity. Restore uses authenticated multipart with a length cap. `espeak_timing.py` is a subprocess adapter to the installed eSpeak library, producing WAV and timestamped coarse visemes from the same synthesis. `/api/speech` opt-in timing returns bounded visual-only metadata; the browser synchronizes to the audio clock and falls back to amplitude. Shared pose metadata reaches the character presentation and camera renderer; imported VRM mapping is implemented but unverified. `scripts/ensure_core.py` fingerprints requirements for source-launch dependency upgrades.

## v0.10 integration boundaries

`BoundedRequests` rejects unauthorized writes and bounds the actual ASGI request body before parsing; per-request buffering is intentional and not a total concurrency quota. `agent_voice` is an additive foreign-key-scoped table with validated companion voice preferences; global inference configuration remains separate. `JoinlyHttpClient` is a limited loopback stateful MCP adapter over httpx, with session negotiation, bounded JSON/SSE, no redirects or retries of side effects. The optional SDK takes precedence. Sage shares the vector rig and viseme contract. Voice interruption uses a new client epoch and discards incomplete assistant replies from saved context.


## v0.11 local runtime and meeting observation

`POST /api/models/benchmark` accepts a local provider, endpoint, model and consent; the fixed synthetic prompt is sent through the existing bounded streaming adapter without a key or user data. Timing is application-level elapsed time, not GPU telemetry; a single benchmark is allowed at a time. The owner-only participant API calls the existing Joinly session and returns at most 200 display names from the engine's structured or text result, without email fields. The recent-transcript view polls only by opt-in while the page is visible; it clears on departure and exports plaintext only on explicit user action. Transcript rendering strips line breaks in individual segments so untrusted speech cannot add new attributed rows; identities remain unverified. Retrieval references are supplied in a separate user-message JSON payload rather than elevated into system instructions. UI credentials are bound to the provider/endpoint destination and discarded on changes.

### Experimental automatic interruption (0.12)
The default voice loop remains half-duplex. A separately owned, opt-in microphone monitor samples RMS during a reply; a generation-scoped sustained-amplitude detector requests interruption only after 240 ms of consecutive qualifying samples. Stop cancels the monitor and closes its tracks; interruption transfers the existing stream to the next recording so a second device request is not needed. Async permission completion is checked against the current generation. No rolling recording is maintained, so onset may be clipped. This is not a voice classifier or acoustic echo canceller.


## v0.15 agent inference presets and meeting preflight

`EnginePreferences` is a strict non-secret schema stored in a new agent-scoped `agent_engine` table with foreign-key cascade. Endpoint validation is shared with inference. The UI applies a saved local preset on profile selection and clears all keys; remote presets are dormant until explicitly activated on a remote-enabled launch. The v1 portable backup deliberately omits machine-local connection settings. `JoinlyHttpClient.inspect_contract()` discovers bounded MCP tools/resources without invoking meeting tools. The consent-gated owner preflight holds the existing meeting lifecycle lock, initializes a temporary local session and closes it. This checks advertised structure, not successful tool execution or provider admission. Dedicated GitHub CI runs exercise actual Ollama and Joinly runtimes without user data.
