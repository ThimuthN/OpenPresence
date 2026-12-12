# Engineering instructions
- Build a local-first open-source animated AI companion. No mandatory cloud or paid model API. Windows first, RTX 3060 Ti 8 GB baseline; support alternate providers.
- Keep the core app runnable and small. Reuse proven upstream components; justify dependencies and inspect their code/model/asset licenses independently.
- Preserve real functionality and clear status/error messages. Never fake a model, meeting, animation, build, download or test result.
- Privacy default: local inference and data, clearly identified AI participants, meeting consent, manual approval before speech, explicit approval before cloud transcript disclosure, no arbitrary public MCP endpoint or autonomous consequential actions.
- Keep premium minimal interface, purposeful animation, keyboard access, reduced motion, coherent spacing and text.
- Try at least three genuinely distinct feasible approaches to a blocker, without bypassing restrictions or fabricating attempts. Record attempts and result. If fewer than three are technically possible, explain why.
- Run relevant unit, integration and UI tests; update HANDOFF.md and ACCEPTANCE.md. Separate actual, fixture-tested, unverified, and planned status.
- Load the project-scoped quality skill at `.agents/skills/openpresence-quality/SKILL.md` and follow DESIGN.md. Reviewed upstream references and local acquisition path are in `docs/SKILLS.md`. Never auto-run unreviewed third-party hooks.
- Maintain exact release gates; don't confuse fixture-tested, available, implemented, and certified. Preserve original user intent across turns; keep the main path local, simple, and useful.
