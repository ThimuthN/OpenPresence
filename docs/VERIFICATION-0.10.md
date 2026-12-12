# Verification — 0.10.0

Fresh local Linux verification:

- `python -m pytest -q`: 105 passed.
- `node --test tests/*.test.js`: 14 passed, zero failures/skips.
- `node --check` on `web/*.js` and `avatar/vrm.js`: passed.
- `PYTHONPATH=. python tests/offline_ui.py`: isolated Chromium UI, character switching, chat, consent, meeting controls, mobile layout.
- `PYTHONPATH=. python tests/profile_ui.py`: real FastAPI + SQLite bridge, profile voice isolation, chat/document operations, encrypted backup/restore, Sage studio screenshot.
- `PYTHONPATH=. python tests/aster_ui.py`: mesh render, morph pixel change, disposal.
- `PYTHONPATH=. python tests/voice_ui.py`: real browser synthetic recording/OS audio, STT fixture, early speech, interrupt-and-listen, Stop, remote refusal.
- `PYTHONPATH=. python tests/delegation_ui.py`: Chromium + FastAPI, paired proposals, transcript scope and revocation, controlled meeting engine.
- `PYTHONPATH=. python tests/presence_ui.py`: BroadcastChannel, Sage and real waveform mouth movement, disconnection.
- `PYTHONPATH=. python tests/camera_ui.py`: actual character pixels and morph, authenticated RGB stream, controlled camera sink, global Stop.
- Actual `python run.py --no-browser --port 18765`: HTTP readiness, authenticated bootstrap reports 0.10.0, Sage static asset served. Temporary test database.
- `tests/test_joinly_http.py`: 7 passing cases with real controlled HTTP server, session initialization/headers, JSON/SSE, tool errors, invalid handshakes and response bounds. Actual Joinly container not running.

Total: 119 Python/JS automated tests and seven separate browser suites. These do not prove real GPU/LLM, STT model, physical microphone, Windows, camera driver, external VRM or live meeting compatibility. No remote CI run. Real voice interruption is manually triggered half-duplex, not continuous simultaneous listening. Sage is illustrated 2D. The current release is a source developer preview, not a standalone installer.
