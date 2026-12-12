# OpenPresence · 0.4.0 developer preview

A local-first animated personal AI companion. This is an executable source checkpoint, not a production release. It has an actual streaming backend, OS speech synthesis, optional push-to-talk local STT, an animated character studio, and an experimental Joinly meeting adapter. No account, central GPU or paid API required for the local configuration.

## Start on Windows

1. Extract the entire ZIP to a folder you own. Install Python 3.11/3.12 if not already installed: https://www.python.org/downloads/windows/.
2. Double-click `Start OpenPresence.cmd`. The first launch creates an isolated Python environment and downloads the core dependencies. On later launches it starts directly. A browser opens automatically. Keep the command window open while using it. Press Ctrl+C in that window to stop the service.
3. You can preview the bundled animated characters and voice without any language model. For actual AI answers, install Ollama from https://ollama.com/download, start it, and use `Setup Optional Features.cmd`, option 4, to pull Qwen3 4B. Set the model in AI Engine. A 4B quantized model is the intended initial configuration for an RTX 3060 Ti 8 GB; it has not been benchmarked on that hardware.
4. Optional features: run `Setup Optional Features.cmd` and choose the desired component. Restart the app afterward. The 3D renderer requires Node.js LTS and npm. Local microphone transcription requires the optional faster-whisper package, and may download a model on first use.
5. To use a remote HTTPS endpoint with your own API key, double-click `Start with Remote Providers.cmd` instead. There is no automatic cloud fallback. Keys are held in the browser session, not saved to disk. Compatible endpoints must implement streaming OpenAI chat completions; not all provider APIs are compatible. For a remote HTTP Ollama endpoint use a trusted local tunnel instead of exposing it publicly.

The core app runs as a local browser application, not yet a native desktop overlay or standalone executable. `Build Windows Portable.cmd` is a proposed PyInstaller build recipe for the core app; it is not verified on Windows. Optional dependencies, models and Docker are separate. A real release must verify a clean Windows install and sign its installer if distributed.

## Start on Linux

Install Python 3.11+ and eSpeak/eSpeak NG for voice. Run `./start.sh` or install requirements in a virtual environment and run `python run.py`. Bindings are loopback-only at port 8765; use `--port` for an alternate port. `--no-browser` suppresses the browser launch.

## Meetings — experimental

The UI accepts Google Meet, Zoom and Microsoft Teams links. It connects to a trusted local Joinly MCP server; Joinly advertises these platforms, but this project has not been tested in a real meeting. Do not rely on it for an important call yet.

1. Install Docker Desktop and run its Linux container engine. Run `Setup Optional Features.cmd` option 3.
2. Run `Start Meeting Engine.cmd`. It uses the upstream CPU image with local Whisper and Kokoro. The first download is large (~2.3 GB according to upstream). Leave its terminal open. It binds its unauthenticated MCP endpoint to 127.0.0.1:8000 only. Do not expose it to a network or use on an untrusted multi-user machine.
3. Open a consented test meeting and allow the identified AI participant to join. In OpenPresence, paste the invite, confirm permission, then Join. Review the live transcript, ask the assistant to draft a reply, edit it, and explicitly click Speak approved reply. The local LLM receives the transcript unless you separately approve external inference.
4. Leave via the app. If the engine becomes unresponsive, use `Stop Meeting Engine.cmd`. Always verify the bot has left in the actual meeting.

No automatic meeting speech, autonomous attendance, cross-agent coordination, or video-avatar output is implemented. Animated camera output remains an upstream integration challenge. Upstream: https://github.com/joinly-ai/joinly

## Original characters

Nova (robot), Orbit (orb) and Miso (fox) are bundled original lightweight vector characters. Aster is a procedural VRM 1.0 humanoid candidate with seven expression presets; regenerate it with `python scripts/create_avatar.py`. Its GLB structure and morph target references pass tests, but its runtime rendering is unverified. External VRM imports are optional and limited to trusted self-contained files under 50 MB. Asset paths are in `web/characters/`. The vector characters don't require a model, GPU, API or external asset download. Audio-driven lip-sync is amplitude-based, not phoneme-accurate.

## Test

```
python -m pip install -r requirements-dev.txt
python -m pytest -q
node --check web/app.js
node --check avatar/vrm.js
```

Optional Playwright checks (install playwright and Chromium first): `python -m playwright install chromium`. Set `CHROMIUM_PATH` to the actual Chromium executable if needed. Run `python tests/browser_smoke.py` to test the real local server; on Linux `PYTHONPATH=. python tests/offline_ui.py` tests the UI with controlled API fixtures and a real OS-generated WAV. The latter does not prove live meeting or model compatibility. `OP_SCREENSHOT` can capture the initial UI.

See HANDOFF.md for exact verification, limitations and next tasks, SECURITY.md for trust assumptions, and ACCEPTANCE.md for readiness gates.

## Local profiles and knowledge (v0.4)

Create or switch identities in Character Studio; click Save profile to persist changes. In Knowledge, add plain text/Markdown or pasted notes (maximum 200,000 characters per document). Select **Include this agent’s knowledge** in the companion or meeting draft screen to retrieve up to three relevant excerpts using lexical ranking. Review reference excerpts and any private facts before approving meeting speech. External inference requires explicit opt-in and separate approval to share knowledge or transcripts. The library is stored locally in SQLite, not encrypted at rest. Conversations and credentials are not stored in the database. Deleting a document is not forensic erasure.

The database defaults to `%LOCALAPPDATA%/OpenPresence/library.sqlite3` (Windows) or `~/.local/share/OpenPresence/library.sqlite3` (Linux); set `OPENPRESENCE_DB` to choose another path.

### Git history and regression tests

A separate Git bundle preserves the baseline and subsequent checkpoint. `git clone OpenPresence-history-v0.4.0.bundle OpenPresence` restores the source and history. The included GitHub Actions workflow is not remotely verified. Run `python -m pytest -q` locally; optional Playwright/Chromium checks are `PYTHONPATH=. python tests/offline_ui.py` and `PYTHONPATH=. python tests/profile_ui.py` (Linux syntax). The latter uses the real local database and HTTP API through a test bridge, not a real LLM or live meeting.
