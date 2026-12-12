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
