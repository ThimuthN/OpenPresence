# Skill discovery, source review and local setup

The Find Skills source was retrieved using the GitHub connector. It recommends skills.sh discovery and `npx skills find`, with source reputation and install history checks. Direct package discovery was blocked here: offline npm cache missed the package, registry resolution failed, direct GitHub downloads failed. GitHub's connector could retrieve Markdown source and selected supporting references. We did not execute unreviewed hooks or install full upstream bundles in this environment. The original project-specific quality skill in `.agents/skills/openpresence-quality/SKILL.md` is installed in the repository and referenced by AGENTS.md.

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

For Codex/local workstation: run `python scripts/fetch_skill_references.py` to download and hash-check the specific reviewed Markdown blobs into `.skill-review/` (not auto-executed and gitignored). Full upstream bundles can have additional references, scripts, licenses and hooks; inspect those before enabling. Use `npx skills find "desktop accessibility"`, `npx skills find "real time audio"`, `npx skills find "three.js animation"`, `npx skills find "MCP security"` to discover further appropriate guidance on a networked machine. Check origin, maintenance, license and scripts before `npx skills add <owner/repo>@<skill> -a codex`. Do not install all skills indiscriminately or enable project-wide arbitrary commands. No live install-count ranking was verified here. This project does not redistribute upstream skill text or third-party assets.

## Local acquisition and review — 2026-12-13

Installed complete `security-best-practices` and `gh-fix-ci` bundles from openai/skills and `frontend-design` from anthropics/skills using the reviewed Codex installer. Each installed bundle includes an Apache-2.0 LICENSE.txt. Read the main instructions and relevant FastAPI/plain-JavaScript security guidance; reviewed CI helper scope and frontend design guidance. No hooks or downloaded helper scripts were auto-executed. CI approval language does not cancel the user’s explicit authorization to implement and push this continuation; project privacy/design rules still take precedence. These workstation-local installations are not vendored into OpenPresence and will be available on the next turn.

Local instruction-file SHA-256 values (content evidence, not a claim that all upstream references were audited):

| Source | SHA-256 of installed SKILL.md |
|---|---|
| openai/skills: security-best-practices | `7b3dae1ffc5434d890f3c65c8f552af52d0307fab3b35dec13013c9ca3844c4f` |
| openai/skills: gh-fix-ci | `7b326b4a2f0f5f85122144628ec02077e48841e0e0e82efce88b3415bcfb7c26` |
| anthropics/skills: frontend-design | `d91970639e9f5c37682ac7ab60094d35f1c7c1f38d731bd56396563aee10c1d3` |
