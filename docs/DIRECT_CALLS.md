# Invite a companion to a direct call

A direct OpenPresence call has two people and an optional, visible AI companion. Both people can talk. The host sends the character animation as a video track, and the guest hears approved speech over the call. The AI is part of the host's client. It does not log in to a conferencing service.

## Get connected

1. Use two current Chromium browsers on a trusted local network. The host opens **Meetings → New call**, enters a display name and creates an invitation. Select **Call outfit** before starting to give a supported character a different outfit in calls. This selection is stored per profile in the browser. **As saved** uses the profile's usual outfit.
2. The guest opens **Meetings → Join a call** or a trusted copy of the self-contained file from **Get guest page**. That file contains the meeting client. It contains no account token, model or personal information. An HTML file is executable content. Accept it only from a source you trust.
3. Exchange the invitation code and reply code privately. The guest enters the invitation and a display name, then sends the generated reply to the host. The host pastes that reply and chooses **Start call**. Create fresh codes if the five-minute invitation has expired.
4. Check the participant's identity independently. Anyone can choose a display name. Both screens show the organizer on the left and guest on the right. Both microphones start off. Use **Unmute call** to turn yours on. The call microphone and approved AI audio are separate. Headphones reduce echoes.

## Invite the AI

- The host chooses **Invite**. The guest sees the AI name and what information it can process. Declining leaves the two people connected. No avatar or AI speech is sent before acceptance.
- Once the guest accepts, the host can enter specific facts under **Private context** or add individual items from the active profile's Today list. The complete task list and personal notes stay with the host.
- The organizer can use **Ask** for a private question. A guest uses **Send** to submit a question to the organizer. The organizer chooses **Draft privately**, reviews the answer and decides whether to edit it, skip it or **Approve & speak**. The host can prepare audio locally during review. Editing or discarding the draft clears the prepared audio. The guest receives the approved text and voice. Inferences can be inaccurate and can repeat sensitive details from the selected context. Check every word.
- In the installed app with transcription available, either person can dictate a question after the AI joins. Mute your call microphone. The organizer chooses **Dictate privately** and the guest chooses **Dictate question**. The incoming call audio pauses on your device during capture. Speak, pause or choose **Finish**. Escape discards the recording.
- Review and edit the text locally. For a guest, **Send** or Enter shares the text with the organizer. The organizer can ask privately with **Ask**. Dictation never sends the recording across the call and never submits a question automatically. The organizer must approve any spoken answer. The standalone HTML guest can still type and send questions without an installation. It has no transcription service.
- The model receives submitted text, selected facts and recognized speaking-style traits. It does not listen to the call. Use the bundled model for an entirely local inference path. If you configure a loopback model server, check where that server processes requests.
- Either person can **Remove AI** during a call. Removing clears the in-call context and draft, cancels pending playback and stops the character stream content. The underlying call stays connected. **Leave call** ends the connection and releases capture. Information already heard or delivered cannot be recalled.

## Limits and verification

The app exchanges WebRTC connection details manually, without a rendezvous service or public relay. The codes contain local network information and temporary connection credentials. Keep them out of screenshots, shared documents and logs. An isolated Wi-Fi network, firewall, incompatible browser or mismatched computer clocks can prevent pairing. No cloud relay takes over.

Run `python tests/direct_peer_ui.py` to check transport with synthetic tones, video and both hangup paths. Run `python tests/direct_room_races.py` for delayed operations and failure handling. With the project on `PYTHONPATH`, run `python tests/direct_room_ui.py` for the application flow. Its default checks use a fixture answer and a generated tone. They verify the guest receives neither draft text nor audible samples before approval. On Windows, set `OP_MEETING_PACKAGE` to an absolute Studio executable path to require real inference, private context, an outfit change and non-silent audio at the guest.

**External calls** can use a [manually shared AI presenter](PRESENTER.md) or the separate Joinly connector. All participants must explicitly agree before you join. The connector uses the agent name with an AI label. Private assistance can prepare a draft using the recent transcript and owner-selected context. Its voice and camera capabilities differ from direct calls. Animated bot-camera injection on Meet, Teams and Zoom is not provided by this feature.
