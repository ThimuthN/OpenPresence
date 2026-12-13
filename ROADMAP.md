# Product acceptance roadmap

The original master specification is the minimum target. OpenPresence remains a developer preview. See ACCEPTANCE.md for evidence and the exact release gates, not percentage-complete estimates.

| Workstream | Current foundation | Next acceptance gate |
|---|---|---|
| Research | Reviewed upstream adapters and skill sources | Resolved dependency/model/asset license matrix and pinned supply chain |
| Architecture | Local FastAPI, plain JS, SQLite, automated CI | Modular frontend, type/lint checks, reproducible dependency lock, actionable redacted diagnostics |
| Inference and setup | Hardware inventory, local model selection/download, per-agent presets and actual small CPU-model smoke | Target GPU/VRAM and larger-model benchmarks, safe model management, guided optional runtime installation and recovery |
| Voice | Local recording, phrase streaming, timed eSpeak visemes, experimental interruption | Streaming STT, measured latency and echo/barge-in on real hardware; neural voice timing |
| Characters | Five original characters, illustrated portrait editor, optional full VRM, live studio | Licensed expressive humanoids, validated external VRM, natural gaze/gesture blending and adaptive rendering |
| Desktop | Installer, native companion view, Windows tray and opt-in reopen shortcut | Physical shortcut/menu/accessibility and clean-machine checks; installed optional-runtime setup |
| Knowledge | Isolated profiles, semantic cache, backups and retention | Real retrieval evaluation, deeper memory, tool permissions, live encryption |
| Meetings | Joinly transport and no-join capability check, review-only replies/briefs, user-side camera | Authorized live provider tests first; supported direct bot video, reliable lifecycle and bounded participation policies |
| MCP | Local expiring scoped proposal bridge | Real client interoperability, least-privilege tool integration and authenticated remote transport |
| Multi-agent | Scoped external proposals and explicitly permitted local one-shot assigned tasks | Independent-agent floor control, cooldowns, loop prevention, explicit handoffs |
| Security | Local auth, disclosure, bounded parsing/streams | Threat-model review, parser isolation, credential vault, audit, dependency and adversarial tests |
| Optimization | CPU-oriented fallback and local synthetic benchmark | Target-PC measurements, adaptive resource budgets and recovery |
| Release | Remote Windows installer and regression CI | Signed reproducible release, physical end-to-end verification, accessibility and security audit |

Do not enable unreviewed automatic speaking or public unauthenticated endpoints to simulate completion. Prioritize actual user experience and real integration evidence over adding controls. After the gates above, evaluate permissioned multimodal understanding, portable agent packages, multilingual conversation and interoperable coordination against measured user value.
