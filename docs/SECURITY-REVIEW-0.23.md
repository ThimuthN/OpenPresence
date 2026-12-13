# Focused security and license review — 0.23

This is a targeted engineering review, not a penetration test or legal certification.

## Findings and repairs

1. **Meeting command uncertainty:** a transport exception previously left the session usable and allowed queued actions. Cancelled departure requests could interrupt cleanup. Regression tests reproduced these failures before the repair. Uncertain operations now end participation, drain queued work and attempt departure; shielding preserves cleanup. The actual remote call must still be checked. A completed tool rejection remains recoverable; it is not automatically retried.
2. **Consent lifetime:** the browser reused the invitation checkbox and had no withdrawal action. Invitation edits now clear the owner attestation; unchecking ends participation, with ordered join/leave requests and immediate disabling of participation controls. This cannot independently verify human identities or consent, and cannot retract audio already processed.
3. **Dependency floor:** `cryptography<47` excluded current security fixes. The initial resolved-core audit reported seven advisory entries (including duplicate identifiers) in cryptography 46.0.7. Raised the floor to 51.0.1, after checking the upstream changelog. The backup path uses AES-GCM/scrypt, not the X.509/PKCS7 APIs in several advisories; this is not a claim those backup APIs were exploited. The bundled OpenSSL advisory also warrants updating the wheels.
4. **Existing workstation packages:** an exact installed core/document/desktop inventory additionally found advisory entries in old anyio, certifi, Starlette, idna, Pillow, pypdf and python-multipart, followed by opentelemetry-api. Updated the project environment and direct floors for FastAPI, multipart, PDF, Pillow and HTTP transitives including OpenTelemetry. Keep the resolved/final installed audit results in VERIFICATION-0.23.md; advisory-entry counts are not distinct exploit counts.
5. **Renderer supply chain:** npm now has a committed dependency lock and CI uses `npm ci --ignore-scripts`. Production npm audit and actual bundled-input license notice collection were run. Python requirements and optional model/container dependencies are not fully hash-locked.

## Desktop license boundary

pystray 0.19.5 is LGPL-3.0-or-later. The build explicitly excludes it from the frozen module archive and distributes unmodified corresponding `.py` files plus COPYING/COPYING.LGPL in a replaceable directory. Pillow (MIT-CMU) and six (MIT) notice texts are collected from installed distributions. New collector tests reject unreviewed tray versions and missing license text. Installer smoke checks verify these files survive packaging. Users can modify/replace the compatible library or rebuild; no restriction is imposed on reverse engineering to debug such modifications. This addresses this addition's packaging boundary, not every transitive redistribution obligation.

Full OpenAI engineering and Anthropic design skill bundles were installed locally, instructions/licenses reviewed, and no hooks executed. No premium avatar asset or model weight was acquired. Existing imported avatar and voice/model licensing still needs asset-specific evidence.

## Remaining risks and checks

- The loopback service and Joinly engine trust the local OS user; no untrusted multi-user or public-endpoint security claim.
- Live SQLite is unencrypted. Document/parser bounds are not process isolation.
- The native bridge and new global shortcut only show/hide/close windows. No microphone, meeting action, arbitrary command or general tool capability was added.
- Forced process termination cannot ensure bot departure. No consented provider invitation was supplied, so live admission/speech/chat/leave were not attempted against other people's calls. Fixture tests and prior no-join upstream evidence are not substitutes; trying arbitrary calls would violate the consent boundary.
- Physical GPU/microphone, streaming full-duplex STT/echo handling, premium licensed characters, production signing and a complete dependency/security/accessibility audit remain open. Do not claim a production release from advisory scans or preview builds.

Sources: https://cryptography.io/en/latest/changelog/ and https://github.com/pyca/cryptography/security/advisories/GHSA-537c-gmf6-5ccf. Exact local tool evidence is recorded in VERIFICATION-0.23.md.
