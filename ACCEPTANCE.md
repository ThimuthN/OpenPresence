# Acceptance gates for v0.32.0

## Local privacy and speech follow-ups

- [x] Verify Windows protection of document text, titles, tasks and cached vectors with legacy import, tamper rejection, keyword and semantic retrieval, password backup and restore. Reopen a disposable database in the packaged app.
- [x] Exercise the headphone audio worklet with simulated interruptions in Chrome and the delayed fallback in isolated browser tests. Check resumed speech invalidates a preview.
- [x] Render and inspect revised human faces at rest and in speech. Verify all 15 looks and wardrobe on the RTX 3060 Ti. Check the first selected look matches the saved profile on startup.
- [ ] Test clean PC startup, large legacy migration, physical headset noise and echo, subsecond replies, low-power graphics and independent visual review. Independent meeting admission and trusted publisher signing remain open.

## Simple balance corrections

- [x] Test decimal subtraction, a revised expense, overspending, unrelated turns, conflicting units and rejection of generated allocations containing figures.
- [ ] Verify corrections with a physical microphone, including decimals and recognition errors that change a currency or number.

## Voice continuity and model loading

- [x] Simulate speech over playback in headphone mode in the Windows package, measure both channels in three runs and verify the interrupted question is recognized and answered.

- [x] Exercise v3 local text cancellation before reading output and partway through a reply, confirm worker identity and isolate follow-up text across two Windows package runs. Verify fallback for older workers and invalid reset responses.
- [x] Check local staging against the pinned archive and model on drive I, including tests that reject a modified model despite a receipt beside the source file.

- [x] Internal Windows Studio preview on an RTX 3060 Ti with the pinned converted graph. Exercise all 16 voices, test CPU retry on a simulated driver failure and record two questions through a simulated mic with the 4B model loaded.
- [ ] Verify the optional accelerator across different GPUs, constrained VRAM, device loss, repeated cold starts, physical interruption, voice quality and redistribution rights before general availability.

- [x] Reproduce inter-sentence gaps on a packaged GPU build. Check local CPU synthesis, adaptive buffering, private voice follow-ups and consented direct-room playback with a simulated mic. Measure model verification separately from first response.
- [ ] Subsecond private conversation, repeated fresh-install performance on slow USB drives, interruptions on physical hardware and external provider calls remain open.

## Protected memory and startup

- [x] Introduce yourself, retain an unsent draft across a large paste, review unchecked excerpts, compare an existing memory, reject stale replacements atomically and recall approved details after restarting the bundled app.
- [ ] Verify first-time setup and permission prompts with new users on clean Windows systems, including low-memory PCs and machines without dedicated graphics.

- [x] Windows DPAPI migration for existing personal facts and conversation snapshots, scope mismatch, corruption, portable restore and a packaged recall test on a copied fixture.
- [x] Model verification progress and digest mismatch tests. Automatic private drafting, visible AI consent and teardown tested in a direct call. Mock engine lifecycle covers Google Meet, Teams and Zoom.
- [ ] Repeatable cold launch, subsecond private speech, continuity under resource pressure, physical headset conversation, independent provider calls and trusted production signing. Keep human approval before meeting speech.

## Follow-up on main

- [x] Regression coverage for an English weekday query, zero-overlap exclusion, an edited note, explicit memory summaries and three-sentence Studio segmentation.
- [ ] Validate guest speech continuity under CPU contention, repeated cold launches, physical audio and response latency across a larger sample.

- [x] Test opt-in saved facts, authenticated access, profile isolation, edit, forget, encrypted restore, erasure and exclusion from non-bundled chat. Test the private memory picker in a local direct call and recall after restarting the application.
- [ ] Evaluate corrections, conflicting or stale facts, indirect references, other languages, retention expectations and unsolicited disclosure before considering broader memory automation.

- [x] Reproduce and test microphone reuse after a normal headphone reply. Verify no extra request on silence, track cleanup on Escape, bounded recognition on longer questions and authenticated Kitten preparation.
- [ ] Check short overlapping words right at the end of playback with real headphones and a physical microphone. Verify first syllables, false triggers, noise and playback bleed.

