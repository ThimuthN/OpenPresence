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
