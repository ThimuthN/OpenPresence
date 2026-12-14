# Bring a visible AI into a meeting

After admission and visible AI confirmation, installations with transcription offer **Ask by voice**. Mute the conference microphone first. Start with an empty question and reply. A pause requests a private local draft using the recent meeting transcript and supplied context. Review before sharing. **Dictate question** remains available for text review. Voice interruption in a direct OpenPresence call does not control the Joinly participant.

Use the [presenter](PRESENTER.md) to share the character and an approved reply from your own call. To invite a separate participant that can listen, use the optional local Joinly connector. The bot joins as a browser guest with an **(AI)** label. It does not inherit your signed-in browser session.

Get explicit agreement from the organizer and everyone present **before joining**. Explain that Joinly processes meeting audio and produces a transcript on the machine running the engine. This is your computer by default. With the optional [Linux host](MEETING_HOST.md), that other computer also receives the invitation, passcode, participant names and replies. Its administrator can access them. Disclose that arrangement and obtain agreement to remote processing.

Joinly's [session code](https://github.com/joinly-ai/joinly/blob/v0.5.4/joinly/session.py) starts transcription after its join step and can unmute on the first segment. The OpenPresence admission and visibility checks control access to actions and transcripts. They cannot pause the upstream audio processor. Withdrawing consent means leaving the meeting. Muting the bot only concerns its speech.

## If Windows cannot start the meeting engine

You can [run Joinly on a trusted Linux machine](MEETING_HOST.md) using an explicit SSH session while the app stays on Windows. This requires a prepared host you control. No account or machine is provisioned. Otherwise, use the [presenter](PRESENTER.md) if the meeting permits screen sharing.

When the local endpoint is down, `python -m scripts.meeting_preflight --health` can distinguish an absent Windows hypervisor from a generic container failure. A firmware virtualization flag alone does not prove WSL 2 is running. Check `wsl --status` and whether your own WSL 2 distribution starts, then check `docker version` for a Linux server response. If WSL cannot start despite firmware virtualization and Virtual Machine Platform being enabled, review [Microsoft's WSL troubleshooting guide](https://learn.microsoft.com/windows/wsl/troubleshooting) with the machine administrator. The checker does not change boot settings, enable features or restart the PC.

## Check a link without opening it

From the source directory with the OpenPresence environment active, run

```powershell
python -m scripts.meeting_preflight --invite
```

Paste the direct invitation at the hidden prompt. Keep real links out of command arguments, shell history, issue reports and screenshots. The command checks the link format locally. It does not resolve the host, fetch the invitation, test its passcode or check admission. A recognized link can still fail because of provider policy, meeting settings or changes to the provider's website.

| Provider | Direct link for the connector | Guest requirements |
| --- | --- | --- |
| Google Meet | `meet.google.com/abc-defg-hij` | [Google's access controls](https://support.google.com/meet/answer/9302870?hl=en) describe automatic denial of third-party bots using Ask to join. Confirm the organizer permits the guest. |
| Microsoft Teams | `teams.microsoft.com` or `teams.live.com` with `/meet/…` or `/l/meetup-join/…` | [Teams guest policy](https://support.microsoft.com/en-us/teams/meetings/join-a-meeting-without-an-account-in-microsoft-teams) may require an account or an email code. Neither can be supplied through Joinly. |
| Zoom | `zoom.us` or a single subdomain with `/j/…`, `/wc/…` or `/my/…` | [Zoom web guest access](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0067293) can require sign-in. Use the meeting passcode field if required. Never enter an account password. |

The pinned connector recognizes a narrower set of hosts than the presenter. `teams.cloud.microsoft` and `zoom.com` links can be opened through the presenter workflow. Only Zoom accepts a separate meeting passcode through this connector. For Teams and Meet, paste the complete direct invitation and clear the passcode field. Do not rewrite a host, remove security checks or use a different meeting link without confirming it with the organizer. If a policy blocks the guest, ask whether an explicitly disclosed presenter is permitted.

## Check the local engine

1. The Windows launcher requires a running Docker engine with Linux containers. Docker CLI installation alone is insufficient. Joinly uses [virtual audio, a display and a browser](https://github.com/joinly-ai/joinly/tree/v0.5.4/joinly/providers/browser). Installing FastMCP adds only a client.
2. With a trusted local Docker context, run `Start Meeting Engine.cmd`. It starts the pinned image with Whisper and Kokoro. Allow time for the first download. Keep the terminal open. This engine has no endpoint authentication. Keep it bound to loopback and stop it when finished.
3. Run `python -m scripts.meeting_preflight --health --wait 120` to wait through startup. A healthy response establishes only that the local health endpoint answered. If the check fails, inspect the engine terminal for a stopped Linux backend, a failed image pull, missing disk space or another process using port 8000. Avoid posting raw logs.
4. With no meeting active, run `python -m scripts.meeting_preflight --verify`. This explicitly initializes a local session, which may load the browser and speech models. It lists required tools and resources, closes the session and never invokes meeting tools. Only health checks retry. A compatible report does not establish provider admission or usable audio.
5. Stop the engine after the test with `Stop Meeting Engine.cmd`. Verify the participant is gone in the provider itself.

The checker returns 0 for successful requested checks, 1 for an unavailable engine, incompatible contract or presenter-only link, and 2 for invalid input. Every result says `admission_checked: false` because no provider is contacted.

## Verify an actual call

Use a separate private test for each provider with consenting people on two devices. Keep a record of the provider, app revision, engine image digest, observed result and time to first audible word. Omit invitation details, names and transcript content.

- Have the organizer and a second listener join first. Confirm agreement to audio processing, speech and any chat test. Invite the clearly named agent from **Meetings**. Verify host admission and the visible **(AI)** suffix from the other device.
- Check that actions are unavailable while waiting. If asked to confirm visibility, inspect the real roster first. Leave if the label is missing. An engine-reported name cannot establish identity.
- Ask a harmless question and inspect the transcript privately. Verify that a private draft is inaudible. Approve one short reply and confirm remote audio, mute, unmute and interruption. Test chat only with specific approval. Joinly limits chat to [500 characters on Meet](https://github.com/joinly-ai/joinly/blob/v0.5.4/joinly/providers/browser/platforms/google_meet.py) and [1,024 on Zoom](https://github.com/joinly-ai/joinly/blob/v0.5.4/joinly/providers/browser/platforms/zoom.py). Review shorter text before retrying.
- In a separate agreed test, have one participant leave during a long reply. Confirm the app requests cancellation and departure. Check the actual time until audio stops and the participant disappears. Roster checks are periodic, including while speech is pending. A change can precede detection, and cancellation cannot recall audio already delivered.
- Repeat with a consenting late arrival and with consent withdrawn. Use **Leave** immediately if anyone objects. Test closing the owner window during a call. A lost controller expires after 90 seconds if its departure request is lost. Verify removal on the other device each time.
- If departure is uncertain, ask the host to remove the agent, stop the engine and check the real participant list before restarting. Do not report a successful departure based on local state alone.

The [upstream controllers](https://github.com/joinly-ai/joinly/tree/v0.5.4/joinly/providers/browser/platforms) read the provider's browser interface. A hidden or incomplete roster, a same-name replacement or a very brief join can go undetected. Keep the actual call under human supervision.