- [x] Test a hands-free follow-up in the Windows preview with synthetic speech, real recognition, resident Qwen3 4B and Studio output. Test interrupted generation separately in Chromium with controlled responses. Check that the next turn retains the question and excludes the partial reply.
- [x] Verify solo Zoom browser sharing with tab audio selected. Recover from a disconnected controller, approve a private draft, check speaking and caption clearing, stop sharing and end the meeting.
- [ ] Verify conversational accuracy across varied corrections and timing questions. Repeat cold starts under load and measure acoustic response time and interruption accuracy with physical devices.

- [x] Exercise presenter tab sharing with presentation audio enabled in an actual solo Google Meet. Check private draft, approved playback state, caption clearing, stop sharing and leave. Test restored presenter dictation separately with synthetic capture.
- [x] Test local pause recognition on a two-part voice question, invalidate the earlier result on resumed speech and measure the complete audio gap.
- [ ] Reach a repeatable sub-second end-to-end response. Verify independent reception on Meet and Zoom and test a live Teams session. Solo presentation does not establish a bot participant or inbound meeting transcription.

- [x] Test local private auto-drafts, opt-in voice interruption and manual interrupt from the guest, media release, and fresh approval for follow-ups. Verify a split Studio answer over WebRTC and check connected-meeting voice drafting with a simulated provider.
- [ ] Measure physical microphone interruption onset and remote silence on two machines, including noise, echo and overlapping voices. Verify admission, transcription, speech and departure with consenting hosts on Meet, Teams and Zoom.

- [x] Check direct voice questions after consent, guest transmission on pause, organizer-only drafting, review before sending as a separate choice, typed fallback and cancellation on removal. Verify call speech still requires organizer approval.

- [x] Test the opt-in resident 4B worker on Windows with GPU and CPU. Verify three approved answers in one direct call, test malformed frames, early cancellation and long-prompt fallback, and measure readiness separately from response time.
- [ ] Repeat after reboot and on a second device. Measure physical microphone to speaker latency, power, long-session GPU contention and cancellation during playback before enabling by default.

- [x] With synthetic input and fixture recognition, confirm the installed guest can dictate only after admission with the call mic off, edit before sending, and cancel on AI removal. The standalone guest page retains typed questions. Inspect both layouts at 1440 × 900 and 390 × 844.

- [x] Show the organizer and guest consistently on both sides. Exercise private dictation with the call mic off, keyboard approval, withdrawal, and stale-question clearing. Inspect desktop and narrow layouts.
- [x] Check model readiness only after the voice worker confirms GPU warmup. Test cancellation during preload, hung and malformed workers and status privacy. Repeat a packaged local call with synthetic speech input and actual recognition, drafting and approved remote audio.
- [x] Check all four revised faces with the software renderer, including closed lips, rounded vowels and smiles. Refresh chooser portraits.
- [ ] Resolve the [long model load and response times](BENCHMARKS.md), verify on physical microphones and repeat with two people on separate machines. The external service, accessibility and distribution gates below remain open.

## Original 0.32 checks

- [x] Open all 15 looks in the packaged chooser, verify preview and selection, return to Cat and save. Inspect the four new face rigs in motion and at rest.
- [x] Verify the Windows weight receipt across the app and voice interpreters. Test changed files, cancellation and repeat directions. Measure the GPU path separately from end-to-end latency.
- [x] Run a direct call between two isolated browser contexts with a synthetic question, local recognition, local drafting, explicit guest consent, host approval and audio recorded at the guest. Check removal and clearing of private context.
- [ ] Resolve long cold loads and sporadic long draft waits on external storage. Repeat with a live mic, speakers, acoustic interruption, human listening review and native phoneme timing.
- [ ] Test the tunnel with a separately provisioned host. Complete a consented call on each live provider. Verify joining, late participants, bidirectional spoken answers, removal and teardown.
- [ ] Clear the previous distribution and clean-machine gates before shipping.

## 0.31.0 history

