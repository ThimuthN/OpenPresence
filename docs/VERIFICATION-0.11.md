# Verification — 0.11.0

Fresh local Linux verification:

- `python -m pytest -q`: 115 passed (no skips/failures reported).
- `node --test tests/*.test.js`: 14 passed, zero failures/skips.
- `node --check` on `web/*.js` and `avatar/vrm.js`: passed.
- `PYTHONPATH=. python tests/offline_ui.py`: Chromium fixture; credential clearing, synthetic benchmark results, consent, recent transcript refresh and explicit file download, participant list, departure cleanup, previous companion/meeting controls, mobile viewport.
- `PYTHONPATH=. python tests/profile_ui.py`: actual FastAPI + SQLite browser bridge, agent isolation, document retrieval with reference text in user data rather than system instructions, encrypted backup/restore and saved conversation workflows.
- `PYTHONPATH=. python tests/aster_ui.py`: actual mesh/morph rendering and cleanup.
- `PYTHONPATH=. python tests/voice_ui.py`: Chromium recording with synthetic input, system speech, STT/LLM fixtures, interruption and microphone release.
- `PYTHONPATH=. python tests/delegation_ui.py`: paired agents, scoped transcript/review and revocation via controlled meeting engine.
- `PYTHONPATH=. python tests/presence_ui.py`: actual BroadcastChannel and audio-reactive character presentation.
- `PYTHONPATH=. python tests/camera_ui.py`: actual avatar RGB rendering, authenticated frame transport to controlled virtual device and Stop.
- `python run.py --no-browser --port 18765`: real loopback service, authenticated session reports 0.11.0, local agent library and frontend assets available; temporary test database.
- `tests/test_runtime_check.py`: synthetic local benchmark consent and endpoint restrictions, no key forwarding, real controlled HTTP streaming, empty model output failure, transcript newline and field validation.
- `tests/test_meeting_roster.py` and `tests/test_joinly_http.py`: bounded name-only roster parsing and authenticated owner route, structured HTTP result, real controlled stateful HTTP engine.

Total: 129 automated Python/JavaScript tests; seven separate browser suites. Browser benchmark screenshot numbers are test fixture values, not measured RTX 3060 Ti performance. Combined streaming runner was unavailable; all suites ran individually or in bounded groups. Actual local LLM, NVIDIA GPU, Docker/Joinly, Kokoro, faster-whisper, optional full VRM, native Windows host and physical camera driver remain unavailable and unverified. No remote CI or installer compilation.

GitHub push blocked: connected account ThimuthN, no matching accessible repo, exact ThimuthN/OpenPresence lookup 404; connector has no repository creation action; direct HTTPS Git lookup failed DNS resolution; gh unavailable. No remote write or public publication occurred. Full Git history is preserved in the bundle. README contains dedicated empty private repo import commands. Do not force push or use an unrelated project.
