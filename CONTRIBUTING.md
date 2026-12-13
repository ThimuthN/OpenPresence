# Contributing to OpenPresence

Read AGENTS.md, DESIGN.md, SECURITY.md, ACCEPTANCE.md and the current ROADMAP before opening a change. Keep the core runnable without cloud accounts, paid APIs or mandatory optional runtimes.

1. Use Python 3.11 or 3.12 in an isolated virtual environment. Install `requirements-dev.txt`. Node.js 22 is used for JavaScript tests. Install Chromium/Playwright and system speech for browser regression tests.
2. Write a failing regression test where practical. Run `python -m pytest -q`, `node --test tests/*.test.js`, `node --check web/app.js`, and the relevant `PYTHONPATH=. python tests/*_ui.py` scripts individually. On Windows use PowerShell's `$env:PYTHONPATH='.'` for the same scripts. See the GitHub Actions workflow for complete commands and Chromium setup.
3. Review loading, empty, error, cancellation, keyboard and narrow-layout states. Verify externally visible claims with actual evidence; label fixtures as fixtures. Never upload credentials, personal data, unlicensed model weights or private meeting content.
4. Explain dependency changes and permissions. Keep external content untrusted and preserve consent gates. Submit focused changes with tests, docs and any remaining limitations. For security issues follow SECURITY.md.

The Windows packaging workflow tests startup and installation on GitHub-hosted Windows. It does not certify a physical user's microphone, graphics drivers or meeting provider. Do not mark those gates complete based on CI alone.