- [x] Verify the optional model and tokenizer against the pinned SHA-256 values. Run all four Voice Design presets on an RTX 3060 Ti. Compare chunk sizes on the same lines. See [benchmarks](BENCHMARKS.md).
- [x] In the Windows preview, save and recover per-character directions, stop a sample and play three local model answers. Exercise overlapping preparation and cancellation.
- [x] In local test contexts, capture a WebRTC guest’s approved answer and a separate presenter tab’s output. Use synthetic questions, visible AI identity, explicit consent and reviewed speech.
- [ ] Repeat on other GPUs and a clean Windows account. Measure cold load, speaker drift, device-level interruption, echo and microphone round-trip latency. Address long startup and draft delays.
- [ ] Verify on separate devices and in real Google Meet, Teams and Zoom rooms with consenting hosts. Cover identity, roster changes, provider audio, cancellation and departure. Joinly uses its own voice.
- [ ] Check native phoneme timing for the new engine, installation, accessibility, licensing, independent security review, code signing and update integrity before public distribution.

## 0.30.0 history

- [x] Audition, stop, cancel, save, reload and reset character choices in a local Windows preview. Confirm a single opening across two genuine private model replies with Kitten Nano audio. Exercise missing voices and the older four-voice pack with controlled fixtures.
- [x] Render revised Human, Presenter, Anime and Humanoid faces, regenerate their chooser images and rerun local character and call scenarios.
- [ ] Compare voice blends, names and expressions in blind listening and viewing tests. Measure first audible sound and interruption on real devices with simultaneous inference. Verify phoneme timing for each engine.
- [ ] Recheck physical microphones, echo, native screen sharing and provider audio. Confirm visible AI identity, admission, explicit consent, late arrivals, withdrawal and departure in actual Google Meet, Teams and Zoom calls.
- [ ] Check clean installation, accessibility, model and recording rights, redistribution notices, security and signing before publishing a binary.

## 0.29.0 history

- [x] Windows test build recognized a generated spoken question, drafted from selected facts with a local model and delivered the approved answer to the remote WebRTC track on the same PC.
- [x] Separate [AI presenter](docs/PRESENTER.md) tested locally with a private controller, review, approved audio and captions. Admission and controller loss tested against controlled engine responses.
- [x] Human styles, expressions and interruption checks passed in Chromium on an RTX 3060 Ti and a software renderer.
- [ ] Verify sound and screen privacy through each provider, then test the separate visible bot in actual Meet, Teams and Zoom calls. Include late arrivals, owner closure, withdrawal and confirmed departure.
- [ ] Test real microphones, natural overlapping turns, echo, interruption and recovery on two devices. Measure end-to-end response time. Confirm phoneme timing for each speech engine.
- [ ] Verify native sharing, accessibility, clean installation, third-party licenses, production security and signing before distributing any new binary.

## 0.28.0 history

- [x] Two independent Chromium sessions on one Windows machine established a direct call, declined and then accepted the assistant, displayed the remote character, delivered an approved reply, removed the AI and left. See [direct call setup](docs/DIRECT_CALLS.md).
- [x] Private Windows Studio build answered a typed question from host-selected Today details via local inference. Guest received the approved text and audible speech. Fixture and delayed-operation tests cover additional failure paths.
- [x] Preview, keyboard navigation, cancellation, persistence, narrow screens and fallback in the 15-look chooser. Verified outfit changes and a separate professional call look. See [measurements](BENCHMARKS.md).
- [ ] Verify across two physical machines with separate users and real microphones. Test echo, revocation mid-sentence, disconnects, network isolation, accessibility and guest file delivery. Measure latency and audible interruption with headphones and speakers.
- [ ] Verify an actual consented external meeting and visible bot on each supported provider. Continue work on natural conversations, high-fidelity faces, gesture variety and timed phonemes in Studio.
- [ ] Complete security and licensing review, clean-machine tests and signing before public binary distribution. Earlier open items carry forward.

## 0.27.0 history

