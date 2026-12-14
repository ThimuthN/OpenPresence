# OpenPresence 0.32.0 developer handoff

## Windows privacy, voice and face checks

The current Windows build migrates legacy document titles, bodies and task titles inside the normal transaction. The first open can take longer for large libraries. Keep a password-protected backup before opening a real library or moving profiles. Check SECURITY.md for metadata exclusions. To verify persistence without opening personal data, point OP_MEETING_PACKAGE at a trusted conversation build and run `python tests/private_package.py`. It uses a fresh temporary database, checks three process launches and needs no physical mic.

Headphone interruption keeps the delayed recording as fallback. In supporting browsers an audio worklet holds a local 600 ms ring and begins forwarding PCM only after the existing gate triggers or a buffered turn is handed off. Recognition can begin during silence. Periodic previews are bounded by the existing turn limit. Resumed speech invalidates an earlier result. Verify the new headphone-capture.js file ships beside voice-turn.js. The ordinary voice and meeting paths retain their previous endpoint rules.

On startup, resolve the stored profile before rendering a character. The initial config fallback is only used if no profile was applied. Run npm run vendor after editing the human rig. The face now receives up to two samples per axis within the same 1024 pixel cap. Check frame pacing on integrated graphics. Human approval before public speech remains mandatory under AGENTS.md. Check actual guest admission in consented provider rooms before claiming integration.

## Spoken corrections in private chat

Reproduce the earlier over-allocation with a stated budget, a single expense and a request to plan the remainder. In the bundled private chat, explicit English requests with a supported currency now go through decimal subtraction. The first sentence reports the balance. For positive balances the model can suggest a qualitative next step, with a fallback question if it produces figures. This is a narrow guard, not a general verifier. No ledger is stored. Only adjacent explicit user corrections can replace the expense. Model replies, retrieval excerpts and saved notes supply no amounts. Ambiguous or unsupported requests still go to ordinary chat.

## Interrupting local inference

Opt-in headphone interruption now checks a louder continuous input over 120 ms alongside the existing 200 ms detector. An isolated spike or a large gap between observations must not pass the fast check. The microphone is still opened only during explicitly enabled hands-free operation. This is an amplitude detector. Verify keyboard noise, coughing and unintended interruptions with real hardware before changing the default.

Build the v3 text worker with the matching Python client. During decoding the client can send a zero-length request. The worker finishes its current batch or token, clears the context and sends the end frame before acknowledging the reset. The client discards any remaining frames under the same request lock. An invalid acknowledgement or a reset taking longer than 1.5 seconds discards the process. Older workers keep the previous shutdown behavior. Only a local follow-up during reset may wait for it. Other concurrent work still encounters the admission limit.

To check an isolated 4B preview with `httpx` and `psutil`, set `OP_MEETING_PACKAGE` to the executable and run `python tests/interrupt_package.py`. Test speech separately. Do not infer microphone latency from token measurements.

When installing the verified runtime directly on the destination PC, add `--local-install` to the normal `scripts/pack_starter.py` command. This records the original SHA-256 check against the freshly staged file on supported NTFS volumes. Omit the flag for distributable archives. Never transplant verification receipts between machines. The installed launcher still needs `--conversation` for the quick check. This does not eliminate copying, hash verification during setup, driver initialization or reading the weights into memory.

## Optional Studio acceleration on Windows

This is an internal preview. Keep the standard CPU build for users without validated graphics support. In a separate build environment use `onnx==1.20.1` with the verified Studio data and run `python scripts/stage_studio_directml.py path/to/studio_voice`. Only the pinned input and output digests are accepted. Preserve the original file for CPU recovery. Include the derivative, its change notice and all provider libraries and notices in the preview. The tested runtime was `onnxruntime-directml==1.24.4` on Windows x64. Install only one ONNX Runtime distribution per environment. The graph builder is not a runtime dependency.

