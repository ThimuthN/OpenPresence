# Verification — 0.13.0

- Three new API tests initially failed with 404, then passed after implementation. Owner consent, local endpoint restriction, transcript snapshot, stale-session rejection and bounded model output.
- `python -m pytest -q`: 118 passed locally; `node --test tests/*.test.js`: 16 passed.
- `PYTHONPATH=. python tests/delegation_ui.py`: real Chromium + FastAPI with controlled meeting and model fixtures; generate notes, inspect numbered source, edit, download plaintext and clear on leave. Existing external-agent scope/revocation regression passed in the same run.
- v0.12 remote Windows build and installer smoke test: https://github.com/ThimuthN/OpenPresence/actions/runs/49078258372 (success; installer and portable artifacts). Remote Windows/Linux regression: https://github.com/ThimuthN/OpenPresence/actions/runs/49078258359 (success). These results do not certify v0.13 until fresh CI succeeds.
- No real meeting or model inference was used for the brief. Model output is not independently fact-checked. The transcript is a rolling excerpt, not complete minutes. No automatic storage, sharing or speaking. Optional dependencies, physical microphone/GPU/camera, real meetings, live storage encryption and unsigned installer distribution remain release limitations.