- [x] Fresh Windows QA library starts with Ink, Heart and Qwen3 4B. Existing saved profiles retain their selections. Source installs, lighter Starter and system voices remain supported.
- [x] Local rendering and inference on RTX 3060 Ti, actual Studio synthesis in four voices, Windows SAPI timing with native assertions required, and browser/mobile regressions. See [measurements](BENCHMARKS.md).
- [x] Private frozen build with local tiny.en transcribed synthetic inputs. A spoken pause during playback stopped the microphone without submitting a second model request. Typed conversations reached actual streamed text and audible replies.
- [ ] Validate speech onset, reliable follow-ups, English pronunciation, quiet rooms and speaker echo on physical microphones. Studio has no strict phoneme timing. No general full-duplex certification.
- [ ] Release review of optional model packs and recognition binaries, signed software, clean system install and independent security assessment. Keep the private QA folder local.
- [ ] Art and animation review for the whole character lineup, especially human and mythical models. Live meeting lifecycle with informed participants remains open.

## Historical v0.26.0

- [x] Final code [3355600](https://github.com/ThimuthN/OpenPresence/commit/3355600aa7e80cd06b4243e662d2f0c239156a54) passed [Linux and Windows regression](https://github.com/ThimuthN/OpenPresence/actions/runs/49136659430) and [Windows packaging, installed assets, uninstall and data preservation](https://github.com/ThimuthN/OpenPresence/actions/runs/49136659382). The two-task browser check verifies that the draft begins at the top and fits without clipping.
- [x] GitHub commit c934451 passed [Linux and Windows regression](https://github.com/ThimuthN/OpenPresence/actions/runs/49136255613), [native Windows timing](https://github.com/ThimuthN/OpenPresence/actions/runs/49136255594), [full renderer](https://github.com/ThimuthN/OpenPresence/actions/runs/49136255584), [standard installer and uninstall](https://github.com/ThimuthN/OpenPresence/actions/runs/49136255612) and [real Joinly capability negotiation](https://github.com/ThimuthN/OpenPresence/actions/runs/49136255539). The last check did not enter a meeting.
- [x] Local Windows regression with 216 Python tests and 28 Node tests. Ten browser scripts passed. The final voice change was retested with the voice, offline, daily and profile browser scripts.
- [x] Agent-specific checklist, due reminders, snooze, reviewed draft, saved data erasure, backup restore and mobile layout. Tested with SQLite, real HTTP and Chromium.
- [x] Windows x64 Starter with verified llama.cpp and Qwen3 0.6B. Packaged response, speech, 3D profile persistence and Escape tested locally. See BENCHMARKS.md.
- [x] Native visemes on the Windows test PC. Real 16 kHz PCM and engine-reported byte offsets passed the strict test with Microsoft David Desktop.
- [x] Reported-roster changes and malformed responses trigger departure in controlled meeting tests, including local HTTP.
- [ ] Obtain an authorized multi-person meeting, verify visible bot identity and each person's consent, verify actual admission, speech, withdrawal, reconnect and confirmed departure.
- [ ] Physical microphone, speakers, echo handling, native phoneme accuracy across voices, hardware camera and larger-model stability.
- [ ] Independent security, licensing, accessibility, clean-machine installation, code signing and distribution review.

## Historical v0.25 checkpoint

- [x] GitHub code commit 16983c0 passed Linux/Windows regression 49132378914, 3D studio and VRM smoke 49132378838, Windows installer and uninstall smoke 49132378832. The extracted local package completed GPU-backed chat to speech and manual Escape. See BENCHMARKS.md for limits.

- [x] Real Windows Chromium WebGL 2 on RTX 3060 Ti with speech playback. Vulkan Qwen3 0.6B served through the loopback app. See BENCHMARKS.md for scope.
- [x] Six original 3D character choices, profile persistence and mobile layout. Seven rendered styles with five mouth poses in SwiftShader. Windows extracted ZIP verified with 3D profile reload and PCM.
- [ ] Strict native Windows timing still fails locally (4,698 ms WAV and zero events). Other open gates include physical microphone, echo and barge-in, live meetings, virtual camera hardware, larger-model VRAM and recovery tests, signing and production audit.

### Prior v0.24 checkpoint

- [x] Portrait and footer separation at 320 and 390 CSS pixels with a long assistant name.
- [x] v0.24 code c1627a6 passed GitHub Linux/Windows regression 49127630363, full VRM smoke 49127630325 and Windows portable, installer, installed service and uninstall checks 49127630412.
- [x] Local Windows Chromium, FastAPI and SQLite saved and restored a personalized human avatar after switching agents. Reduced-motion centering checked. Original SVG art, no biometric input.
- [x] Local Playwright session with Qwen3 0.6B Q8_0 on CPU via llama.cpp streamed a real reply. One prompt failed instruction following. This narrow smoke does not establish model quality.
- [x] Local unsigned Windows portable build passed packaged authentication, PCM and tray file checks.
- [ ] Physical mic, echo and interruption latency, strict Windows native timing, live meeting admission and departure, distribution security and signing remain open.

## Verified with real code or controlled fixtures
- [x] Core loopback HTTP and local-only security checks.
- [x] Real local HTTP inference stream contracts, bounds and completion markers (test model fixtures, no real LLM).
- [x] Real OS-generated WAV and browser playback/amplitude lip-sync.
- [x] Original animated vector character picker; bundled 3D Aster CPU-rendered mesh and morph changes in Chromium.
- [x] Persistent independent agent profiles, scoped lexical retrieval and reference excerpts, explicit chat snapshot save/restore/delete, text/Markdown/PDF/DOCX preview tests.
- [x] Browser profile/knowledge/saved-chat flow through real FastAPI/SQLite bridge, deterministic model fixture.
- [x] Meeting invite/consent, source-reviewed Joinly contract, passcode/mute/chat/interruption, failed leave warning, stale draft guard, local-only opt-in addressed-question drafting; controlled meeting fixtures only.
- [x] Initial dark/light and narrow-width browser checks; syntax tests.
- [x] Optional local neural TTS contract/WAV tests (fake inference fixture); desktop host lifecycle/fallback tests (fake GUI host).

- [x] Incremental phrase queue: ordered early TTS, cancellation and error propagation; actual Chromium playback with synthetic input and deterministic model fixture.
- [x] Opt-in half-duplex voice mode: actual MediaRecorder, synthetic speech/silence, local-only guard, track release and restart/stop checks; STT fixture.
- [x] Scoped external-agent REST pairing, transcript permission, scoped review inbox, expiration/revocation and no owner-token bootstrap without launcher secret; Chromium/FastAPI controlled meeting flow.
- [x] Read-only local character presentation: real Chromium BroadcastChannel, waveform-driven mouth changes and disconnect timeout; no camera or audio routing.
- [x] Active/queued meeting command cancellation and disconnect-state regression.

- [x] Local embedding HTTP contract, semantic synonym retrieval with deterministic vectors, scope and response limits (actual model unverified).
- [x] Four-client pairing capacity, per-client scope and revocation, owner queue and browser multi-agent review.
- [x] Stdio subprocess legacy/modern MCP tool discovery and calls with controlled meeting engine; no required FastMCP for this bridge.
- [x] Microphone selection in synthetic browser recording, live character previews and native character-window contract fixture.
- [x] Stale meeting draft race during knowledge retrieval.

- [x] Durable agent-scoped semantic vector cache, model-revision invalidation, clear/delete and concurrent-clear tests (controlled HTTP embedding fixture).
- [x] Local model-download API allowlist, consent, streamed progress and completion tests (controlled Ollama HTTP fixture).
- [x] Chromium avatar RGB compositor through authenticated backend to controlled camera sink; consent, stop, stale frames and session boundaries.

- [x] Authenticated encrypted backup export, password/tamper checks, transactional restore as a new agent, bounded upload and actual browser file download/restore; per-agent saved-chat expiry and bulk data erase.
- [x] Local eSpeak-generated audio with engine phoneme timestamps, browser audio-clock mouth shapes, bounded metadata and fallback; shared pose contract for presentation/camera.
- [x] Source launcher requirements fingerprint and repair tests; changed or missing dependencies trigger setup.

- [x] Authentication and bounded body handling before JSON/multipart parsing, including oversized chunked requests and invalid lengths.
- [x] Manual interrupt-and-listen cancels pending speech and starts a fresh recording; actual Chromium synthetic-audio regression.
- [x] Original Sage vector character with expressions and presentation/camera support; actual browser rendering.
- [x] Agent-specific saved companion voice, rate and speak preference; SQLite isolation and backup/restore.
- [x] Built-in bounded stateful Joinly HTTP client with negotiated session headers, SSE/JSON response matching and fail-closed invalid handshake tests using an actual controlled HTTP server.

- [x] Consent-gated synthetic local inference check, no private data or key, real controlled streaming HTTP test and browser results display. Real model and GPU performance still unverified.
- [x] Destination-bound UI credential clearing, untrusted retrieved text kept out of the system prompt, transcript normalization that prevents multiline text from creating extra speaker turns.
- [x] Owner-only display-name participant list through the bounded meeting HTTP contract; optional rolling transcript refresh and explicit plaintext export; Chromium UI verification with controlled engine.

- [x] Experimental session-only headphone interruption: sustained amplitude gate, short-noise and stale-sample rejection, reuse of the active stream for a new recording, Escape/navigation cleanup, and actual Chromium synthetic-audio regression. Physical microphone/echo accuracy unverified.

- [x] Review-only local meeting brief, consent and endpoint validation, output budget, stale-session rejection, editable notes and actual browser download/clearing; controlled engine and model fixtures.
- [x] v0.12 GitHub-hosted Windows portable EXE and per-user installer build, install/startup/uninstall/data-preservation smoke checks; Linux/Windows regression workflows passed.

- [x] Non-blocking first-use setup guide, authenticated CPU/RAM/data-volume/NVIDIA inventory and bounded local Ollama probe; explicit model selection/download preparation and actual Chromium fixture regression.
- [x] v0.13 remote Windows installer and Linux/Windows regression workflows passed.

- [x] Agent-specific machine-local inference presets, authenticated validation and isolation, explicit saved external endpoint activation and credential clearing, backup exclusion; Chromium profile flow.
- [x] No-join meeting compatibility preflight: bounded MCP discovery and schema checks, consent, lifecycle lock, malformed/repeated cursor tests, browser status feedback. Controlled engine fixture; actual upstream CI separately required.
- [x] v0.14 real CPU Ollama 0.40.21/Qwen3 0.6B inference, app stream completion and actual eSpeak timed WAV synthesis, GitHub run 49083563957. Single synthetic measurement, not GPU, STT or conversational latency.
- [x] v0.14 Windows/Linux regression and packaged Windows installation/startup/uninstall smoke passed.

- [x] Actual upstream Joinly v0.5.4 no-join contract smoke passed (run 49084392696); stateful MCP negotiation, required advertised tool input schemas and transcript resource. Pinned tested image digest. No live admission or audio test.
- [x] v0.15 remote Windows installer and Linux/Windows regression passed (runs 49084392663 and 49084392773), before optional renderer refinement.
- [x] VRM pre-parser validation for file, geometry, object and external-reference bounds, with four new Node tests. Full loader/WebGL and broad external avatar compatibility require separate runtime evidence.

- [x] Bounded speech execution slots with cancellation/failure retention, encoded and decoded input format/duration guards, safe API errors, and predicted Kokoro duration-to-viseme mapping (controlled fixtures; optional native codec tests run separately).

- [x] Actual Kokoro and Faster Whisper CPU round trip, native audio codec and duration guards; run 49102240582.
- [x] v0.16 Windows installer and cross-platform regression passed (49102240541, 49102240590).
- [x] Windows SAPI viseme metadata parser and isolated worker contract; native window cancellation and threaded callback regressions. Actual Windows timed speech and GUI require separate verification.

- [x] v0.17 actual neural-runtime CI passed (49102964830).
- [ ] v0.17.1 Windows timing repair and installed-executable speech check: verify fresh Windows CI. v0.17 native timing failed; do not claim success.

- [x] Owner-scoped task assignment, stale revision protection, single reviewed response per task, pending-review guard and real Chromium owner workflow; controlled meeting fixture.
- [ ] v0.17.1 Windows native timing rerun failed (49104108797, 49104108783), 33 events rejected. Full diagnostic evidence and a fresh passing Windows run are required.

- [x] Whole-turn recent context budgeting and explicit retained-history notice, bounded request/save contracts and actual Chromium long-chat regression.
- [ ] v0.19 Windows native format repair: v0.18 rejected native timestamps outside the WAV duration (last 5442 ms versus WAV 4698 ms). Strict SAPI and installed-service tests still required.

- [x] App-local keyboard shortcuts for message and studio; controlled Chromium focus tests.
- [ ] v0.20 native Windows SDK byte-offset worker: strict unit and packaged speech tests must pass remotely; v0.19 native format repair failed.

- [x] Shared nonblocking app-owned model response/semantic/download admission, explicit stream closure, cancellation/error cleanup and owner diagnostics; controlled contention tests.
- [ ] Native SAPI timing remains experimental: v0.20 compilation error fixed (b71b6bb), native worker generated WAV but zero events (49117811297). Separate strict Windows timing workflow must pass; core preview tests permit clearly identified amplitude fallback and require valid PCM.

- [x] Explicitly permitted local one-shot paired agent worker, fixed loopback model allowlist, assigned-revision check before and during generation, transcript permission, owner-only review, stale/revoked/duplicate rejection, actual CLI subprocess and Chromium/FastAPI fixture tests.

- [x] v0.21 Windows preview and regression passed (49118492627, 49118492605); installed executable generated 4699 ms audio with explicit amplitude fallback. Strict native timing job failed (49118492600).

- [x] v0.23 controlled meeting uncertainty/cancellation regressions; queued speech/chat discarded, cleanup survives cancelled stop requests. Chromium consent withdrawal, invitation changes and delayed join/leave ordering. Owner attestation is not independently verified participant consent.
- [x] Actual local Windows WebView2/tray/hide/restore smoke, synthetic WM_HOTKEY dispatch, real registration conflict and cleanup. No physical keypress, installed GUI, microphone, model or live call involved.
- [ ] Local strict SAPI timing test failed again: compiled native worker, 4698 ms PCM, zero events/poses. Keep the strict gate unresolved.

- [x] v0.23 code commit 9aea6d0: Linux/Windows regression 49124826011, Windows portable/installer and installed-service/source/notices/uninstall checks 49124825911, full VRM smoke 49124825897 all passed. Unsigned preview only; physical devices, live calls and strict native timing remain open.

## Open release gates
- [ ] Real GPU/CPU model inference benchmark, memory/latency and OOM recovery on target hardware.
- [ ] Physical microphone, target-machine neural/LLM tests, full-duplex streaming STT and natural barge-in, physical device selection.
- [ ] Full external VRM renderer, official asset validation, phoneme timing on Windows/neural voices, more refined customizable human avatars, GPU/CPU benchmarks.
- [ ] Authorized live Google Meet, Zoom and Teams admission/transcript/speech/chat/mute/leave tests; physical virtual camera compatibility and direct animated bot camera transport.
- [ ] Actual third-party MCP interoperability, broader least-privilege integrations, real semantic model and index performance, live-storage encryption, broader retention policy, multi-agent speaking coordination, human approvals for all tool actions.
- [ ] Actual physical Windows UI and clean-machine installation, optional dependency/model onboarding, actual native overlay/tray/shortcut controls, cross-platform release.
- [ ] Full keyboard, contrast, assistive-tech, responsive, performance, real browser-server and security audit.
- [ ] Dependency lockfiles, supply-chain and model/asset license review, signed release. Remote v0.12–v0.15 core CI passed; optional renderer changes must be checked separately.

- [x] Actual Three-VRM loader with bundled Aster, software WebGL, expression changes, cleanup and zero external requests (49084789370).
- [x] v0.15.1 Windows build with bundled renderer and notices, packaged/installed service and uninstall/data-retention checks passed (49099168246); cross-platform regressions passed (49099168108).
