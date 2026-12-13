# Verification — 0.14.0

- Added tests for hardware recommendation, non-mutating resource inspection, malformed inventory, bounded local HTTP inventory and redirect rejection. The first three tests failed at import before implementation, then passed.
- Browser fixture regression exercises opening setup from the conversation, missing runtime, installed runtime with missing model, explicit preparation without download, installed model selection, and narrow viewport. The hardware numbers in the screenshot are deterministic fixture data, not physical hardware measurements.
- v0.13 Windows installer and Windows/Linux CI passed on GitHub: https://github.com/ThimuthN/OpenPresence/actions/runs/49081705709 and https://github.com/ThimuthN/OpenPresence/actions/runs/49081705664. v0.14 requires fresh CI.
- No automatic dependency installation or cloud transfer. The disk metric is app-data volume free space; it is not the Ollama storage drive. RAM is total system memory; VRAM is reported NVIDIA capacity, not free memory or fit. No physical GPU, neural voice or live meeting tests were performed.
- Full local suite: 122 Python tests, 16 JavaScript tests, all seven Chromium suites passed (model and meeting fixtures where applicable). JavaScript syntax and Git whitespace checks passed.
