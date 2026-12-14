# OpenPresence · 0.32.0 developer preview

OpenPresence is a free, open-source desktop companion. Design a character, plan your day and talk through your work. The optional Windows Starter build runs a small model on your PC without an account. You can connect another model and keep a separate library, task list and voice for each companion.

[Windows setup](#get-started-on-windows) · [Starter build](docs/STARTER.md) · [Voice guide](docs/VOICES.md) · [Test results](BENCHMARKS.md) · [Release checklist](ACCEPTANCE.md)

![Nova with the Cat look and optional voice features in the private Windows test build](docs/ink-windows.png)

**Windows developer preview.** The image shows the local test configuration. The [Studio build](docs/STARTER.md#studio-build) includes an English voice pack and a larger local model. The microphone buttons require a separate recognizer. This test build is on hold for redistribution review.

**Try a correction.** In private chat with the bundled model, ask “My budget is $250. I spent $82.50. How much is left?” Then say or type “Actually, I spent $100. What’s left?” The app calculates these simple balances locally. Check more complex calculations independently.

**One assistant, 15 looks.** Nova is the assistant's default name. Cat, Presenter and the other looks change the appearance and can carry their own voice and personality. Your conversation stays with your assistant.

![The look chooser with Nova wearing the Cat look](docs/looks-windows.png)

**Give each character a voice.** Open the voice control beside the message box. Try Cat with a playful personality, a “Meow!” opening and a blend of Heart and Bella. Switch to Presenter with a different voice and tone. Each remembers your choices across outfits. The greeting is for the first private reply only. [Audition voices, set up optional packs and compare models](docs/VOICES.md).

**Describe the voice you want.** With the optional [Voice Design setup](docs/VOICE_DESIGN.md), try “Speak softly, like a friend at the next desk. A little amused, with a pause before the question.” Listen, adjust the direction, then save it for this character. Private playback starts as audio arrives. This experimental add-on uses Qwen3-TTS on an NVIDIA GPU. The standard build runs without it.

![Cat with a custom Voice Design direction and a private greeting](docs/voice-design-windows.png)

**Bring your companion into a call.** In **Meetings**, start a [direct call](docs/DIRECT_CALLS.md) with one person on your local network. Invite the AI after you connect. Your guest decides whether it joins. Pick the details it can use, review its answer and approve speech. Either person can remove it.

**Share your AI presenter.** Open a [separate audience tab](docs/PRESENTER.md) and share it with audio in your meeting. Ask a question by voice, check the draft and approve what the audience hears. This path requires manual sharing. [Separate bot admission on Meet, Teams and Zoom](docs/MEETINGS.md) remains experimental. The separate bot uses Joinly’s own speech engine.

![Audience view of an approved spoken answer](docs/presenter-windows.png)

**Change look** previews 15 characters, including a presenter, anime character, cybernetic humanoid, longhair cat, dragon and unicorn. Choose a casual, professional or magical outfit for Ink and the customizable 3D characters. **Save look** updates the current agent. The separate call outfit preserves its everyday look.

![Character choices and wardrobe](docs/wardrobe-windows.png)

**Start with Today.** Add tasks to the active companion, set an optional reminder, then check off the first item. Choose **Draft a plan** to review the next twelve open tasks in the composer. Edit the draft before sending. **Read aloud** speaks the first three open items locally. After a reply, **Add to Today** opens a task draft for you to edit and confirm.

Tasks live in the local SQLite file. Each companion has a separate list. Reminders appear in the app while that companion is active and overdue items return when you reopen it. There are no background OS notifications. Tasks are included in encrypted backups and saved-data erasure. Chat retention settings do not expire tasks.

![Human, animal and mythical options in Character studio](docs/studio-3d.png)

**Create a 3D companion** in Character studio. Choose Cat, a longhaired cat with animated ears and fur, or a human, fox, bear, rabbit, dragon or unicorn. Customize colors, accessories and human hairstyles. Choose **Wave hello**, try **Preview voice**, then **Save profile**. Try the listening, thinking and smile previews. These are original stylized characters. Gaze follows the pointer inside the stage without using a camera.

The Windows package includes the renderer. For a source checkout, install Node.js and run `npm ci --ignore-scripts`, `npm run vendor` and `python scripts/collect_avatar_notices.py` at the repository root. WebGL 2 is required. If it is unavailable the studio shows Miso while retaining your 3D selection. Windows speech can use native viseme events. Unsupported voices retain audio-level animation. See [GPU and speech measurements](BENCHMARKS.md).

**Make your own assistant** in Character studio. Choose **Create a human avatar**, pick a skin tone, haircut, hair color, jacket, glasses and facial hair, then edit the name and personality and choose **Save profile**. Each assistant can have its own look. These illustrated portraits ship under the project MIT license. They use no photographs or webcam tracking. The gaze responds to the pointer inside the stage. Use **Reduce motion** to turn off gaze and idle animation.

For other 3D options, try Aster or import a compatible VRM you have rights to use. Imported models are session-only and excluded from camera output. The optional Windows Starter build includes a small local model. Standard builds use a model server you choose. Review generated advice, especially from smaller models.

Long conversations keep complete recent turns within the request and saved-chat character budgets. Older displayed turns are not sent again or included in saved chat; the interface shows a notice when this happens. This is not a model-specific token-window guarantee.

Use **Alt+M** to focus the message composer, **Alt+S** to open character settings, and **Esc** to stop voice or inference. These shortcuts only work inside the app.

The native Windows worker ties visemes to the PCM samples from the same synthesis call. The strict gate passed locally with Microsoft David Desktop. Visemes are visible mouth shapes. Fine-grained phoneme accuracy across voices remains unverified.

The app admits only one upstream model response, semantic search, or tracked model download at a time. Competing requests receive an actionable busy message instead of entering an unlimited queue. The System check reports a snapshot of app-owned work. Closing a stream releases the app slot after cleanup; it does not guarantee that the model daemon has stopped its own work.

Windows native mode adds an optional tray menu to open, hide or quit the app. Closing the main window still quits. Opt in to the global **Ctrl+Alt+O** reopen shortcut with `python run.py --native --global-shortcut`; it never starts audio. A shortcut conflict leaves the existing owner untouched. Browser mode keeps app-local shortcuts only. Install `requirements-desktop.txt` for source use. Hiding the window does not end an active meeting; leave explicitly.

Confirm explicit permission from everyone and check that the AI participant is visible before use. If the participant list reported by the engine changes, becomes invalid or disappears, OpenPresence stops participating, clears pending work and requests departure. It checks on join, during inactivity and around sensitive operations. Display names cannot prove identity, consent or visibility. Brief changes can be missed between polls. Check the actual call after a failure. An unconfirmed departure blocks rejoining.

## Get started on Windows

[Download the tested standard Windows preview](https://github.com/ThimuthN/OpenPresence/actions/runs/49136659382) from the **OpenPresence-Windows-installer-preview** artifact. GitHub requires sign-in for workflow artifacts. This run packages [3355600](https://github.com/ThimuthN/OpenPresence/commit/3355600aa7e80cd06b4243e662d2f0c239156a54).

The **standard installer** contains the app, Windows host, tray, renderer and system speech. It needs a separately configured model server. The **optional Starter portable build** includes Qwen3 0.6B Q8 and llama.cpp for local text generation. **Studio** uses Qwen3 4B and includes local English speech. Both are developer build options. Extract the entire folder, open `OpenPresence.exe` and select **Plan my day**. No login or external inference endpoint is required for that build. A new Starter profile begins with Ink. Existing profiles are preserved. These builds are unsigned previews. Microphone recognition, neural voices and the meeting engine remain optional installations.

[Build and verify Starter](docs/STARTER.md) · [Acceptance checklist](ACCEPTANCE.md) · [Performance measurements](BENCHMARKS.md)

For the standard build, on first launch choose **Set up local AI** in the conversation, or AI Engine → Check my computer. The guide checks CPU threads, total RAM, NVIDIA VRAM and free space on the app's data volume; it does not determine Ollama's model-drive capacity or available GPU memory. Start Ollama if it is missing. Select an installed model, or prepare a curated download and explicitly approve it. The recommendation is conservative, not a guarantee of model fit. Test the selected local model and try the voice preview before connecting optional microphone or meeting runtimes.

### Source installation

1. Extract the entire archive into a folder you own. Install Python 3.11 or 3.12 if needed (https://www.python.org/downloads/windows/).
2. Double-click `Start OpenPresence.cmd`. First launch creates an isolated environment and installs core packages. Internet is required for package/model downloads. The app opens a browser unless the optional native host is installed. Keep the terminal open; Ctrl+C stops browser-mode service.
3. For real AI answers, install and start [Ollama](https://ollama.com/download). Run `Setup Optional Features.cmd`, option 4, to download `qwen3:4b`. Select the model in AI Engine. A 4B quantized model is a starting suggestion for RTX 3060 Ti 8 GB, not a measured performance guarantee.
4. Install optional features with the same setup menu: (1) local STT; (2) full VRM renderer; (3) optional meeting SDK client; (4) Ollama model; (5) PDF/DOCX extraction; (6) CPU neural voice; (7) native desktop host; (8) optional local semantic search model; (9) experimental local virtual camera dependencies. Restart after installation. Node.js is required for full VRM; the external Joinly connector requires Docker Desktop; Kokoro may download weights and may require eSpeak NG on Windows; WebView2 is required by the native host. The native host is optional and still requires clean Windows verification.
5. For an external HTTPS inference endpoint, use `Start with Remote Providers.cmd`. Compatible endpoints must implement streaming OpenAI-style chat completions; no implicit fallback. Use a trusted local tunnel for remote HTTP inference. API keys are held in the current browser session and not saved to disk. In AI Engine, **Save model for this agent** stores its provider, endpoint, model and retrieval mode on this machine. Switching agents clears the key. Saved external endpoints remain inactive until explicitly selected using **Use saved connection**, on a remote-enabled launch. Inference connection settings are excluded from portable backups; never place secrets in an endpoint URL. Do not expose local services publicly.

`Build Windows Portable.cmd` builds the core executable on Windows. `Build Windows Installer.cmd` then uses Inno Setup 6 to produce a per-user installer with Start menu shortcut and optional desktop shortcut. The manual `.github/workflows/windows-preview.yml` is configured to build and smoke-test the portable and installed executable and check uninstall/data preservation. The v0.12 through v0.15 workflows passed on GitHub-hosted Windows; physical desktop/microphone/GPU and clean-machine verification remain open. The source archive does not contain a prebuilt EXE or model engines. Code signing, dependency pinning, updates and clean-machine certification remain open.

## Linux

Python 3.11+ and eSpeak/eSpeak NG for OS voice. Run `./start.sh` or install `requirements.txt` into a virtual environment and run `python run.py`. `--native` selects an installed pywebview host; `--browser` forces browser; `--no-browser` runs service only. Loopback port 8765 by default; choose another with `--port`. Open the authorized URL through the launcher, rather than typing the bare local address. The random bootstrap capability is supplied in the URL fragment and retained for that tab; do not share it. Headless developers can set `OPENPRESENCE_BOOTSTRAP` to a random URL-safe secret of 32–128 characters before launch and pass it as `x-op-bootstrap` to `/api/session`; `/health` exposes no secret.

## Personal agents

### What your companion remembers

Choose **Introduce yourself** on the opening screen. Start with a name, a project, a preference or a goal. Skip this step whenever you want. You can chat without creating a profile first.

For a longer introduction, choose **Memory → Learn from notes**. Paste up to 1,000,000 UTF-16 units or use your retained messages from the current chat. Pasting more than the chat box can hold opens this review without changing the draft. Use **Focus on** to narrow the list by topic. Review up to 24 suggestions, correct names and speaker attribution, and tick only the details you want saved. For a related note, choose whether to keep both or replace the saved version. Nothing is preselected.

The browser ranks excerpts locally. Only selected details and any originals you explicitly replace are submitted for saving. The English patterns can miss important facts, misunderstand speakers or include sensitive text. Avoid pasting secrets. Closing the review clears its fields. The original chat or draft remains separate.

Say or type **Remember that I keep Fridays for deep work**. Review the proposed text and press **Remember**. Voice mode stops for this review. Open **Memory → Personal memories** to add, edit or forget a fact. A profile can keep 200 entries of up to 500 characters each. Switch looks on the same companion to keep its memories. Switch profiles to keep them separate.

Private chat with the included model recalls up to five saved facts within a 1,000-byte budget. Only notes with matching topic words are included, with newer entries breaking ties. English weekdays match singular and plural forms. Ask “What do you remember about me?” to request a recent sample across topics. Edit outdated notes directly. Indirect questions can miss relevant facts, and a shared word can still surface an unrelated note. Documents remain separate under Library. A saved chat stores its own copy of the conversation. No automatic recording or permanent transcript is required.

During an OpenPresence direct call, the organizer can open **Private context**, choose one memory at a time and press **Add**. Check the notes and review each draft before speaking. The guest receives only the approved reply. Check names, times and availability yourself. The English no-meetings check catches some conflicts and can also reject a valid draft.

On Windows, OpenPresence automatically converts existing saved facts and chat snapshots on library access and encrypts new ones using current-user DPAPI. Earlier builds cannot read the converted fields. Before moving accounts or machines, export a password-protected backup and test restoring it. Other platforms store these fields in plaintext. It is included in password-encrypted backups and erased by the profile data wipe. Forgetting a fact does not edit existing chats, notes already copied into a call, previously exported backups or words others have heard. Chat retention settings do not expire personal memories.

Create, edit or switch a profile in Character Studio and save its identity. Preview the live character, expressions and voice without changing the actual conversation state. Knowledge accepts pasted notes, text/Markdown and optional PDF/DOCX extraction. Extracted text is previewed before save. Limits: 5 MB files, 100 PDF pages, 200,000 extracted characters. Scanned PDFs are not OCRed. Keyword retrieval is the default. Optional semantic retrieval uses the fixed local Ollama endpoint and `nomic-embed-text` (setup option 8 or `ollama pull nomic-embed-text`). It retrieves up to 128 passages with a bounded deadline and caches document embeddings locally by agent, passage content and verified model digest. Missing or changed passages are embedded as needed; query embeddings are not saved. If the digest cannot be verified, retrieval uses transient embeddings only. Larger libraries may need keyword search. Inspect or clear cached vectors in Knowledge → Semantic search index. Real model quality and speed are not benchmarked. Enable agent knowledge explicitly and review returned excerpts. External disclosure needs separate approval.

Use the conversation menu to explicitly save, restore or delete one chat snapshot per agent. Windows also protects document text, titles, task titles and search vectors for your account. Other systems store these fields in plaintext. API keys are not saved and meeting transcripts are not automatically persisted. Deletion is not forensic erasure. Database: `%LOCALAPPDATA%/OpenPresence/library.sqlite3` (Windows) or `~/.local/share/OpenPresence/library.sqlite3` (Linux). Set `OPENPRESENCE_DB` to override. Voice provider, voice, speaking speed and speak-replies preference can be explicitly saved per agent in AI Engine. Model, inference destination and credentials remain app-wide/session-scoped.

## Characters and speech

Nova, Orbit, Miso and Sage are original vector characters; Sage is a stylized human illustration, not a realistic 3D model. Aster is an original procedural low-poly 3D character with a bundled Canvas2D mesh renderer; no third-party renderer required for this specific character. It has facial morphs and state-driven gestures. The optional Three-VRM renderer is needed for imported trusted self-contained VRM files; the full renderer passed an actual software-WebGL test with bundled Aster ([run 49084789370](https://github.com/ThimuthN/OpenPresence/actions/runs/49084789370)). Broad external-avatar compatibility and official validation remain open. Mouth motion uses eSpeak phoneme timing when available, or audio amplitude as a fallback. The bundled asset can be regenerated via `python scripts/create_avatar.py`.

Standard builds use system speech. The current Studio pack starts with Heart and includes 16 local English Kokoro voices. A separate optional Kitten Nano pack adds two choices. Save an override in **Voice & personality** or set a default in **Settings → Save voice for this agent**. Studio prepares one sentence during playback. Unfamiliar names may be mispronounced or spelled out and mouth movement follows audio level. The older Python Kokoro integration is still available. Push-to-talk transcription uses optional faster-whisper. Use Find microphones to select an input device; unavailable selected devices are not silently replaced. When Speak replies is enabled, the app synthesizes completed phrases as text arrives instead of waiting for the full response, preserving speech order. Stop cancels queued audio and the current UI request. In **Voice mode**, ask a question out loud and wait for the reply. You can follow up without typing or repeating the topic. **Interrupt and listen** starts a new microphone turn. If the model is still generating, the next turn keeps your question and discards the unfinished answer. Say “stop listening” or “pause” as a standalone English request while it listens to end the session locally. Ordinary Record keeps your dictation literal. Escape remains the immediate stop control. **Voice mode** is opt-in and restricted to local inference endpoints: it detects sustained speech followed by silence, transcribes the recording, submits it, releases the microphone during the spoken reply by default, then listens again. Optional **Headphone interruption (experimental)** in AI Engine activates a separate local amplitude monitor during a reply and starts a new recording after sustained sound. Use headphones only; background sound and speaker echo can falsely interrupt, and the first syllable may be clipped. No audio is saved by the interruption monitor. The setting is off by default and session-only. Leaving the Companion page, hiding its tab, pressing Escape, stopping, or changing engine settings ends voice mode; manual recordings also stop on navigation/hide. This remains utterance-based STT with experimental amplitude-triggered interruption, not a full-duplex echo-cancelled voice engine; physical microphones, noisy rooms and consistent low latency remain open. See [measured voice trials](BENCHMARKS.md).

### Character view
Click **Character view** from Companion to open a separate same-browser window containing only the bundled avatar, its name, state and local audio-driven mouth movement. It receives visual metadata over a randomly named BroadcastChannel, not transcripts, credentials or raw audio. End character view stops publishing; the receiver shows a disconnected status after a heartbeat timeout. The optional native host can open an always-on-top character window via a narrowly scoped local bridge (native behavior not yet verified). Use it as a manually shared window or as a source for an external virtual-camera tool such as OBS; the app does not install or control OBS, route audio to a meeting, or inject camera video into a Joinly bot. Use browser launch mode if the native WebView and external browser do not share their channel. Imported VRM models are not transferred; the view shows the bundled selection. Meeting speech has a status label but no fabricated lip-sync when its audio is unavailable locally.

## Meetings

### Direct calls

[Invite a guest, choose a call outfit and review an answer](docs/DIRECT_CALLS.md). The offline guest page needs no model or installation. The host needs a configured local model to draft answers and a working speech engine to speak them. This preview uses manual pairing and supports one other person.

![Guest receives an approved answer during a local OpenPresence call](docs/direct-call-windows.png)

### External meetings with Joinly (experimental)

The UI recognizes Google Meet, Zoom and Microsoft Teams invite links. It uses a trusted local Joinly MCP engine (https://github.com/joinly-ai/joinly). Upstream advertises these platforms; this project has not completed live admission or provider compatibility tests.

1. Install Docker Desktop and enable Linux containers. The built-in stateful HTTP client needs no extra package. Optional setup option 3 installs the SDK client, which takes precedence when available.
2. Double-click `Start Meeting Engine.cmd`. The pinned Joinly v0.5.4 CPU image uses local Whisper/Kokoro, may be a large download and binds its unauthenticated MCP port 8000 to loopback only. Click **Check engine compatibility** before joining to inspect the installed server’s advertised tool schemas and transcript resource; this may initialize its browser and models but never joins a call. A successful check is not proof of live meeting admission. Do not expose it publicly.
3. Start a consented test meeting, paste the invite, enter passcode if needed, confirm that all participants have explicitly agreed and join. Changing the invitation clears this attestation. Uncheck it to withdraw permission and leave, including while connection is pending. Check admission in the actual call. The app waits up to a minute for the engine to report another participant. If the roster omits or duplicates the AI name, the host has a minute to verify the exact AI label in the call. Leave if the label is missing. The connector can start processing audio during admission. Keep the controller open and check the provider's participant list when leaving. See [controller timeout and consent](docs/PRESENTER.md#separate-bot-testing). Refresh transcript, draft and edit a reply, then explicitly approve speech or chat. Mute/unmute available. External transcript/knowledge disclosure is separately approved.
4. Optional **Draft when addressed** uses a local inference endpoint only. It baselines existing speech, watches for new directly addressed questions (e.g. “Nova, what is the deadline?”), and prepares a draft. It excludes private library excerpts, cannot auto-speak, is not a speaker identity check, and can miss questions or respond to misleading transcript text. Review every reply. It does not run after the UI is closed.
5. Expand **Meeting brief** to generate editable notes from the recent excerpt using a trusted loopback model. Confirm participant permission. Review the numbered source lines against each proposed decision or action. The draft is not stored or sent to the meeting; download reviewed plaintext notes explicitly before leaving. The model may misstate facts.
6. Leave via the app and verify the bot has left. If departure cannot be confirmed, stop the meeting engine (`Stop Meeting Engine.cmd`), verify the actual call, and restart OpenPresence. The app blocks joining another call until restart after unconfirmed departure.

### Bring your own agent (local review bridge)

In an authorized joined meeting, expand **Connect an external agent** and create a pairing token. Pair up to four named clients independently. Each can read status and submit one proposed reply at a time; transcript access is an additional, explicit choice requiring participant permission. The token expires after 30 minutes, is bound to the current meeting, and is revoked on leave or manual revoke; revoke one or all. Proposals queue for owner review. A draft must be moved into the review editor and separately approved to speak or send chat. It never automatically executes. Do not share pairing tokens publicly; trusted external clients may send granted content to their own model provider.

Source installs can use the dependency-light stdio MCP adapter from the project directory with core dependencies; optional `--sdk` selects the original FastMCP adapter. Configure your MCP-compatible client to execute the virtual environment's Python with arguments `-m openpresence.mcp_bridge`, and set the environment variables:

```
OPENPRESENCE_DELEGATE_TOKEN=<token from the meeting UI>
OPENPRESENCE_PORT=8765
```

Tools: `meeting_status`, `meeting_transcript` (permission required), `propose_meeting_reply`. The scoped REST API, multi-client browser review and actual stdio subprocess are tested with controlled meeting fixtures. The small tools-only MCP adapter supports 2026-07-28 metadata-based requests and legacy initialization through 2025-11-25 (including older negotiated versions). Real third-party client compatibility and the optional FastMCP runtime remain unverified. The bridge does not enable autonomous joining, speaking, tool execution or autonomous multi-agent speaking coordination. There is no direct animated bot camera yet. Live integrations need a suitable authorized test environment.


## Verify and continue

```
python -m pip install -r requirements-dev.txt
python -m pytest -q
node --check web/app.js
node --check web/aster.js
node --check avatar/vrm.js
node --check web/presence.js
node --test tests/speech_segments.test.js tests/voice_turn.test.js tests/presentation.test.js
```

For Playwright tests, install Playwright and Chromium, set `CHROMIUM_PATH` if needed, and on Linux use `PYTHONPATH=. python tests/offline_ui.py`, `PYTHONPATH=. python tests/profile_ui.py`, `PYTHONPATH=. python tests/aster_ui.py`, `PYTHONPATH=. python tests/voice_ui.py`, `PYTHONPATH=. python tests/character_voice_ui.py`, `PYTHONPATH=. python tests/delegation_ui.py`, and `PYTHONPATH=. python tests/presence_ui.py`, and `PYTHONPATH=. python tests/camera_ui.py`. These render actual UI and geometry; inference and meeting fixtures are not live services. `tests/browser_smoke.py` targets actual localhost browser navigation, which is restricted in the current development environment.

Git bundle restore: `git clone OpenPresence-history-v0.12.0.bundle OpenPresence`. See HANDOFF.md for evidence and exact blockers, ACCEPTANCE.md for release gates, DESIGN.md for UI direction, SECURITY.md for trust assumptions, and docs/SKILLS.md for the reviewed upstream guidance. The original project-scoped skill is in `.agents/skills/openpresence-quality/SKILL.md`.

## Experimental local avatar webcam

Source launch only: install a compatible OS virtual camera driver (for example OBS Virtual Camera on Windows), then use setup option 9 or `python -m pip install -r requirements-camera.txt` in the project environment. Restart OpenPresence. Under Meetings, expand **Avatar video for your own call**, confirm Start, and select the virtual camera in your own meeting client. Do not run another producer against the same camera. Use the global Stop camera control to end output; verify the meeting preview stops. The fixed 640×360 RGB stream contains only the selected bundled character, its name and an AI companion label; it does not capture microphone, screen or chat. No audio routing, imported VRM transport or direct Joinly bot camera. Physical driver compatibility has not been verified. The core portable executable does not bundle this optional runtime.

## In-app local model setup

Install and start Ollama separately. In Engine, open **Download a local model**, select an allowed model, and approve the download. The local daemon pulls model weights; OpenPresence tracks progress. Stop tracking cancels the app request but may not stop the daemon download. Refresh the installed model list before selecting a model. Actual daemon downloads and performance are unverified here.

### Privacy and backups (v0.9)
Open Knowledge → Privacy and backups. Choose a per-agent saved-chat retention period (7, 30 or 90 days, or manual deletion), and explicitly save it. Expiration is enforced on local library access, not by an always-running timer. Export a password-encrypted `.opbackup` containing the selected agent profile, documents, saved conversation and retention setting. Restore it as a new independent agent. The password is not saved; keep it somewhere safe. Files have a 32 MiB limit. Backups exclude credentials, settings, meeting transcripts and cached vectors. Windows protects chat, memory, document text, task titles and cached vectors. The database as a whole remains unencrypted. Erase saved data removes the selected agent's documents, saved chat and cached vectors, retaining its profile; active and exported copies or information already sent elsewhere are not retroactively erased.

### Speech timing and upgraded installations (v0.9)
Linux system speech can use an isolated eSpeak shared-library worker to generate WAV audio and matching phoneme-derived mouth shapes (closed, open, round, wide, teeth and neutral). The main avatar, presentation view and bundled camera compositor share the mouth-pose contract. When no usable timing is available the app uses an audio-amplitude fallback. This is not yet full phoneme alignment across all voices or direct bot-video synchronization. The launcher fingerprints requirements and repairs changed or missing core dependencies; upgrading from an older source checkout may require internet for the new `cryptography` dependency. Windows installer compilation and installed-service checks have passed in GitHub Actions; physical clean-machine certification remains open.

### v0.10 improvements

The limited built-in Joinly transport negotiates a legacy stateful MCP HTTP session on loopback, supports only existing meeting commands and the live transcript, bounds JSON/SSE responses and does not retry side effects. Its controlled HTTP integration tests do not establish compatibility with the actual container or meeting providers. It is not a general-purpose MCP client. Voice preferences are included in new encrypted agent backups; older versions may not recognize the added fields or Sage. The server authenticates and caps API bodies before multipart/JSON parsing, including chunked requests. These limits are per request, not a complete resource-exhaustion defense.

### v0.11 improvements

In AI engine, use **Run local inference test** after selecting a model. It runs one synthetic prompt on the selected loopback endpoint with no credentials or private content, measuring first visible text, full elapsed time and characters/second including loading. These are single-run application measurements, not tokens/second or GPU-specific benchmarks. Only run against a trusted local runtime; a local proxy could forward to a remote service. The first real CPU-model smoke passed on GitHub-hosted Linux: see BENCHMARKS.md. Physical GPU and end-to-end microphone latency remain unmeasured.

The Meetings workspace can optionally refresh a rolling recent transcript while the view is open. Explicitly download the excerpt only with participant permission; it is plaintext and is not a complete meeting record. The optional participant list returns engine-reported display names, not verified identities, and does not expose email fields. The view clears on departure. Both features are tested with a controlled engine, not real meeting providers. Retrieved knowledge is separated from the system prompt and treated as untrusted reference content; this is defense in depth, not a guarantee against prompt injection. Changing the endpoint or provider clears the UI credential, and requests check the credential destination again before sending.

### Source and contributions

Clone [OpenPresence](https://github.com/ThimuthN/OpenPresence) or fork it and follow [CONTRIBUTING.md](CONTRIBUTING.md). Check [Acceptance](ACCEPTANCE.md) before relying on a preview for daily work.

### Actual engine verification

The [v0.15 real Joinly smoke](https://github.com/ThimuthN/OpenPresence/actions/runs/49084392696) negotiated MCP 2025-06-18 with upstream v0.5.4, found all required tool schemas and the live transcript resource, and left OpenPresence idle without joining a meeting. The verified image digest is pinned in the launcher and smoke workflow. This is an actual server compatibility result, not a live meeting-admission test.

## v0.15.1 renderer packaging

The Windows CI build now builds and includes the full VRM renderer and collects notices from the actual bundled npm inputs. Node.js is a build-time dependency, not required by the resulting installer. The new packaged build must pass its own smoke test. Source-only setup still requires Node.js for this optional feature.

## v0.16 voice reliability

Local synthesis and recognition each allow one in-flight native operation. Cancelling playback stops the client promptly; a running native job may still finish before its worker becomes available. Busy requests fail with a retry message instead of accumulating in an unbounded queue. Browser audio is decoded in memory with explicit container types, single-track and duration limits (65 seconds decoded, 12 MB encoded). A decoder is not a security sandbox. The Kokoro adapter uses validated model-predicted phoneme durations where available; these are coarse predicted poses, not measured acoustic alignments. It falls back to RMS when timing is missing or inconsistent. Windows system voices retain RMS. Optional Python voice engines still require a source installation and first-use model downloads.

Run `python -m scripts.neural_runtime_smoke` in an environment with the optional CPU voice packages installed. This uses three synthetic Kokoro-to-Whisper iterations with the lightweight `tiny.en` test model and a duration-limit check. It reports actual package versions, synthesis/recognition times, text similarity and pose counts. It does not test a physical microphone, GPU, noisy environment, multilingual accuracy or full-duplex behavior. See Actions for the latest run.

### Assign work to paired agents

In Meetings, expand a paired agent’s **Assign a task** panel and share an explicit instruction. Clients call `meeting_status` to read their own assignment and include its `assignment.id` as `assignment_id` when calling `propose_meeting_reply`. The owner reviews or dismisses the proposed response before another task is assigned. Stale IDs and repeated replies to completed tasks are rejected. Tasks are memory-only and expire with the pairing. They do not grant transcript, library, tool, chat or speaking permissions. An external client may forward a task to its own model provider; share only authorized information.

### Run an assigned task using the local model

In a consented joined meeting, enable **Allow this client to run assigned tasks using my local Ollama model** when creating its pairing, then assign a task. On the source installation, open a terminal in the project folder and run `python -m openpresence.agent_worker --model qwen3:4b` with the virtual environment's Python. Paste the pairing token at the hidden prompt (or use the existing session environment variable). Use `--include-transcript` only when the owner has granted transcript permission and participants consent. The command runs one current task and submits a private proposal; it does not print the transcript or task, speak, send messages, join, or execute tools. Install the chosen local model first. The available worker model tags are qwen3:0.6b, qwen3:1.7b and qwen3:4b. The request runs through the app's shared model slot; if busy, retry after other work finishes. Reassignment, expiration, revocation or a competing submitted draft invalidates the result. The permission is off by default and expires with the pairing. This is one-shot task execution, not general-purpose autonomous floor control.
