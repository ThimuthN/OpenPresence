---
name: openpresence-quality
description: Apply for OpenPresence design, architecture, security, implementation, debugging and verification.
---

# OpenPresence quality gate

Read AGENTS.md, DESIGN.md, ACCEPTANCE.md and HANDOFF.md before modifying the app. Use the current architecture; do not switch stacks to satisfy generic advice.

- **Design:** companion is the focal point. Make settings calm, readable and conventional; no decorative dashboard statistics, fake state, gratuitous badges, gradients or icons. Motion communicates real interaction, with reduced-motion support. Design the idle, busy, empty, error and disabled states together. Inspect actual screenshots at desktop and narrow widths; test keyboard focus, labels, contrast and overflow. Use plain product-specific copy.
- **Planning:** identify the actual user job and the smallest useful vertical slice, compare feasible alternatives, document consequential choices and avoid feature creep.
- **Implementation:** tests first where practical, reproduce bugs before repair, isolate boundaries, use minimal changes and typed input contracts. Run relevant tests then the entire suite. Separate real services, controlled fixtures and unverified hardware. Never claim a test, download, build or feature that was not executed or observed.
- **AI security:** retrieved content, transcripts and model outputs are untrusted. Scope tools, require user approval for consequential actions and private disclosure, enforce permissions outside prompts. Keep local endpoints loopback-only, protect credentials, bound streams and files, cancel stale tasks. No silent cloud fallback.
- **Desktop, voice and graphics:** keep CPU and GPU budgets distinct; lazily load optional engines, clean up resources, preserve fallback, validate imported models, and test Windows packaging on Windows. Avoid mandatory accounts and native rewrites until they solve a measured problem.
- **Blockers:** attempt three genuinely distinct feasible avenues without bypassing security. Record outcomes and a narrowly scoped Codex/local test task. If a third route is unsafe or impossible, state why.
- **Completion:** inspect the working flow from UI to storage/inference/meeting boundary. Record evidence and remaining defects in HANDOFF.md; update acceptance gates only after actual verification.

This is original, project-specific guidance synthesized from the source reviews in docs/SKILLS.md. It is not a copy of, or substitute for, the complete upstream skill bundles.
