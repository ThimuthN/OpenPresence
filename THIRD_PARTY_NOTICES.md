# Dependency and asset notices

Original vector assets and procedural Aster model are authored for OpenPresence; no external character art or model weights were downloaded or bundled. Aster metadata proposes CC0; official VRM validation and final release-license review remain pending. MIT is selected for original project code; confirm before publication.

Separate dependencies installed by the user include FastAPI, Uvicorn, HTTPX, python-multipart, pypdf, defusedxml, optional pywebview, PyInstaller, Kokoro, faster-whisper, FastMCP, Three.js, three-vrm, esbuild, Ollama, Joinly, optional pyvirtualcam and NumPy. The virtual camera OS driver (e.g. OBS Virtual Camera) is separately installed and not redistributed. Original licenses apply; audit resolved versions, container transitive licenses, voice/model weights and redistribution conditions separately. Upstream Joinly repository: https://github.com/joinly-ai/joinly. The Git source does not vendor third-party binaries; built previews bundle Python dependencies and the renderer, with separate notice collection. Skill source reviews are documented in docs/SKILLS.md; the project skill is original synthesized guidance, not redistributed upstream text. Selected full skill bundles have now been installed locally and reviewed as recorded in docs/SKILLS.md; their text is not redistributed by the project and no skill hooks were executed.

- `cryptography` (Apache-2.0 OR BSD-3-Clause upstream dual license): authenticated backup encryption and scrypt; installed as a core Python dependency, not vendored source. Transitive notices and final distribution review remain required.
- System-installed eSpeak/eSpeak NG: optional native timing adapter uses the public `speak_lib.h` ABI (see https://sources.debian.org/src/espeak/1.48.15%2Bdfsg-2/src/speak_lib.h and https://github.com/espeak-ng/espeak-ng). No native library or engine code bundled by this change. Review applicable license obligations before distributing any engine binaries.

## v0.10

Sage SVG and rig are original project artwork; no external avatar assets were added. The built-in Joinly client uses the existing httpx dependency and published MCP protocol, not copied SDK source. Actual dependency and model redistribution review remains open.

## Windows tray additions (0.23)

- pystray 0.19.5: LGPL-3.0-or-later, copyright Moses Palmér. Its unmodified corresponding Python source, COPYING and COPYING.LGPL are included as replaceable files outside the frozen module archive. Source: https://github.com/moses-palmer/pystray/tree/v0.19.5. See CONTRIBUTING.md for replacement/rebuild instructions. OpenPresence does not restrict reverse engineering to debug modifications to this library.
- Pillow: MIT-CMU (13.0.0 after the security update); six: MIT (1.17.0 locally). The collector includes their installed notice texts. Version ranges/transitives still need a complete distribution review.
- Tray artwork is an original locally generated OpenPresence mark. No premium or external character asset was acquired. Existing model/voice/container and imported-avatar rights remain separate; a download link or VRM metadata is not proof of permission.

The npm production dependency audit returned zero known advisories for the resolved lockfile in this iteration. This is a point-in-time advisory check, not a complete security or legal certification.