The conversion follows the [ONNX transposed convolution shape equation](https://onnx.ai/onnx/operators/onnx__ConvTranspose.html). For three grouped layers it removes one unit of end cropping and one of output padding together. The original graph caused a DirectML invalid parameter error. [DirectML session requirements](https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html) include sequential execution and disabled memory patterns. Synthesis stays under the existing single lock. The optional warmup uses public text and discards its audio. Set `OPENPRESENCE_STUDIO_GPU=0` to test the CPU route. The live integration flags are `OPENPRESENCE_REQUIRE_DIRECTML=1` and `OPENPRESENCE_REQUIRE_STUDIO_VOICE=1` with `OPENPRESENCE_STUDIO_DIR` pointing to the staged directory. Run `python -m pytest tests/test_studio_acceleration.py tests/test_local_voice.py`.

## Getting started and longer conversations

For an internal Windows package with the optional verified worker, Studio, recognition and included model installed, a shortcut can target `OpenPresence.exe --conversation`. This selects the GPU worker, unchanged-weight receipts and a silent recognition warmup. Explicit environment overrides win. It does not download components, turn on the microphone or install GPU drivers. Rebuild the native worker together with the Python client. Older workers retain the 3,584-byte cutoff. The v2 worker tokenizes up to 16,384 bytes before deciding whether there is room for the full 384-token response.

Run `python tests/memory_review_ui.py` with Playwright and the repository on PYTHONPATH. It uses an isolated database. The review worker takes inspiration from [diversity reranking](https://aclanthology.org/X98-1025/) and the [LongMemEval](https://arxiv.org/abs/2410.10813) focus on updates and abstention. This is a lexical approximation. No LongMemEval score is claimed. Connectors and background ingestion are outside this flow.

For a real recall smoke test, set `OP_MEETING_PACKAGE` to a trusted 4B preview executable, set `OPENPRESENCE_KEEP_MODEL=gpu` for the v2 worker and run `python tests/recall_package.py`. Check the answers manually as well as the assertions. In a previous run the assistant inferred a $1.2 million cost from a note that gave only an approver. Memory answers now use their own instructions. Prompting alone cannot guarantee factual answers.

## Conversation continuity

Rebuild the pinned Windows text worker for GPU weight mapping. CPU mode keeps the previous eager read. Keep both the installed receipt and executable verification checks. Two experiments illustrate why timing only the worker can mislead. A mapped worker reported ready after 15.06 s but took another 11.50 s to produce a first token. An independent copy took 65.43 s to become ready, then 84 ms to its first token. Record launch, readiness, first token and guest audio separately. No storage performance guarantee follows from repeated launches.

For direct speech, Studio and Kitten can prepare complete phrases during review. The buffer uses first-clip generation time, text lengths and playback duration to estimate how far behind the next clips might fall. It credits elapsed review time, waits at most 2.5 seconds and releases as soon as the following clip is available. Private playback only considers the next queued phrase at the start of an answer. A short single answer has no extra wait. Check cancellation both before and after the first audible clip. Kitten edge trimming applies only to untimed mono buffers. Preserve deliberate breaths and quiet words.

## Windows account protection and validation

Use the current Windows account to open the new build. SQLite facts, saved chats, document titles and bodies, and task titles migrate on library access. Existing document vectors are dropped during migration and regenerated under Windows protection on the next semantic search. Export a password-protected backup before moving or downgrading. Profile settings, task status and dates remain plaintext. See SECURITY.md for scope and the manual signing gate.

The startup indicator now reports measured hash progress. Session discovery runs outside the async event loop. A packaged test migrated a copy of the three fictional notes, recalled Friday and produced a guest-audible answer. Never benchmark while installing a second package or testing another GPU worker if you want an isolated latency result.

Both local Docker contexts lacked a server, WSL Ubuntu returned HCS_E_HYPERV_NOT_INSTALLED, and no trusted remote meeting host was configured. Firmware virtualization was reported available but no hypervisor was active. Elevated Windows feature inspection was unavailable. Do not infer that changing firmware is necessary. SignTool rejected the unsigned build and the signing preflight rejected a missing certificate. No private key or release signature was created.

## Direct call speech and selective recall

Studio now queues three balanced sentences individually. Synthesis is serial and can run during organizer review. Approval still gates the caption and audio. Verify guest audio through the last phrase, especially on busy CPUs. Keep the two-part and unsplit paths for short, unbalanced or ambiguous input.

Bundled private recall now skips zero-overlap rows unless explicitly asked for a memory summary. Test singular and plural weekdays, edits and unrelated queries. Conflicting notes can both match. The prompt asks for clarification, which is not an enforced conflict resolver. In a packaged Qwen3 4B probe, two notes each naming a different sole approver elicited a request to clarify. Without the exclusivity condition, the model treated both people as approvers. An unrelated dental question did not expose the hiking note. This change does not encrypt the local database or remove prior chat history.

## Private voice follow-ups

Personal memory is explicit and agent-scoped. The English command "Remember that ..." opens a review form and does not save on recognition alone. Test after closing the process with an isolated database. Only bundled private chat requests recall saved facts. Meeting drafting still receives only context explicitly selected by the host and the submitted question. Test the memory picker on both sides and check withdrawal of consent. Empty greetings are now the default. An existing exact "Meow!" greeting is suppressed during hands-free conversation and can be removed from the saved look for typed chat.

A scheduling test exposed a substantive model error. The baseline proposed a Friday review despite a no-meetings rule. The updated meeting prompt identifies explicit English weekday exclusions and a narrow response check rejects some conflicts and invented weekdays. A real local-model test without a valid alternative still generated a new weekday. The guard withheld that case. This is not calendar integration or a general reasoning guarantee.

Headphones mode now passes an open microphone from the end of playback into the next private question. Quiet handoffs use the live track. Speech already crossing the playback boundary uses the delayed track. A handoff alone does not qualify as speech. Escape must stop both tracks. Default mode still releases the microphone during playback.

Voice mode starts loading Kitten Nano when selected. Preparation authenticates like synthesis, uses only the installed engine and dictionary, produces no audio and skips a busy engine. Do not switch the selected voice on failure. Pause recognition keeps the 750 ms endpoint. It reserves the third attempt for a longer pause on short turns. Speech continuing past six seconds permits one extra local attempt. A resumed question still invalidates earlier transcripts. The tradeoff is an additional transcription on some long questions.

Choose Voice mode in Companion. Ask a question, wait for the answer, then ask a related question without restating the subject. Say "stop listening" on its own. With headphones, enable the session-only interruption control in AI Engine to speak over a reply. A deliberate interruption during generation preserves the user question paired with an interruption marker. Ordinary cancellation still rolls back the unfinished turn. The private gate counts 200 ms of voiced samples and tolerates one quiet 40 ms sample. Meeting thresholds and approval rules are unchanged. Studio synthesizes the configured greeting with the first phrase to avoid a separate opening playback and a long pause.

## Opt-in resident model

**Voice and presenter checks.** The previously hidden presenter microphone is wired to session transcription availability and the selected device. The presenter browser fixture now records a question, checks automatic private drafting and verifies that approval is still needed. The preceding build was tested in a real, empty Google Meet via Brave tab sharing. It used a typed question with a confirmed fictional date in the notes. The private draft stayed off the presenter until approval, the stage entered Speaking, Meet showed presentation audio enabled, and the stage cleared the caption and returned to Ready. The organizer stopped sharing and left. Repeat with two consenting people, physical input and a second receiver before claiming remote speech. A later Zoom solo host session used Google sign-in. The initial presenter disconnected during sharing setup. Sharing was stopped, a fresh presenter was opened and only that tab was shared with audio. Zoom showed Stop Share and one participant. Nova entered Speaking with the approved introduction, cleared it and returned to Ready. Sharing and the session ended. No second listener or incoming conference speech was tested. Teams required Microsoft authentication. WSL 2 still requires administrator diagnosis. No system boot settings were changed.

**Direct voice follow-up.** In an installed call, enable automatic private guest drafts on the organizer and headphone interruption on the person asking. Test a two-part question and a follow-up spoken over an approved answer. Local Windows tests used two sessions, an RTX 3060 Ti, resident 4B, Studio Heart, prerecorded input and real WebRTC. The retained start of “And who's doing the demo?” reached local transcription and the next draft named Priya. Keep the 750 ms endpoint. A 520 ms experiment lost the second part of the launch question. Voice interruption uses level detection, so noise can trigger it. Do not claim echo cancellation or full duplex.

**Provider checks.** Joinly health failed locally, Docker had no Linux engine pipe, and starting the installed Ubuntu distribution reported HCS_E_HYPERV_NOT_INSTALLED. No trusted alternative meeting host was configured. The private presenter and simulated admission tests exercise local controls only. A calendar link alone does not provide admission or audio. Retest with a functioning engine and consenting test hosts. Do not start an external service automatically.

See [build and usage](docs/RESIDENT_MODEL.md) and [timings](BENCHMARKS.md). The private Windows launcher uses GPU text and Studio speech. The ordinary executable still works without the helper. Long prompts keep the existing runner. A new pinned llama.cpp build requires a matching header review, rebuild and fresh hardware test. The generic CI installer does not bundle this experimental worker or weights.

For regression, test one dictated and two typed guest questions with different context in the same room. Check that drafts are visible only to the host and that the guest receives the approved text and voice. Then test removal and a fresh room. Cold launches, speech recognition, interruption and time to received audio still need separate measurements.

## Guest questions after cf2cb2f

Both installed callers use their own recognizer. Ask by voice explicitly starts a single spoken question. A guest shares only the resulting text on pause. An organizer gets a private draft. Dictate & review and typed input still require manual submission. The exported HTML guest has no transcription endpoint. Keep the organizer's approval gate. A private organizer turn interrupts guest dictation. Cancellation during removal must leave the shared output muted until the organizer acknowledges withdrawal.

Run `tests/direct_room_ui.py` with the synthetic device for guest and offline page coverage. Also run the meeting mic and direct call race tests. Use separate, isolated local services to verify real guest recognition. Testing one PC leaves physical device, provider and acoustic behavior unverified.

## Unreleased changes after 2fa111f

The direct room displays a role derived from the local connection on both sides. A display name is self-reported. The organizer's question stays private and guest questions go to the organizer. The approved text and audio reach the guest. Test a guest question followed by a private organizer turn to catch stale attribution. Keep the caller and AI identities separate.

Ship the worker and its Python controller together. The controller now requires a ready message after CUDA synchronization. An authenticated status check never starts a model. Loading, synthesis stalls and total synthesis have separate deadlines. Preloading can still take minutes. The public Nova cache primer has a longer background budget and the 90-second private draft deadline is unchanged. See [measurements](BENCHMARKS.md). No meeting inputs are cached.

The four human-style mouths now drive their cheek and lip shading from the same moving landmarks. Rebuild with `npm run vendor` before recording or packaging. Current thumbnails reflect the new geometry. Native Qwen phonemes, real provider calls, physical audio, independent security review and production signing remain open.

## 0.32 history

Based on `218fbbc`. The assistant's name and the look label have separate jobs. Keep saved keys such as `ink` and `nova` stable. The chooser calls these Cat and Classic. If you edit a face, inspect the idle profile, round vowels and smile on the rendered rig. Rebuild the renderer and refresh chooser portraits together.

The optional launcher enables a local Windows weight receipt and background synthesis preparation. A fixed synthetic line supplies speaker context. No conversations or user recordings go into that context. Recheck the streaming and WAV paths before upgrading the pinned inference libraries. See [measurements](BENCHMARKS.md). For a trusted, separately provisioned Linux meeting host, see the [tunnel instructions](docs/MEETING_HOST.md).

## 0.31.0 history

Based on `67e1a98`. Review [Voice Design](docs/VOICE_DESIGN.md), [meeting checks](docs/MEETINGS.md) and [release gates](ACCEPTANCE.md).

- Keep the CUDA dependencies in the separate interpreter. The packaging scripts must copy the worker as plain source. Check both the private PCM stream and approved WAV flow after changing synthesis.
- Only the exact public default prompt is eligible for reuse. Run the cache isolation tests when changing the bundled model, prompt or personality format. Never store conversation or task text in the reusable prefix.
- For provider trials, use a dedicated consenting room. Test identity, late arrivals, cancellation, both directions of audio and departure. A healthy Joinly server alone does not establish any of these.
- The preview is unsigned. The repository does not include the optional GPU wheels, model files or private demonstration build.

## 0.30.0 history

Based on `0c67ac2`. Start with [Voice and personality](docs/VOICES.md), [measurements](BENCHMARKS.md) and [release gates](ACCEPTANCE.md).

- The agent owns the default settings. Optional character overrides live in SQLite and encrypted backups. Keep the Python and JavaScript character keys in step. Preserve older voice packs and missing selections on edit.
- Verify first-turn greetings against a fresh private history. Keep them out of every public speech path. Check the actual text and selected engine after save, reload, switching outfits and restoring defaults.
- Build the avatar bundle after editing the face, hair or mouth. Regenerate the chooser images when changing the geometry. The private Windows build used both optional speech packs. No model or binary belongs in this commit.
- Follow the [presenter guide](docs/PRESENTER.md) and [direct call guide](docs/DIRECT_CALLS.md) for separate review and consent tests. External bot verification remains open.

## 0.29.0 history

Based on `c3536e0`. Start with the [presenter guide](docs/PRESENTER.md), [direct calls](docs/DIRECT_CALLS.md) and [release gates](ACCEPTANCE.md).

- One question at a time, with explicit microphone activation and review. The public presenter only receives the character and approved speech. A local draft can prepare audio during review. Editing the reply invalidates the audio.
- For a separate participant, test the Joinly connector. Check the actual room, visible AI identity and explicit consent even when the roster appears complete. A host acknowledgment is bound to one admission. Controller loss triggers departure. Test this with a real engine and check that the provider removes the participant.
- The four stylized human rigs use the same renderer for the chooser, conversation and sharing. Rebuild the vendor bundle after editing the source rigs. Keep generated runtime dependencies and private model files outside Git.
- Recheck release readiness against [measured timings](BENCHMARKS.md). All external call, physical microphone and redistribution gates remain open.

## 0.28.0 history

Based on `bdfcc73`. Start with [direct calls](docs/DIRECT_CALLS.md). Test both the ordinary build and a separately staged Windows Studio build. See [benchmarks](BENCHMARKS.md) and [acceptance gates](ACCEPTANCE.md) before making distribution claims.

- The host and guest negotiate WebRTC using short-lived codes. Keep those codes private. The offline guest runs without the host token. The host initiates the invitation and the guest must approve before the AI appears. The model sees submitted questions, selected facts and a limited set of tone choices. No open microphone goes to the model. Every answer needs host approval. Removing the AI invalidates pending work and clears the room's draft and context.
- The separate external meeting path still requires a configured connector and consent. Keep the visible AI identity and manual speech approval. No provider call was made for this change.
- **Change look** previews 15 choices. The original vector options remain available without WebGL. Wardrobe changes on Ink and the customizable 3D avatars travel with the selected character. The optional call outfit is a per-profile browser preference. Keep the saved everyday appearance intact. The new character designs are stylized.
- Recheck startup, camera streaming, two-way removal, interruption and microphone cleanup before distribution. Run the three direct browser scripts listed in the guide and the renderer workflow. `OP_MEETING_PACKAGE` switches the direct room test to the private Windows executable and requires a real local answer and guest audio.

The Studio QA directory includes files under redistribution review. Keep the signing, codec and vendor notices, security review, deliberate multi-device trials and real microphone tests open. Never commit model files, personal databases or raw call invitations.

## 0.27.0 history

Started at `7a81c1f`. The [implementation](https://github.com/ThimuthN/OpenPresence/commit/8c9cba0573dacca72fedc1c99597cc7921982f6e) passed [Windows installer and portable](https://github.com/ThimuthN/OpenPresence/actions/runs/49141152573), [renderer](https://github.com/ThimuthN/OpenPresence/actions/runs/49141152565) and [neural runtime](https://github.com/ThimuthN/OpenPresence/actions/runs/49141152563) checks. Linux caught a stale module import in the browser fixtures after adding the hands-free stop command. [The test-only fix](https://github.com/ThimuthN/OpenPresence/commit/ac30c321e76504dcfd7ffea1e30be023cd3e49dc) passed [Linux and Windows regression](https://github.com/ThimuthN/OpenPresence/actions/runs/49141626265).

The CI installer is the standard package. The neural workflow exercises the optional Python speech stack. The private build with staged English weights was tested separately on the development PC.

The top-level navigation and composer now share the screen with Ink. The new voice picker, playback prefetch, explicit stop handling and denser local model are aimed at ordinary short conversations. Keep existing preferences when testing upgrades. The local launcher has a windowed build and an explicit stop dialog for external browser fallback.

Run standard regression plus `tests/ink_ui.py`, `tests/voice_ui.py` and the staged tests in [Starter](docs/STARTER.md). See [benchmarks](BENCHMARKS.md) for the 243 Python, 31 Node and eleven browser checks and the separate hardware evidence. The private QA package includes PyAV, faster-whisper, tiny.en and CTranslate2 for testing only. A real speech interruption on synthetic audio was recognized locally. Neither CI nor the user-facing Studio command stages those extra recognition files.

Hold external distribution. Resolve the FFmpeg codec and vendor DLL licensing questions, test signed packaging and controlled live calls, then run physical microphone and latency trials. Treat production art, natural language quality and strict Studio lip timing as open. No weights or generated test data belong in Git.

## 0.26.0 history

The latest work started at f0b59d6. The main implementation c934451 passed all five triggered workflows. See ACCEPTANCE.md for individual evidence. Commit 3355600 enlarges plan drafts to show the first line, checks a two-item plan in Chromium and adds daily assets to Windows packaging checks. The daily checklist is in openpresence/daily.py and web/daily.js. Task writes check the agent and revision. A plan populates the composer and never posts automatically. Encrypted backups now have an optional tasks field. A previous build may reject the newer format. Always keep a copy of the original.

See [Starter](docs/STARTER.md) for the optional model-inclusive build. The CI installer remains lightweight. Keep the exact code and weight checksums and license files together. No weights are checked into Git. Verify the ZIP on clean hardware before distributing it widely.

Native Windows speech now receives PCM and visemes together through the SAPI engine site. Raw offsets passed the strict local gate with Microsoft David Desktop. Validate other Windows voices separately. The roster guard uses reported names at discrete points and cannot establish consent. See [measurements](BENCHMARKS.md) and [acceptance](ACCEPTANCE.md) for the remaining release work.

## Historical v0.25 checkpoint

### Previous evidence

GitHub code commit 16983c0 passed Linux/Windows regression 49132378914, 3D studio and VRM smoke 49132378838, Windows installer and uninstall smoke 49132378832. The extracted local package completed GPU-backed chat to speech and manual Escape. See BENCHMARKS.md for limits.

v0.25 adds six original 3D options in avatar/friend.js, loaded through the optional VRM bundle. Rebuild with npm run vendor and regenerate dependency notices. f1 profiles use bounded style indices. Older builds reject those backups. The 2D fallback preserves profile data. Character view and the camera compositor use the new renderer. Physical camera output remains unverified.

Local Windows run passed 183 Python checks (5 skipped), 26 Node tests and nine browser scripts including tests/friend_ui.py, plus the extracted unsigned package. Physical NVIDIA rendering and separate Vulkan inference were tested. See BENCHMARKS.md. The separate strict SAPI test failed. Diagnostic variants tried all TTS events, asynchronous event polling and allowing format conversion. None returned events. Do not rescale managed timestamps to force this check green.

## Historical v0.24 checkpoint

v0.24 adds original illustrated portraits with 960 combinations and a redesigned Nova. Profile and encrypted backup schemas accept a bounded p1 code. Older builds cannot import backups containing a p1 avatar. Only predefined shapes and palettes enter the SVG. Test the editor in Character studio, save, switch profiles and return. Imported VRMs remain transient.

Local Windows checks passed with 183 Python tests (5 skipped), 25 Node tests, all eight browser scripts including SwiftShader VRM, and a packaged portable smoke. See BENCHMARKS.md for limits. No new physical microphone, GPU, signed installer or live meeting evidence.

GitHub confirmed Linux/Windows regression, full VRM and Windows packaging on c1627a6. Both unsigned artifacts are available in [run 49127630412](https://github.com/ThimuthN/OpenPresence/actions/runs/49127630412) while GitHub retains them.

Follow-up after c1627a6 keeps long names and portrait bounds clear of mobile controls and delays portrait edits until initial profile loading settles. The linked CI installer predates this follow-up.

## Historical v0.23 checkpoint

v0.23: meeting uncertainty ends participation and drains queued commands; cancelled departure requests cannot cancel cleanup. Active-command cancellation leaves; queued cancellation is skipped. Destination-bound owner consent attestation can be withdrawn, with join/leave request ordering. Windows native tray and opt-in Ctrl+Alt+O use window-only capabilities, with conflict/cleanup tests and actual WebView2 smoke. LGPL tray source stays replaceable outside the frozen archive, with corresponding source and licenses. npm dependencies are locked and renderer workflows use npm ci. Vulnerable HTTP, PDF, Pillow and cryptography floors repaired; final exact 32-package installed inventory has no known advisories. UI fixture sources explicitly decode UTF-8 on Windows. See docs/VERIFICATION-0.23.md for actual tests and unresolved gates. No standalone original master specification is present in this checkout; ACCEPTANCE.md, ROADMAP.md, DESIGN.md and historical handoffs were inspected as the available baseline. Do not describe a reconstructed summary as the original specification.

Fresh v0.23 code commit `9aea6d0ec7eca72b0853c7cb91319ae8fb20f349` passed GitHub Linux/Windows regression (49124826011), Windows installer/installed-service/uninstall/data-preservation and replaceable source/license checks (49124825911), and full VRM smoke (49124825897). Windows: 182 passed/5 skipped; Linux: 180 passed/7 skipped; Node: 24 each. Strict SAPI timing failed locally with zero events; not certified. Preview artifacts are unsigned. The follow-up docs commit records these results without changing tested product code.

## Historical v0.22 checkpoint

v0.22: owner opt-in local paired task worker, using fixed loopback Ollama and the shared model slot. Only an existing current task can be processed; transcript requires independent permission. Revision/permission checks before/throughout/after inference; one local worker per pairing, no overwrite of pending proposals. New one-shot CLI prompts for token privately, submits to review only. Local test evidence in docs/VERIFICATION-0.22.md; actual model and live meeting verification remain separate.

## Historical v0.21 checkpoint

v0.21: nonblocking shared model admission for responses, downloads and semantic retrieval. Explicit generator closure across chat, benchmark and meeting callers; status in owner-only diagnostics and visible System check. The native SAPI build now compiles (BindToFile numeric event mask), but real runner returned zero events with valid PCM. Microsoft documents the file-stream event limitation. Core preview gate now requires valid audible speech and validates timing if present, explicitly allowing RMS fallback; the separate strict native timing workflow remains a hard failure until real events work. Do not count that capability as done or claim a new installer before CI passes. See docs/VERIFICATION-0.21.md.

## Historical v0.20 checkpoint

v0.20: v0.19 Windows jobs 49113273382/49113273320 failed; advertised native audio format was absent and the 5442/4698 ms mismatch persisted. A new C++ Windows SDK SAPI worker reads native byte offsets, with strict PCM bounds and existing managed/amplitude fallback. Both Windows workflows build the helper; packaged builds include it. Native Windows execution is unverified until fresh CI. App-local Alt+M/Alt+S focus shortcuts, no global hooks or microphone activation.

## Historical v0.19 checkpoint

v0.19: preserve complete recent turns under 32,000 request / 24,000 saved-chat character budgets; previous messages remain visible, with explicit notice and save confirmation. Windows v0.18 CI exposed a native clock mismatch (5442 ms versus 4698 ms WAV). SAPI now requests the voice's first suitable advertised native mono PCM format to avoid conversion; strict validation and fallback retained, actual Windows result pending. See `docs/VERIFICATION-0.19.md`.

## Historical v0.18 checkpoint

v0.18: owner-assigned tasks for paired local agents. Each task has a revision ID; pending replies cannot be silently replaced, completed tasks cannot be resubmitted, and each client only sees its own task. REST and stdio MCP support the assignment ID, legacy unassigned drafts remain compatible. Chromium owner editor and review verified. v0.17.1 Windows CI still failed (49104108797, 49104108783): 33 native events but no accepted timeline. Keep strict native and packaged tests; inspect full metadata diagnostics in new CI. v0.16 installer remains verified.

## Historical v0.17.1 checkpoint

v0.17.1: v0.17 Windows SAPI test failed (49102964772, 49102964826): WAV returned with zero usable poses. Retry with synchronous documented synthesis event dispatch and floor timestamps, metadata-only diagnostics, and strict installed executable speech check. Actual Windows outcome pending. v0.17 neural job passed (49102964830).

## Historical v0.17 checkpoint

v0.17: Windows English SAPI timed speech via System.Speech audio-position events, bounded metadata and ordinary system voice fallback. Native companion windows no longer hold a state lock across blocking GUI calls; generation-scoped close and shutdown discard stale windows. Real v0.16 Kokoro/Whisper synthetic CPU round trip and codec tests passed (49102240582); installer and regression passed (49102240541, 49102240590). New Windows timing test must pass remotely; GUI lifecycle is fixture-tested. See `docs/VERIFICATION-0.17.md`.

## Historical v0.16 checkpoint

v0.16: one in-flight synthesis job and one recognition job, held until native work completes even when a browser cancels. No queued native speech backlog; safe busy/invalid/too-long errors. Audio is decoded in memory via allowlisted PyAV demuxers, secondary opens rejected, single audio track, bounded decoded samples/time. Kokoro predicted duration metadata maps to bounded coarse visemes, with RMS fallback. Local regression and browser evidence in `docs/VERIFICATION-0.16.md`. Actual optional neural voice and codec CI workflow uses synthetic audio and tiny.en, not a real mic or GPU. The prior v0.15.1 Windows installer and full regression passed after the UTF-8 test correction (49099168246, 49099168108); bundled Three-VRM and notices verified. New version must pass fresh CI before installer distribution. Source installer still needed for optional STT/Kokoro. Remaining physical GPU, actual microphone, real meetings, direct bot video, premium avatars, native desktop and security gates remain open.

## Historical v0.15 checkpoint

v0.15: per-agent inference connection presets (machine-local, no keys, no portable endpoint restore), stricter endpoint parsing, explicit reactivation of external presets, credential clearing on profile switches, no-join Joinly compatibility inspection with bounded tools/resources listing and schema checks. Actual model-to-speech smoke passed on GitHub-hosted CPU after readiness retry repair (run 49083563957). v0.14 Windows installer and Linux/Windows regression passed (49082860035, 49082860063). Real upstream Joinly v0.5.4 smoke passed (49084392696): MCP 2025-06-18, required advertised tools/resources, no join. Pin the verified image digest. v0.15 installer and regression runs 49084392663 and 49084392773 passed. Optional full VRM boundary validation, damped pose/expression transitions and bounded frame scheduling added; actual renderer CI runs separately. See `docs/VERIFICATION-0.15.md`; physical GPU, neural audio, camera, live meetings, premium characters and native desktop still require work.

## Historical v0.14 checkpoint

v0.14: non-blocking local setup entry from Companion, hardware inventory including CPU threads/RAM/data-volume free space, conservative model suggestion, bounded Ollama inventory, explicit installed-model selection or download preparation. No auto-download, account, external probe or change of provider while active. Source and packaged optional runtime setup are still distinct. See `docs/VERIFICATION-0.14.md`, `ROADMAP.md` and `BENCHMARKS.md`. v0.13 remote Windows installer and regression builds passed: https://github.com/ThimuthN/OpenPresence/actions/runs/49081705709 and https://github.com/ThimuthN/OpenPresence/actions/runs/49081705664. Physical PC, actual GPU/voice and live meeting gates remain open.

## Historical v0.13 checkpoint

v0.13: local-only reviewable meeting brief with source excerpt, bounded inference, no private-library retrieval, no credentials, no automatic speech or saving, and explicit plaintext download. Local backend and Chromium fixture checks recorded in `docs/VERIFICATION-0.13.md`. GitHub main is now the shared source of truth. The v0.12 Windows installer and Linux/Windows regression workflows passed; artifacts at https://github.com/ThimuthN/OpenPresence/actions/runs/49078258372. Physical hardware and actual meeting integration remain open.

## Historical v0.12 checkpoint

v0.12: experimental headphone-only automatic interruption with session-local opt-in, generation-scoped mic lifetime, stream reuse, Escape and navigation/hide cancellation for manual recording. Default remains microphone-off during replies. New browser regression passes using synthetic audio; not full-duplex/STT streaming/physical echo verification. See `docs/VERIFICATION-0.12.md`. GitHub destination `ThimuthN/OpenPresence` now exists, public, push permission verified via connector. Direct Git HTTPS still cannot resolve github.com in this runtime. Transfer/remote status is reported separately from the immutable source commit; never overwrite existing unrelated history.

## Historical v0.11 checkpoint

v0.11: synthetic local model timing test, destination-bound credential clearing, untrusted retrieval context kept out of system prompt, recent transcript live-refresh/export, owner-only participant display names. All features tested against controlled model/meeting fixtures; no actual GPU or live meeting certification. See `docs/VERIFICATION-0.11.md`. Restore `OpenPresence-history-v0.11.0.bundle`. The user requested a GitHub push. Connected account `ThimuthN` is reachable via GitHub connector; installed repository search for OpenPresence returned no match, exact `ThimuthN/OpenPresence` lookup returned 404 (nonexistent or inaccessible), connector has no create-repository action, and direct git HTTPS failed DNS resolution. No GitHub CLI found. Do not overwrite unrelated repositories or claim remote push. Create/authorize a dedicated empty private repo, then push main and tags from the full bundle using README commands on a networked machine. No remote CI/Windows build has run.

## Historical v0.10 checkpoint

v0.10: pre-parser authenticated API body limits, manual interrupt-and-listen for half-duplex voice, original illustrated human Sage, saved per-agent companion voice preferences, bounded built-in stateful HTTP Joinly transport (optional SDK still preferred if installed). See `docs/VERIFICATION-0.10.md`. Restore `OpenPresence-history-v0.10.0.bundle`. The built-in transport uses existing httpx, negotiates legacy session versions, rejects stateless/unsupported sessions, never retries side effects, and has no general MCP support. It passed real HTTP fixture tests, not real Joinly admission. Sage is 2D; full external VRM, natural full-duplex audio, direct bot video, physical camera, native installer and live provider verification remain open. Per-agent voice settings apply to the companion, not the meeting engine. Model/provider selection remains global.

Fresh runtime check: Ollama, Docker, NVIDIA tools, Windows/Inno Setup tools, FastMCP, faster-whisper, Kokoro, pywebview, pyvirtualcam, SQLCipher and PyInstaller unavailable. Previous registry/direct-download failures recorded below; no new network installation claim. The built-in adapter is a practical alternative for the missing client SDK only. Continue on authorized Windows machine with the actual runtime tests in ACCEPTANCE.md; no remote CI or public push.

## Historical v0.9 checkpoint

v0.9: encrypted portable per-agent backups, transactional restore, saved-chat retention and bulk erase; actual eSpeak phoneme-derived timing for Linux system voice with amplitude fallback; requirement-aware source launcher. See `docs/VERIFICATION-0.9.md` for fresh evidence and `OpenPresence-history-v0.9.0.bundle` for recovery. Live SQLite remains unencrypted; expiry occurs on library access, not an unattended timer. No change to manual meeting speech approval. Actual target Windows and Kokoro viseme timings remain open.

Next priorities: authorized live meetings, GPU/voice/embedding/physical camera tests, direct supported bot camera and full-duplex voice, premium humanoid assets and imported VRM validation, optional native overlay/tray/hotkeys, actual standalone installer, live database encryption and dependency/license audit. No public push or remote CI. Preserve all safety gates.

## Historical v0.8 checkpoint

Persistent bounded local semantic vector cache, model digest invalidation and index controls; consent-gated curated Ollama downloads; experimental user-side virtual webcam (bundled characters only, no audio routing). See `docs/VERIFICATION-0.8.md` for exact fresh evidence. Restore `OpenPresence-history-v0.8.0.bundle`.

Next priorities: real GPU/voice/embedding and authorized meeting tests; physical camera driver test via optional setup option 9; supported direct bot camera (not implemented); third-party MCP client testing; full VRM and premium humanoid assets; phoneme timing/full-duplex voice; encrypted storage and retention; installer/clean Windows, overlay/tray/shortcut validation; security/dependency review. No public repository or remote CI run. Keep approval gates and distinguish fixture evidence from physical integration.

## Historical v0.7 notes (superseded where noted above)
See `docs/VERIFICATION-0.7.md` for prior evidence.

## Historical v0.6 notes (some limitations superseded above)


## v0.6 implementation and verification

New code: incremental sentence speech queue, opt-in half-duplex hands-free local voice mode, separate read-only character view over BroadcastChannel, expiring local external-agent pairing with review-only proposal inbox, optional stdio MCP wrapper, launcher bootstrap capability, meeting cancellation fix, Windows per-user installer recipe, expanded CI. Existing v0.5 evidence remains below for context.

**Actual verification commands:** `python -m pytest -q`, `node --test tests/speech_segments.test.js tests/voice_turn.test.js tests/presentation.test.js`, syntax checks; `PYTHONPATH=. python tests/{offline_ui,profile_ui,aster_ui,voice_ui,delegation_ui,presence_ui}.py` individually. Voice UI uses real Chromium MediaRecorder with synthetic oscillator input, real OS WAV, STT/LLM fixtures. Presentation test uses actual BroadcastChannel between same-origin Chromium document and iframe (window.open intercepted because direct localhost navigation was blocked previously). Delegation UI uses actual FastAPI with a controlled meeting engine; no autonomous speech. Pairing expiration/revocation/owner separation tested. Active/queued command cancellation reproduced and fixed. Current round test totals and evidence are in `docs/VERIFICATION-0.6.md`.

**New limitations to verify:** Real microphone/noisy-room latency and genuine local inference; full-duplex interruption and phoneme-based lip-sync still missing. External agent stdio adapter requires installed FastMCP (absent), verify actual MCP client handshake and tool calls; REST bridge does work with fixtures. Pairing assumes a trusted local OS environment and does not secure upstream Joinly's unauthenticated service. Character view is a manual sharing source, not direct bot camera, with no audio routing; actual separate-window browser and native host behavior need local smoke tests. Imported avatars stay local to the main view. The Inno Setup installer config and workflow are prepared but not compiled/run here: no Windows runner, Inno compiler, Wine or cross compiler. Run the manual Windows workflow on a dedicated authorized GitHub repository and test on a clean Windows machine; unsigned installer only. The prior blockers remain, especially live meetings, real GPU, external VRM and optional neural/desktop dependencies. Do not mark these finished based on fixtures.

## Start here
Read AGENTS.md, DESIGN.md, ACCEPTANCE.md, docs/SKILLS.md and this file. Preserve the working repository; don't regenerate it. No public repository or deployment was created. The Git bundle preserves v0.3 through v0.6 history; use a dedicated authorized repo once one exists. User requests continued implementation, harsh review, genuine alternatives to blockers, original/premium avatars and effortless distribution, without consuming unnecessary Codex tokens.

## Verified in development Linux environment
- `python -m pytest -q` — 56 passing tests. Fresh test suite includes actual HTTP inference contracts, OS WAV, auth/host/origin controls, SQLite profiles/knowledge/conversations, PDF/DOCX limits, model stream budget, meeting lifecycle/contract/local-only draft/failure handling, assets, optional neural TTS and native host fixtures.
- `node --check web/app.js`, `node --check web/aster.js`, `node --check avatar/vrm.js` — pass.
- `PYTHONPATH=. python tests/offline_ui.py` — actual Chromium with controlled API fixtures; real system WAV playback and mouth animation, character selection, text chat, meeting consent/manual draft/speech/transcript/local-only assisted draft/leave, narrow viewport.
- `PYTHONPATH=. python tests/profile_ui.py` — actual Chromium through FastAPI/SQLite bridge, deterministic LLM fixture; create/save/switch, agent library isolation, retrieved references, document deletion, chat save/restore/delete, light theme and narrow viewport.
- `PYTHONPATH=. python tests/aster_ui.py` — actual bundled low-poly 3D geometry rendered in Canvas2D; mouth morph changed pixels and disposal removed canvas. Does not validate general VRM renderer or physical GPU performance.
- Screenshots are actual rendered UI/character, not design mockups. Do not claim live model/meeting, neural voice or Windows certification based on fixtures.

## Substantive v0.5 changes
Premium visual refinement: neutral UI, avatar-centric companion, simpler navigation, two-column knowledge workspace, light/dark and reduced motion. Saved conversation snapshots per agent; optional bounded PDF/DOCX local text preview. Fixed stale meeting drafts, stream limits/completion, unconfirmed departure status, external restore consent edge case. Inspected actual Joinly tool signatures (participant_name, passcode, mute/unmute, chat, interruption result), added health check and reviewed draft when directly addressed with local model only. Optional CPU Kokoro adapter and native pywebview host with browser fallback. Bundled Aster CPU renderer works without blocked Three.js dependencies. Added setup menu entries, portable build script and Windows CI recipe (unrun). Added project quality skill and upstream reference acquisition script. No arbitrary agent tool execution, live animated camera or autonomous speech.

## Blockers: alternatives actually tried and narrow next tasks
1. **External dependencies/assets/skills**: npm offline cache missed, registry lookup failed, direct GitHub downloads/DNS failed; container download also failed. GitHub connector successfully retrieved upstream Markdown and Joinly code; skill guidance synthesized into a project-scoped skill. At that earlier checkpoint no full upstream skills were installed and no hooks were executed. See docs/SKILLS.md for the current checks. Original artwork generated locally. On networked PC: `python scripts/fetch_skill_references.py`; inspect scripts/licenses, install chosen skill bundles via Skills CLI; `npm install --ignore-scripts && npm run vendor` and validate external VRM. Three.js renderer cannot be exercised without dependencies; fallback Aster is actual mesh rendering, but low-poly and not a general VRM parser.
2. **Live meetings**: FastMCP missing and package retrieval failed; Docker executable unavailable; direct upstream fetch failed. Alternatives: retrieve actual upstream GitHub server/types via connector; contract tests against controlled async client; browser fixture. On authorized test machine: run optional option 3 and `Start Meeting Engine.cmd`; inspect actual MCP tool/result schemas, check live provider admission, transcript, speak, mute/chat and actual departure. Try provider native supported SDK or alternative permitted adapter if needed; never bypass host restrictions. Animated video is an unimplemented separate integration.
3. **Actual GPU, STT and Kokoro**: no NVIDIA CLI/Ollama/faster-whisper/Kokoro runtime in environment, downloads unavailable. Tested real HTTP inference fixtures, system speech and neural adapter fixture, independent browser UI. On RTX 3060 Ti: install Ollama and pull 4B model; test real GPU inference, local STT, CPU Kokoro voice, latency/VRAM and OOM; test alternate CPU/remote API configs with consent. No fabricated performance claims.
4. **Native and packaged Windows**: no Windows runtime, PyInstaller or pywebview. Alternatives: working Linux local service, Windows source launcher, native host fake lifecycle tests and Windows build workflow. Run manual Windows portable workflow after GitHub repository exists, download artifact, run actual clean Windows GUI, verify model/voice/microphone and all assets. Package signed installer and model/dependency onboarding; optional features are not included by default. No `.exe` delivered in archive.
5. **Browser direct localhost**: navigation restricted; alternative isolated Chromium UI with controlled fixture, real FastAPI/SQLite fetch bridge, and HTTP service tests. Run `tests/browser_smoke.py` on permitted localhost environment, update its assumptions for current profile persistence if needed, then test keyboard/contrast/real microphone/VRM.

## Harsh review: what still needs engineering, not excuses
- The code is a developer preview, not a mature consumer app. The main missing functionality is production-quality meeting participation and video, not more settings or marketing copy. Real meeting compatibility is a gating dependency. Draft assistant does not listen/speak autonomously, can miss addressed questions, and never proves speaker identity.
- Aster is technically 3D but looks low-poly; quality human character assets/gestures, accurate viseme timing and external import polish are not finished. SVG characters are intentionally simple. CPU renderer needs measured frame budget and cleanup across switches.
- Voice is utterance-based with push-to-talk, not a full duplex low-latency voice conversation. Build streaming pipeline, cancellation, audio device selection and real interruption handling.
- Native installer, overlay/tray/shortcut controls and one-click onboarding not finished. Prefer proven native host over a costly rewrite unless measured requirements demand it.
- Current storage is explicit local snapshots and lexical retrieval, no semantic index or full memory policy; agent-specific model/voice settings, secure MCP permissions, general external agents, multi-agent floor control not implemented. Keep user approval for private data/tool actions.
- JS/CSS legacy density and event coupling need modularization; improve accessibility and error/status UX, isolate document parsing, add resource budgets, supply-chain lockfiles, audit credentials and retention. SQLite unencrypted, imported files trusted only. Docker latest is unpinned, and dependencies not fully locked. No production security certification.
- Build the above in testable vertical slices; do not mark entire product finished while release gates remain open. Keep real verification separate from fixtures. Commit with meaningful history and never publish publicly without authorization.

### v0.15.1
Full Three-VRM software-WebGL test passed in run 49084789370: visible pixels, changed speech pose pixels, cleanup, zero external requests. Windows CI now builds the renderer and dependency notices into portable and installed distributions, with HTTP asset checks. Check new Windows CI before declaring packaged renderer verified.
