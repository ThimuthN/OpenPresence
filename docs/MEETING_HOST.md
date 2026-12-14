# Run Joinly on a trusted Linux computer

This optional source workflow is for a Windows PC that cannot run local Linux containers. You need an existing Linux host you control and an approved SSH connection. It starts a dedicated Joinly container for one session. It does not provision a machine, change Docker settings, open a public MCP endpoint or join a meeting.

**The Linux host receives private data.** SSH encrypts the connection between computers. The Linux machine runs the meeting browser, processes audio and produces the transcript. Its administrator can access the invitation, meeting passcode, names, microphone audio from the call, transcript and approved replies. The meeting provider still handles the call. Docker logging is disabled for this container, but that does not guarantee erasure or prevent other logging.

Tell the organizer and everyone present where the visible AI will run and what it processes. Get explicit agreement before every join. If the organizer, any participant or meeting policy disallows that setup, do not connect the agent.

## Prepare the Linux host once

Use a dedicated, trusted host and account. Both machines must have port 8000 free. Joinly has no application authentication. Local processes on either computer can reach its endpoint during the session. Avoid shared hosts and keep Docker direct routing disabled.

The helper expects `/usr/bin/python3`, `/usr/bin/docker`, a local Docker socket at `/var/run/docker.sock` and Docker Engine 28 or newer. [Older releases can expose localhost publications to nearby machines](https://docs.docker.com/engine/network/port-publishing/). Have the administrator confirm the account already has permission to manage containers. [Access to a root-owned Docker daemon carries root-level privileges](https://docs.docker.com/engine/install/linux-postinstall/).

On the Linux computer, from the matching reviewed OpenPresence checkout, install the standalone helper in the login account's home directory and prefetch the pinned image.

```sh
install -m 0700 scripts/meeting_host.py "$HOME/openpresence-meeting-host.py"
docker --host unix:///var/run/docker.sock pull ghcr.io/joinly-ai/joinly@sha256:d19ca294eb24625d69d8069d0168cb5214af3652fbf721eb07480177eb4b9ea0
```

The session helper uses that digest with `--pull=never`, CPU Whisper and Kokoro. It ignores remote Docker contexts. The server must permit SSH local forwarding to `127.0.0.1:8000`. It needs outbound access to the approved meeting provider. Do not expose port 8000 in a firewall or router.

## Connect from Windows

Use Windows OpenSSH with an existing key or a locally unlocked key in the SSH agent. Have the administrator confirm the server fingerprint through a separate trusted channel. The host key for the exact hostname and port must already be trusted. The helper uses [OpenSSH local forwarding](https://man.openbsd.org/ssh.1) with configuration aliases and proxies disabled. It refuses password prompts, unknown keys and changed keys. It forwards neither the SSH agent nor the desktop.

In a terminal at the source checkout with the OpenPresence environment active, replace the sample login with your approved host. If needed, supply the server's SSH port using `--port`.

```powershell
python -m scripts.meeting_tunnel operator@meeting-box.example
```

1. Read the disclosure and type the exact approval phrase for this host. This authorizes the helper to start the remote engine for this session. It does not supply participant consent. Keep the terminal open.
2. Wait for the health check. The tunnel binds Windows `127.0.0.1:8000` to Linux `127.0.0.1:8000`. The OpenPresence endpoint stays unchanged. Do not run the Windows engine launcher at the same time.
3. Before joining, check compatibility in **Meetings** or run `python -m scripts.meeting_preflight --verify` in another terminal. This can load the browser and models. It cannot verify admission, remote audio or host policy.
4. Follow the [provider and consent checks](MEETINGS.md#verify-an-actual-call). Use one call per tunnel. **Leave** in OpenPresence, confirm removal in the actual room, then press **Ctrl+C** in the tunnel terminal. Reopen the helper for a new call.

## Recover from failure

- If startup fails, check the host key and key-based login, helper location, image digest, Docker version, available port and SSH forwarding policy. An existing container named `openpresence-meetings` blocks startup. Inspect it with the host administrator before taking action. The helper only removes the exact container ID it created.
- The controller sends a heartbeat every five seconds. Closing its input or missing heartbeats for 30 seconds triggers a host cleanup attempt. Docker delays, a crashed process or a host outage can prevent cleanup. The Windows **Stop Meeting Engine** launcher only targets the local engine.
- If the tunnel drops or anyone withdraws consent, verify removal in the meeting and ask the organizer to remove the agent immediately if needed. Have the Linux administrator check the specific container and stop it if still running. Never infer departure from a closed terminal.

The optional Linux CI check starts the pinned container with simulated SSH input, verifies loopback publication and health, then checks removal on input closure. It uses no provider meeting or SSH account. Live SSH, real provider attendance and call audio require separate verification.
