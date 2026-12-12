# OpenPresence v0.7.0 — verification record

## Fresh verification
- `python -m pytest -q`: 70 passed (5.65s).
- `node --test tests/*.test.js`: 12 passed, zero failures.
- `node --check` on all `web/*.js` and `avatar/*.js`: passed.
- `PYTHONPATH=. python tests/offline_ui.py`: passed (isolated real Chromium, controlled API, real system speech, narrow layout and character expression preview).
- `PYTHONPATH=. python tests/profile_ui.py`: passed (real FastAPI/SQLite bridge, scoped profiles, knowledge, saved chats, light/mobile layout, live studio).
- `PYTHONPATH=. python tests/aster_ui.py`: passed (bundled geometry, changed morph pixels, disposal).
- `PYTHONPATH=. python tests/voice_ui.py`: passed (real synthetic browser recording, selected microphone constraint, local guard, early speech, stop and release; STT/LLM fixtures).
- `PYTHONPATH=. python tests/delegation_ui.py`: passed (real Chromium/FastAPI, independent named pairing and transcript scopes, review and individual revocation, controlled meeting engine).
- `PYTHONPATH=. python tests/presence_ui.py`: passed (real Chromium BroadcastChannel, mouth waveform and disconnect timeout; no native camera).
- Fresh `python run.py --no-browser --port 18767` subprocess with temporary database and random bootstrap: health ready, uncredentialed session 403, authorized session reports v0.7.0, app/static assets 200.
- `git diff --check`: passed.

## New implementation evidence
Semantic retrieval: controlled real HTTP embedding responses, synonym query where lexical search finds nothing, agent boundaries, invalid vector and endpoint guards. Optional local Ollama `nomic-embed-text`, no persistent index or cloud fallback. Fixed 64 passage budget and 60 second request deadline. No real model, quality or speed benchmark.

Meeting stale-response regression: controlled concurrent leave/rejoin during slow knowledge retrieval previously returned 200; now rejects stale meeting draft with 409. Named pairing limited to four independent clients, one pending draft each; queue never speaks. Browser test verifies differently scoped agents and individual revocation. Stdio compatibility bridge uses an actual subprocess and controlled local HTTP API; modern metadata discovery and legacy initialization tested, no actual third-party client conformance guarantee. Optional SDK remains available. Upstream protocol sources: https://modelcontextprotocol.io/specification/ and https://docs.ollama.com/api/embed .

Character studio moves the same rendered stage, expression previews are labeled and separate from real state; microphone device selected explicitly. Native always-on-top window API restricted to fixed local presentation path with validated channel key, tested using fake GUI module only. Reference: https://pywebview.flowrl.com/api/ . Real screenshots of studio and meeting review inspected; meeting screenshot is a controlled fixture, not a live call.

## Blockers and release gates
Rechecked local runtimes: no Ollama, NVIDIA CLI, Docker, Wine or Inno Setup compiler; FastMCP, Kokoro, faster-whisper, pywebview, MCP SDK and full optional VRM dependencies absent. Registry DNS/download attempts and cached packages were unavailable; upstream docs/source and controlled HTTP, actual browser and stdio subprocess tests plus original bundled renderer are feasible alternatives. No runtime claimed installed. On the target machine: follow README optional setup, run actual GPU model/embedding and neural voice benchmarks, authorize a test meeting for each provider, confirm admission/speech/mute/chat/leave in real call, verify external MCP client and full VRM import, check native character view and build/install/uninstall Windows installer. Direct animated bot-camera transport, full-duplex voice/phoneme timing, durable vector index, autonomous multi-agent floor coordination, premium humanoid assets and independent security audit are still implementation tasks, not merely verification blockers. No remote CI or public push. SQLite not encrypted at rest. No signed installer.
