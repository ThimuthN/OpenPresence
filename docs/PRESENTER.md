# Share a talking character in a meeting

The tab-only path was exercised in an empty Google Meet in Brave with presentation audio enabled and an approved reply. No second listener was present. Remote delivery, a separately admitted participant, and provider-side audio capture are different tests. Teams and Zoom hosting still need signed-in sessions.

Choose the connection that fits the call.

| Option | Who appears | How the assistant hears a question |
| --- | --- | --- |
| AI presenter | Your screen share shows a labeled character and approved captions | You type or deliberately record one question privately |
| [Direct call](DIRECT_CALLS.md) | A guest sees the invited AI over WebRTC after accepting | Either person can type or ask by voice in the installed app |
| [Joinly](../README.md#external-meetings-with-joinly-experimental) | A separate AI participant, subject to provider admission | The connector can process meeting audio and expose a transcript |

## Try presenter mode

This is a manual sharing workflow. It runs without Docker. The local two-tab path has been tested. End-to-end tests through Google Meet, Microsoft Teams and Zoom and a separate test of native WebView sharing are outstanding.

1. Use a trusted PC. Start OpenPresence in a current Chromium browser with `python run.py --browser` or `OpenPresence.exe --browser`. Choose your character and try its voice. Dictation requires a configured speech recognizer. Private drafting requires a working local model.
2. In **Meetings → Set up presenter**, optionally paste a meeting invitation and choose **Check link**. This checks the address format locally. Opening the link connects to that service. Join the meeting yourself. Explain what the character shares and ask for explicit agreement from everyone. Stop if anyone objects or a new person arrives.
3. Confirm agreement and choose **Open presenter**. In the new tab, select **Enable sound**. Use the conference controls to share just this tab with audio. If you use a window instead, check whether its audio can be shared in isolation. Avoid sharing system sound when private audio may play. Never share the controller, entire desktop or presenter URL.
4. Ask another participant to confirm that the AI label is visible. Use headphones. Mute your conference microphone before asking anything private. OpenPresence cannot change the mute state of another application or check who is present.
5. On the private controller, type a question or choose **Speak**. Allow the microphone for one turn. **Finish** or a pause ends recording. Escape discards the recording. Optional notes and individual Today items can supply context. Confirm where your configured model processes requests before adding anything sensitive.
6. Choose **Draft privately**, or enable **Draft privately when I finish speaking**. Check the transcript and every detail of the proposed reply. Local speech preparation can run while you review. Editing the answer discards prepared audio. **Approve & speak** sends the answer and its audio to the presenter. The public caption clears when playback ends. Participants can still record or repeat the answer.
7. **Stop** interrupts playback. **End presentation** closes the session. Stop sharing in the meeting app and verify that the share has ended. Leave the call separately.

![Audience view with an approved answer](presenter-windows.png)

The controller and audience view use a randomly named same-origin channel. The audience receives character settings and approved speech, including timing information when available. Anyone with control of your computer or browser can still access local data.

See the sharing controls for [Google Meet](https://support.google.com/meet/answer/9308856?hl=en), [Teams](https://support.microsoft.com/en-us/teams/meetings/share-sound-from-your-computer-in-microsoft-teams-meetings-or-live-events) and [Zoom](https://support.zoom.com/hc/en/article?id=zm_kb&sysparm_article=KB0057913). Actual audio routing depends on the client, permissions and device.

## Separate bot testing

Use an empty private room with consenting testers. Obtain permission for AI participation and transcription **before** joining. The upstream engine can begin processing audio before OpenPresence reports admission and may unmute when transcription begins. A muted bot can still receive audio. Check the actual participant list, AI disclosure, mute, audio in both directions, withdrawal, removal, departure and re-entry with fresh consent on each service.

The controller polls while open. A normal close requests departure. The service starts leaving after 90 seconds without a matching controller poll, including if the browser suspends the tab. Clients of `POST /api/meetings/join` should keep the returned `controller_id` in memory and send it as `X-OP-Controller` on authenticated `GET /api/meetings/status` polls. Send the same header on `POST /api/meetings/leave` to guard against delayed requests from a previous call. Always leave explicitly. If the service crashes or cannot verify departure, stop the engine and verify removal in the actual meeting.
