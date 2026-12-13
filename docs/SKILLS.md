# Skill discovery, source review and local setup

The repository includes its own quality guidance at `.agents/skills/openpresence-quality/SKILL.md`, referenced by `AGENTS.md`. Upstream bundles are workstation tools and are excluded from OpenPresence distributions.

The initial offline review used the GitHub connector to read Find Skills and selected Markdown sources. Registry access and direct downloads failed in that environment. A later Windows review installed three bundles, listed below.

## Reviewed guidance and application
| Source | Applied to OpenPresence |
|---|---|
| [Anthropic frontend-design](https://github.com/anthropics/skills/tree/main/skills/frontend-design) | Deliberate visual identity, companion-first composition, plain copy and screenshot critique |
| [Anti-AI-slop](https://github.com/muris11/anti-ai-slop) | Avoid generic dashboard filler, arbitrary motion and nonfunctional controls |
| [Taste](https://github.com/Leonxlnx/taste-skill) | Intentional hierarchy, consistent edges, real product behavior; landing-page rules not blindly applied to desktop UI |
| [Impeccable](https://github.com/pbakaus/impeccable) | Operate-mode restraint, state clarity, typography and visual review |
| [UI/UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Accessible controls, responsive layout, performance |
| [Superpowers](https://github.com/obra/superpowers) | Brainstorming, systematic debugging, red/green tests, fresh completion evidence |
| [Find Skills](https://github.com/vercel-labs/skills) | Discover by domain and inspect source, not blind installation |
| [Vercel interface guidelines](https://github.com/vercel-labs/agent-skills) | Native semantic controls, visible focus, reduced motion, honest empty/loading states |
| [Anthropic webapp-testing and MCP builder](https://github.com/anthropics/skills) | Actual browser tests, upstream MCP contract inspection, bounded tool inputs and review |
| [Mindrally skills](https://github.com/mindrally/skills) | FastAPI, Three.js, Electron and Tauri references; optional native host chosen instead of premature migration |
| [Oakoss skills](https://github.com/oakoss/agent-skills) | Secure AI and local-first: explicit permission, local storage, no blind synchronization |

To inspect the reviewed Markdown sources locally, run `python scripts/fetch_skill_references.py`. It checks Git blob IDs and stores the files in the ignored `.skill-review/` directory without executing their contents. Inspect the origin, license, scripts and hooks of any complete bundle before enabling it.

## Windows workstation review — 2026-12-13

The Windows workstation has three bundles installed through the Codex installer. The earlier review covered the main instructions, selected FastAPI and JavaScript security guidance, frontend design guidance and the scope of the CI helper. No hooks or downloaded helper scripts ran automatically.

A follow-up read-only check confirmed all three installed `SKILL.md` files match the hashes below and each bundle includes Apache License 2.0 in `LICENSE.txt`. The hashes cover the main instruction files only. Supporting references and the executable CI helper require separate review before use.

| Source | SHA-256 of installed SKILL.md |
|---|---|
| openai/skills: security-best-practices | `7b3dae1ffc5434d890f3c65c8f552af52d0307fab3b35dec13013c9ca3844c4f` |
| openai/skills: gh-fix-ci | `7b326b4a2f0f5f85122144628ec02077e48841e0e0e82efce88b3415bcfb7c26` |
| anthropics/skills: frontend-design | `d91970639e9f5c37682ac7ab60094d35f1c7c1f38d731bd56396563aee10c1d3` |
