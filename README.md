# OpenPresence · 0.5.0 developer preview

A local-first animated personal AI companion. Real streaming provider adapters, OS speech, optional local neural voice and microphone transcription, original characters, agent-scoped knowledge, saved conversation snapshots, and experimental meeting assistance. No mandatory paid AI API or account. This is source software, not a certified production release.

## Get started on Windows

1. Extract the entire archive into a folder you own. Install Python 3.11 or 3.12 if needed (https://www.python.org/downloads/windows/).
2. Double-click `Start OpenPresence.cmd`. First launch creates an isolated environment and installs core packages. Internet is required for package/model downloads. The app opens a browser unless the optional native host is installed. Keep the terminal open; Ctrl+C stops browser-mode service.
3. For real AI answers, install and start [Ollama](https://ollama.com/download). Run `Setup Optional Features.cmd`, option 4, to download `qwen3:4b`. Select the model in AI Engine. A 4B quantized model is a starting suggestion for RTX 3060 Ti 8 GB, not a measured performance guarantee.
4. Install optional features with the same setup menu: (1) local STT; (2) full VRM renderer; (3) meeting client; (4) Ollama model; (5) PDF/DOCX extraction; (6) CPU neural voice; (7) native desktop host. Restart after installation. Node.js is required for full VRM; Docker Desktop is separate for meetings; Kokoro may download weights and may require eSpeak NG on Windows; WebView2 is required by the native host. The native host is optional and still requires clean Windows verification.
5. For an external HTTPS inference endpoint, use `Start with Remote Providers.cmd`. Compatible endpoints must implement streaming OpenAI-style chat completions; no implicit fallback. Use a trusted local tunnel for remote HTTP inference. API keys are held in the current browser session and not saved to disk. Do not expose local services publicly.

`Build Windows Portable.cmd` and the manual `.github/workflows/windows-preview.yml` provide an unverified Windows build route, including packaged HTTP/assets smoke tests in CI. They do not ship a prebuilt EXE or automatically install model engines. Once Windows testing succeeds, the portable core folder will be double-clickable. A signed installer, dependency pinning, update mechanism and clean-machine release testing remain open.

## Linux

Python 3.11+ and eSpeak/eSpeak NG for OS voice. Run `./start.sh` or install `requirements.txt` into a virtual environment and run `python run.py`. `--native` selects an installed pywebview host; `--browser` forces browser; `--no-browser` runs service only. Loopback port 8765 by default; choose another with `--port`.

## Personal agents

Create, edit or switch a profile in Character Studio and save its identity. Knowledge accepts pasted notes, text/Markdown and optional PDF/DOCX extraction. Extracted text is previewed before save. Limits: 5 MB files, 100 PDF pages, 200,000 extracted characters. Scanned PDFs are not OCRed. Retrieval is local lexical search, not semantic embeddings. Enable agent knowledge explicitly and review returned excerpts. External disclosure needs separate approval.

Use the conversation menu to explicitly save, restore or delete one chat snapshot per agent. Snapshots and documents are not encrypted at rest; keys are not saved, and meeting transcripts are not automatically persisted. Deletion is not forensic erasure. Database: `%LOCALAPPDATA%/OpenPresence/library.sqlite3` (Windows) or `~/.local/share/OpenPresence/library.sqlite3` (Linux). Set `OPENPRESENCE_DB` to override. Voice/model preferences are app-wide, not per-profile yet.

## Characters and speech

Nova, Orbit and Miso are original vector characters. Aster is an original procedural low-poly 3D character with a bundled Canvas2D mesh renderer; no third-party renderer required for this specific character. It has facial morphs and state-driven gestures. The optional Three-VRM renderer is needed for imported trusted self-contained VRM files; full runtime and official validation remain unverified. Audio-driven mouth motion uses amplitude, not accurate phoneme timing. The bundled asset can be regenerated via `python scripts/create_avatar.py`.

System TTS is the default. Optional Kokoro produces local CPU-generated 24 kHz audio, with voice choices and adjustable speed. The adapter is fixture-tested; real neural weights and quality require local verification. Push-to-talk transcription uses optional faster-whisper, not a fully streaming duplex pipeline.

## Meetings — experimental, not certified live

The UI recognizes Google Meet, Zoom and Microsoft Teams invite links. It uses a trusted local Joinly MCP engine (https://github.com/joinly-ai/joinly). Upstream advertises these platforms; this project has not completed live admission or provider compatibility tests.

1. Install Docker Desktop, enable Linux containers and install option 3 in optional setup.
2. Double-click `Start Meeting Engine.cmd`. The CPU image uses local Whisper/Kokoro, may be a large download and binds its unauthenticated MCP port 8000 to loopback only. Do not expose it publicly.
3. Start a consented test meeting, paste the invite, enter passcode if needed, confirm consent and join. Confirm actual admission in the meeting app; engine status is not independent proof. Refresh transcript, draft and edit a reply, then explicitly approve speech or chat. Mute/unmute available. External transcript/knowledge disclosure is separately approved.
4. Optional **Draft when addressed** uses a local inference endpoint only. It baselines existing speech, watches for new directly addressed questions (e.g. “Nova, what is the deadline?”), and prepares a draft. It excludes private library excerpts, cannot auto-speak, is not a speaker identity check, and can miss questions or respond to misleading transcript text. Review every reply. It does not run after the UI is closed.
5. Leave via the app and verify the bot has left. If departure cannot be confirmed, stop the meeting engine (`Stop Meeting Engine.cmd`), verify the actual call, and restart OpenPresence. The app blocks joining another call until restart after unconfirmed departure.

No autonomous attendance, arbitrary tools, multi-agent coordination, or animated camera output yet. Live integrations need a suitable authorized test environment.

## Verify and continue

```
python -m pip install -r requirements-dev.txt
python -m pytest -q
node --check web/app.js
node --check web/aster.js
node --check avatar/vrm.js
```

For Playwright tests, install Playwright and Chromium, set `CHROMIUM_PATH` if needed, and on Linux use `PYTHONPATH=. python tests/offline_ui.py`, `PYTHONPATH=. python tests/profile_ui.py`, `PYTHONPATH=. python tests/aster_ui.py`. These render actual UI and geometry; inference and meeting fixtures are not live services. `tests/browser_smoke.py` targets actual localhost browser navigation, which is restricted in the current development environment.

Git bundle restore: `git clone OpenPresence-history-v0.5.0.bundle OpenPresence`. See HANDOFF.md for evidence and exact blockers, ACCEPTANCE.md for release gates, DESIGN.md for UI direction, SECURITY.md for trust assumptions, and docs/SKILLS.md for the reviewed upstream guidance. The original project-scoped skill is in `.agents/skills/openpresence-quality/SKILL.md`.
