# Verification — 0.15.0

- Agent-engine and capability tests initially failed without the new routes/adapter, then passed after implementation. Preset isolation, validation, cascade, backup exclusion; bounded discovery, incompatible schemas, repeated cursors, explicit owner consent and lifecycle guard.
- `python -m pytest -q`: 129 passed. `node --test tests/*.test.js`: 16 passed. Syntax checks for changed JS and smoke script passed.
- All seven Chromium suites passed individually or in bounded groups: offline, profile, Aster, voice, delegation, presence, camera. Profile flow exercises per-agent local preset, key clearing, encrypted restore default connection, and explicit reactivation of saved remote preset without contacting it. Meeting preflight UI uses controlled fixture. Actual hardware and provider admission still unverified.
- Actual CPU inference and timed eSpeak audio passed in [run 49083563957](https://github.com/ThimuthN/OpenPresence/actions/runs/49083563957). See BENCHMARKS.md for measured values. v0.14 installer and remote regressions passed in 49082860035 and 49082860063. v0.15 remote results must be checked separately.
- New real Joinly CI smoke checks the upstream image health and advertised contract without joining a meeting. The versioned release tag is not yet a digest pin. Record the actual resolved digest and observed test result separately. No live meeting certification.
- Remaining: actual microphone/GPU/STT/neural voice/semantic inference, authorized provider calls and direct bot video, external VRM validation, premium avatar motion, desktop integration, audit and signed releases.

## Subsequent runtime evidence

- Remote v0.15 Windows installer build/install/startup/uninstall passed in 49084392663, Windows/Linux regression in 49084392773.
- Actual upstream Joinly server discovery passed in [49084392696](https://github.com/ThimuthN/OpenPresence/actions/runs/49084392696): image `ghcr.io/joinly-ai/joinly@sha256:d19ca294eb24625d69d8069d0168cb5214af3652fbf721eb07480177eb4b9ea0`, protocol 2025-06-18, no missing/incompatible required tools, transcript resource present, no meeting joined. Use that exact digest in launcher and smoke.
- Optional VRM boundary tests pass (20 total JS tests); `npm run vendor` cannot run in this container (`esbuild` missing; offline npm cache miss). The full renderer CI builds the pinned direct dependencies, imports Aster with Three-VRM, checks actual WebGL pixels and morph changes, verifies cleanup and no external asset requests, and retains its evidence. Result must be checked before declaring the optional renderer verified.

- Actual full Three-VRM WebGL smoke passed in [49084789370](https://github.com/ThimuthN/OpenPresence/actions/runs/49084789370). Uses bundled Aster and software GL, not a physical GPU.
- v0.15.1 adds build-time renderer bundling and third-party notices with installed asset checks. Fresh Windows CI required.
