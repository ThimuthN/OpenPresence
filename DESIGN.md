# Product design direction

OpenPresence is a companion, not a monitoring dashboard. The primary job is to speak to a recognizable character, consult its knowledge, and invite it into a permitted call. The character is the one expressive object; surrounding controls are quiet.

## Conversation first

Open on one expressive character and a plain question. Keep the controls for speech, interruption and starting a task near the conversation. Use local Newsreader for the greeting and wordmark, DM Sans for controls, warm paper and ink in daylight, and respect the saved theme. Show only capabilities present in this installation. Verify existing profiles as well as first run. Film real conversations and identify shortened waits.

## Calls and appearance

Keep the agent's identity separate from its wardrobe. A saved outfit applies to everyday use. Offer a separate per-profile outfit for direct calls. Show the actual rig in the preview and keep the active character untouched until save succeeds.

A direct call starts with the two people. The host invites the AI by name. Make the guest's decision visible before showing the character. Keep the host's context and draft off the guest's screen. Label the speaking character as AI and keep removal and leave controls accessible.

## Visual rules
- Neutral deep slate in dark mode; soft near-white in light mode. A configurable character accent is used for selection, mouth/eyes and purposeful focus, not indiscriminately for body text.
- On desktop the top bar holds navigation, the character sits beside the composer, and the library pairs import with browsing. On small screens the layout stacks and navigation remains visible.
- Use ordinary text and actual actions, no invented metrics or claims. Avoid repeated nested cards, glassmorphism, decorative all-caps labels and promotional copy.
- Avatar motion follows speaking, thinking, recording and rest. Respect user reduced-motion setting and operating system preference; prioritize lower resource use. Bundled Aster is a low-poly fallback, not a realistic human avatar.
- Form inputs have labels; status and errors should remain visible and actionable. All dangerous or external disclosures require explicit approval. Verify 390px and 1440px widths, keyboard-only use, readable focus and both themes.

## Review status
The new companion and library layouts were rendered in Chromium. Current weaknesses: visually simple original assets, CPU Aster's visibly faceted finish, incomplete keyboard/contrast audit, legacy densely written JS/CSS, no signed native installer or desktop overlay. Do not describe this as final design polish until those gates pass.

## v0.7 visual review
The studio now places the actual live preview beside editable identity and appearance; explicit expression preview is separate from live status. Meeting connection controls and the private review workspace sit side by side on wide screens, stacking on narrow screens. Independent pairing rows preserve keyboard focus during polling. Real Chromium screenshots inspected. Remaining weaknesses: form density, limited visual hierarchy and simple character art, incomplete accessibility/contrast audit, no certified native overlay or real camera output.

## v0.9 review
Privacy controls are a progressive disclosure within the selected agent's library rather than a new dashboard. They explain the difference between encrypted exported files and unencrypted live storage, expose irreversible data deletion behind confirmation, and retain the user's agent identity. Actual Chromium screenshot inspected; long expanded settings remain vertically dense. The animated stage now follows engine-generated mouth poses where available and retains amplitude fallback.

## v0.10 character and conversation refinement

Sage is an original restrained illustrated human character, with shared mouth poses, brow expression and state motion. It is intentionally not photoreal or a 3D humanoid. Manual Interrupt and listen is exposed only during voice-mode replies, rather than claiming automatic full-duplex interruption. Per-agent voice preferences are saved deliberately in AI Engine. The actual studio screenshot is exported as `openpresence-sage-v0.10.png`.


## Optional full VRM renderer refinement

The imported-avatar renderer blends bone poses and facial expressions toward state-specific targets, lowers arms from the normalized T-pose, uses restrained speech gestures and stops rendering hidden mounts. It caps rendering at 30 FPS and limits canvas resolution; reduced-motion mode only redraws changed states. These are design and resource guards, not measured GPU performance or certification of all humanoid models.
