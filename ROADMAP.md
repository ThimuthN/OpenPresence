# Product acceptance roadmap

## 0.32 release hold

1. Profile model loading and per-request CPU inference under Windows memory pressure. Measure time to first audible speech and interruption latency on a real microphone and speakers.
2. Verify the remote meeting host, then run separate, consented Meet, Teams and Zoom calls. Confirm the bot identity, private context boundaries and leave behavior in each service.
3. Validate the new faces with human reviewers in conversation. Review the optional voice stack, distribution rights, signing and clean-machine setup.

## 0.31 release hold

1. Reduce the delay to the first useful word on a real microphone. [Windows measurements](BENCHMARKS.md) show that model loading and waiting for text can dwarf the time to synthesize a phrase. Profile slower disks, cancellation, memory pressure and long conversations.
2. Compare loudness-matched Voice Design, Studio and Kitten replies. Check speaker consistency across adjacent sentences, pronunciation of names and numbers, and how expressions match the voice.
3. Complete [provider verification](docs/MEETINGS.md) in a private meeting per platform. Check upstream transcription consent, the visible AI label, withdrawal during speech, participant changes, audio routing and remote removal. The separate bot still needs its own audio integration for custom voices.
4. Run hardware playback, echo, phoneme timing, privacy and packaging reviews. Resolve redistribution rights, installer signing and update security before wider distribution.

## 0.30 priorities at the time

1. Trace time to the first useful word through capture, recognition, model warmup, generation, synthesis and playback. The [two-turn test](BENCHMARKS.md) still leaves a noticeable pause. Test a warm service with an idle timeout and a measured memory budget.
2. Compare the voice packs on matched prompts with listeners. Test Qwen3-TTS VoiceDesign on a GPU alongside the chat model. Check pronunciation, memory use, listener preference and latency before adding another engine. See [model comparison](docs/VOICES.md).
3. Measure lip closure, gaze and expression under interruption on physical devices. Verify public speech and consent separately on all three providers. Keep the release on hold through rights, security and signing review.

## 0.29 release hold

1. Verify the AI label, host admission, roster changes, mute, visible departure and withdrawal during speech in consented Meet, Teams and Zoom calls. Test shared-tab sound independently of bot participation.
2. Measure microphone-to-first-word latency on more than one PC. Keep inference warm with explicit resource limits, test interruptions with speakers and headphones and preserve approval on every public reply.
3. Test presenter mode on native WebView2, clean Windows installations and mixed-DPI displays. Check voice quality and mouth timing with people who have not seen the scripts.
4. Clear the remaining license, security, signing and distribution gates in [acceptance](ACCEPTANCE.md).

## 0.28 work carried forward

1. Measure time to the first audible word across machines, repeated turns, cold loads and interruption. Evaluate a resident local engine with bounded lifetime and explicit unloading. Reopening the model each turn costs time.
2. Compare natural answers and pronunciations in blind listening sessions. Track wrong perspectives, invented details, spelling fallback and unsupported languages. Verify phoneme timing separately from volume.
3. Validate a redistributable recognition stack and collect notices, then test physical headphones, speakers, echo, room noise and a hardware microphone. Preserve local stop and the option to disable the mic.
4. Extend the visual quality bar beyond Ink. Commission or clear original rigged human and mythical characters with facial blend shapes, hand animation and documented redistribution rights.
5. Validate direct calls between two physical computers. Verify each external provider in a live call with consenting participants, visible identity, approval, revocation and leave controls. Complete clean-machine testing, accessibility checks, installer signing and independent security review.


The original master specification is the minimum target. OpenPresence remains a developer preview. See ACCEPTANCE.md for evidence and the exact release gates, not percentage-complete estimates.

| Workstream | Current foundation | Next acceptance gate |
|---|---|---|
| Research | Reviewed upstream adapters and skill sources | Resolved dependency/model/asset license matrix and pinned supply chain |
| Architecture | Local FastAPI, plain JS, SQLite, automated CI | Modular frontend, type/lint checks, reproducible dependency lock, actionable redacted diagnostics |
| Inference and setup | Hardware inventory, local model selection/download, per-agent presets, optional model-inclusive Starter and CPU and RTX 3060 Ti checks | Larger-model GPU/VRAM benchmarks, safe model management, guided optional runtime installation and recovery |
| Voice | Local recording, phrase streaming, timed eSpeak and Windows SAPI visemes, experimental interruption | Streaming STT, measured latency and echo/barge-in on real hardware; neural voice timing |
| Characters | Six configurable 3D styles, five original presets, illustrated portrait editor, optional full VRM, live studio | Licensed expressive humanoids, validated external VRM, natural gaze/gesture blending and adaptive rendering |
| Desktop | Installer, native companion view, Windows tray and opt-in reopen shortcut | Physical shortcut/menu/accessibility and clean-machine checks; installed optional-runtime setup |
| Knowledge | Private daily tasks, reminders, reviewed drafts, isolated profiles, semantic cache, backups and retention | Real retrieval evaluation, deeper memory, tool permissions, live encryption |
| Meetings | Joinly transport, roster-change departure and no-join capability check, review-only replies/briefs, user-side camera | Authorized live provider tests first; supported direct bot video, reliable lifecycle and bounded participation policies |
| MCP | Local expiring scoped proposal bridge | Real client interoperability, least-privilege tool integration and authenticated remote transport |
| Multi-agent | Scoped external proposals and explicitly permitted local one-shot assigned tasks | Independent-agent floor control, cooldowns, loop prevention, explicit handoffs |
| Security | Local auth, disclosure, bounded parsing/streams | Threat-model review, parser isolation, credential vault, audit, dependency and adversarial tests |
| Optimization | CPU-oriented fallback and local synthetic benchmark | Target-PC measurements, adaptive resource budgets and recovery |
| Release | Remote Windows installer and regression CI | Signed reproducible release, physical end-to-end verification, accessibility and security audit |

Do not enable unreviewed automatic speaking or public unauthenticated endpoints to simulate completion. Prioritize actual user experience and real integration evidence over adding controls. After the gates above, evaluate permissioned multimodal understanding, portable agent packages, multilingual conversation and interoperable coordination against measured user value.
