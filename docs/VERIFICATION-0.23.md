# OpenPresence 0.23 development evidence — 2026-12-13

Started from a clean latest `main` at `5d9f490cb90695caa34b7c035a83fac06efc1828` (the v0.22 handoff). Inspected AGENTS.md, project quality guidance, DESIGN.md, ACCEPTANCE.md, HANDOFF.md, root roadmap/architecture and existing source/tests before editing. No standalone original master specification was present; do not present a reconstructed document as that original.

## Implemented

- Fail closed after uncertain meeting transport failures/timeouts: attempt departure, discard queued side effects, retain an unconfirmed-departure gate. Stop-request cancellation cannot cancel cleanup. Active command cancellation leaves; queued cancellation is skipped. Whitespace in participant names is normalized before appending `(AI)`.
- Owner attestation explicitly covers all participants; invitation edits clear it. Withdrawal disables participation and leaves, including delayed join-response ordering. This is controlled-fixture evidence, not independently verified participant consent.
- Windows native tray open/hide/quit and opt-in Ctrl+Alt+O to reopen, without a keyboard hook, microphone or meeting action. Missing tray/conflicting shortcut preserve access. Closing still quits; hiding does not end an active meeting.
- Replaceable LGPL tray source/licenses, Pillow/six notices, committed npm lock and script-free npm CI installation. Fixed Windows UTF-8 decoding in browser fixtures.
- Raised vulnerable dependency floors and upgraded the local project environment. Synthetic backup exported with cryptography 46.0.5 remains restorable after the 51.0.1 update. Root benchmark/roadmap/contribution files already existed; updated them and replaced stale architecture descriptions.

## Local checks

- Initial lifecycle regression: three new tests failed before the repair, then passed. Expanded tests cover active/queued cancellation, transport/timeouts, repeated/cancelled stop, visible AI name normalization, native hotkey conflict/dispatch/cleanup and desktop notice/version guards.
- Full Python suite: **182 passed, 5 skipped** on Windows. Skips: strict opt-in native timing and four absent optional native codec cases. After the final dependency/fixture changes, **16 focused tests passed**. New Starlette emits a non-failing TestClient HTTPX deprecation warning; migration to its suggested client remains separate.
- Node tests: **24 passed**. JavaScript syntax and `git diff --check` passed. Renderer rebuilt and actual bundled-input notices collected.
- Chromium scripts passed: offline_ui, profile_ui, aster_ui, voice_ui, delegation_ui, presence_ui, camera_ui. After the dependency update, offline/profile/delegation were rerun successfully. They use controlled meeting/model/STT/camera fixtures, with actual browser rendering/recording and Windows-generated speech as applicable. No physical microphone, camera driver, GPU model or live call claim. Meeting consent panel screenshot inspected; desktop/narrow layout checks passed, and profile checks include light theme.
- `scripts/native_desktop_smoke.py`: actual local Windows WebView2 app, real tray, hide and restore via a synthetic Windows hotkey message, real registration conflict/release tests, and shutdown passed. Not a physical keypress or clean-machine/installed-GUI certification.
- Windows SDK native SAPI helper compiled. The explicit strict timing test **failed**: 22050 Hz, 4698 ms PCM, zero events/poses. It remains unresolved; the preview retains clearly identified amplitude fallback.
- Local PyInstaller portable builds completed, with real loopback authentication/speech PCM and presence of replaceable tray source/licenses verified by packaged smoke. The final dependency rebuild and packaged smoke passed before pushing; no signed installer claim is made from local compilation.

## Advisory and license checks

- Initial resolved core audit: cryptography 46.0.7 had seven reported advisory entries including duplicate identifiers. Existing installed HTTP/document/image packages also had advisories; final HTTP telemetry inventory exposed two more entries before its update. This is package advisory data, not evidence of exploitation of this app.
- Final exact installed core/document/Windows desktop inventory: **32 packages, zero known advisory entries**, using pip-audit against explicitly enumerated pinned dependencies with `--no-deps`. See `docs/audits/installed-windows-0.23.{txt,json}`. Core fresh-resolution audit also passed after the cryptography floor repair. This inventory is neither a cross-platform/full-build lock nor an audit of optional model/container runtimes.
- npm production audit: zero known advisories. Audits are point-in-time checks, not complete security certification.
- Reviewed pystray LGPL source/notice obligations and kept the library outside the frozen archive. Pillow MIT-CMU and six MIT texts are collected; complete transitive distribution compliance remains a gate. Full locally installed OpenAI engineering and Anthropic design skill instructions/licenses reviewed; no hooks executed, no upstream text redistributed here. See SKILLS.md and SECURITY-REVIEW-0.23.md.

## Remote and remaining gates

Code commit `9aea6d0ec7eca72b0853c7cb91319ae8fb20f349` was pushed to main after a fresh remote-head check, without force or concurrent-history overwrite. Fresh GitHub checks passed:

- [Regression tests, run 49124826011](https://github.com/ThimuthN/OpenPresence/actions/runs/49124826011): Windows 182 passed / 5 skipped; Linux 180 passed / 7 skipped. Node 24 passed on each platform. All seven Linux browser scripts passed with controlled fixtures. Both platforms report the non-failing Starlette TestClient deprecation warning.
- [Windows portable/installer preview, run 49124825911](https://github.com/ThimuthN/OpenPresence/actions/runs/49124825911): build, installation, authenticated service/speech, installed replaceable source/notices, uninstall and data preservation passed. Artifacts are available as OpenPresence-Windows-portable-preview and OpenPresence-Windows-installer-preview. These checks are not installed GUI/physical-device certification.
- [Full VRM renderer smoke, run 49124825897](https://github.com/ThimuthN/OpenPresence/actions/runs/49124825897): passed. This uses the bundled asset/software rendering; no new premium asset was added.

The follow-up documentation commit records these observed results. No release tag, signature or production certification is implied.

No consented Google Meet/Zoom/Teams invitation was supplied. Do not join arbitrary meetings as a workaround. Real admission/transcript/speech/chat/mute/leave, supported bot camera, licensed premium humanoids, full-duplex streaming STT/echo/barge-in, physical GPU/microphone/key/device tests, independent live agent inference, optional-runtime installed onboarding, clean-machine GUI/accessibility, production signing and complete security/distribution review remain open.
