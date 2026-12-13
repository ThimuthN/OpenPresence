# Contributing to OpenPresence

Read AGENTS.md, DESIGN.md, SECURITY.md, ACCEPTANCE.md and the current ROADMAP before opening a change. Keep the core runnable without cloud accounts, paid APIs or mandatory optional runtimes.

1. Use Python 3.11 or 3.12 in an isolated virtual environment. Install `requirements-dev.txt`. Node.js 22 is used for JavaScript tests. Install Chromium/Playwright and system speech for browser regression tests.
2. Write a failing regression test where practical. Run `python -m pytest -q`, `node --test tests/*.test.js`, `node --check web/app.js`, and the relevant `PYTHONPATH=. python tests/*_ui.py` scripts individually. On Windows use PowerShell's `$env:PYTHONPATH='.'` for the same scripts. See the GitHub Actions workflow for complete commands and Chromium setup.
3. Review loading, empty, error, cancellation, keyboard and narrow-layout states. Verify externally visible claims with actual evidence; label fixtures as fixtures. Never upload credentials, personal data, unlicensed model weights or private meeting content.
4. Explain dependency changes and permissions. Keep external content untrusted and preserve consent gates. Submit focused changes with tests, docs and any remaining limitations. For security issues follow SECURITY.md.

The Windows packaging workflow tests startup and installation on GitHub-hosted Windows. It does not certify a physical user's microphone, graphics drivers or meeting provider. Do not mark those gates complete based on CI alone.

## Reproducible renderer and Windows preview

Use `npm ci --ignore-scripts --no-audit --no-fund`, `npm run vendor` and `python scripts/collect_avatar_notices.py`. Commit intentional package-lock.json changes. The Python requirements remain version ranges; do not call the full build reproducible yet.

For native source checks, install `requirements-desktop.txt` and run `python scripts/native_desktop_smoke.py` on an interactive Windows desktop with WebView2. It opens the real app, checks tray/hide/restore via a synthetic Windows hotkey message, then closes it. It does not test a physical keypress, microphone, GPU model or live meeting.

Before freezing Windows builds, run `python scripts/collect_desktop_sources.py`. The checked-in build script and workflow exclude pystray from the frozen module archive and copy its unmodified Python source and GPL/LGPL license texts into `_internal/pystray`, with desktop dependency notices in `_internal/THIRD_PARTY_DESKTOP.txt`. Keep this directory replaceable and include it in every distribution. Users may edit/replace the compatible library and restart, or rebuild OpenPresence with a compatible installed replacement. Review version/license changes before changing the pinned tray dependency. The standard collector rejects unreviewed versions. See THIRD_PARTY_NOTICES.md; complete distribution/legal review remains a release gate.
