# Verification — 0.12.0

- `python -m pytest -q`: 115 passed (baseline and implementation regression; core backend unchanged except version).
- `node --test tests/*.test.js`: 16 passed, including sustained-sound threshold and stale sampling gap tests. New tests initially failed without the detector, then passed with implementation.
- `PYTHONPATH=. python tests/voice_ui.py`: actual Chromium MediaRecorder, synthetic microphone, real OS WAV, controlled STT/LLM. Default microphone-off behavior, ordered speech, manual interruption, experimental automatic interruption with stream reuse, Escape and manual-recording navigation cleanup all passed. Not a physical microphone or speech recognition test.
- `PYTHONPATH=. python tests/offline_ui.py`: passed after updating the explicit VoiceTurn import in the isolated test harness; narrow viewport, character switching and meeting fixtures.
- `PYTHONPATH=. python tests/profile_ui.py`, `aster_ui.py`, `delegation_ui.py`, `presence_ui.py`, `camera_ui.py`: all passed individually or in bounded groups; same fixture boundaries as v0.11.
- Remaining release gates: live GPU/STT/Kokoro, physical microphone/echo, real meeting admission and departure, actual virtual camera, external VRM, Windows native host and installer, independent security review. No real meeting or production certification.

GitHub destination now exists with push permission, and is public. Direct Git DNS lookup failed. Any remote history import must verify the exact bundle and target tree, use a non-destructive fast-forward or a merge preserving both histories, and stop if the remote changes. Do not claim remote CI before observing its results.
