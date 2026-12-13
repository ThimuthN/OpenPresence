# Verification — 0.16.0

- Baseline tree matched remote `70090cb2500628dd8b4128c28427ffa54a7c7287` after applying the prior two exact remote fixes. Previous v0.15.1 installer and Linux/Windows regression passed (49099168246 and 49099168108).
- Local `python -m pytest -q`: 146 passed, 4 skipped (optional PyAV native codec tests; no PyAV installed here).
- `node --test tests/*.test.js`: 20 passed; `python -m compileall -q openpresence scripts/neural_runtime_smoke.py`: passed.
- `PYTHONPATH=. python tests/voice_ui.py`: passed in Chromium, actual synthetic MediaRecorder + real system WAV, controlled inference/STT.
- Speech cancellation and slot release, errors and predicted-duration poses validated with deterministic fixtures. Upstream Kokoro `pipeline.py` and `model.py` reviewed: `pred_dur`, vocabulary filtering, BOS/EOS, 40 Hz timing. Predicted alignments are approximate. PyAV upstream audio decoder reviewed; streaming resampling and explicit format/secondary I/O restrictions applied.
- New `neural-runtime-smoke.yml` runs native WAV/WebM/Ogg/MP4 decoding checks plus actual CPU Kokoro and faster-whisper round trip on three synthetic utterances, with download/load and warm timings and validated pose counts. Not run locally because optional engines/weights/PyAV are absent. Verify actual remote outcome separately.
- No claims of physical-device accuracy, full duplex, real GPU, arbitrary VRM compatibility, live call admission or security certification.
