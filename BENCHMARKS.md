# Benchmarks and measurement protocol

## Interruption recognition and protected startup

On the RTX 3060 Ti Windows Studio 4B build, repeat the same simulated France interruption as below with a live WAV preview alongside the 600 ms delayed MediaRecorder fallback. Three two-channel recordings measured 231, 236 and 209 ms to stop and 1.430, 1.385 and 1.469 s from the end of the question to audible Paris. The original ocean story took 2.094, 2.001 and 1.818 s to begin. All three follow-ups used WAV input. These figures include recognition, model generation and Studio synthesis. The three runs do not establish a general bound or physical headset latency.

The local 4B staging step took 40.38 s including runtime and weight verification. The first subsequent process reported model ready in 9.37 s. A separate isolated database smoke test measured 3.43, 3.46 and 3.79 s with caches potentially warm, reopening protected data after restart. These are separate from installation on a clean PC and time to the first spoken reply.

## Budget correction with simulated speech

The 4B preview initially suggested allocations totaling $800 when only $600 remained. After introducing a narrow decimal calculation for explicit budget questions, the packaged Windows app recognized a $900 budget and 300 spent, returned $600 with a qualitative suggestion, then returned $500 when the speaker interrupted to replace 300 with 400. Chrome, Studio Heart and headphone interruption were enabled. A 48 kHz two-channel recording using the same threshold as below measured 255 ms from the onset of the interruption until playback stopped. The first response began 1.512 s after the initial question and the correction began 1.622 s after the revised question. This single run measures a supported calculation with simulated input. General chat still depends on inference and neither test measures physical hardware latency.

## Restart and cancellation costs

**Headphone interruption.** With experimental interruption enabled in Chrome, a simulated speaker said “Wait, what is the capital of France?” over a spoken answer. On a two-channel Web Audio recording, playback stopped 719 ms after the first active input sample on the previous detector. Three runs with the additional louder speech detector took 246, 239 and 268 ms. The recognizer preserved the question and Qwen returned Paris. The audible response began 1.648, 1.735 and 1.738 seconds after the question ended. These 48 kHz samples use the same 480-unit threshold as the Studio tests. No microphone, headphones or hardware playback latency was measured.

On the Windows RTX 3060 Ti machine the previous worker was discarded on each of three cancellations after four tokens. The next response started in 2.172–2.235 seconds including reloading. In a separate direct worker run, v3 reused the loaded model and the next response began in 40–109 ms. Both runs requested the single word RIVER. The model was already initialized before each interruption.

An HTTP test initially encountered a busy response when a second request raced cleanup. With the reset handoff in place, two launches with five cancellations each yielded ten correct follow-ups with no process replacement. First response text arrived 153–223 ms after disconnect, including a deliberate 85 ms gap. Four cases closed the long request without consuming any response text. This does not measure speech playback.

The new local staging option copied and verified a separate 4B installation in 55.23 seconds while a build ran on drive I. The model reported ready 5.50 seconds after first launch and 3.46 seconds on repeat. A previous independent staging run took 45.20 seconds and reached readiness in 15.37 seconds. These are neither controlled cold boots nor measurements of download time. Cache state and competing work can dominate the result.

## Studio on the RTX 3060 Ti

Two runs on the same PC used a simulated microphone, local speech recognition, Qwen3 4B and Studio Heart. Each asked who runs a demo, then who handles questions. The measurements use the last active input sample and the first active reply sample on separate tracks, with an absolute threshold of 480 on 16-bit audio. Both runs returned Maya followed by Priya.

| Speech backend | First question | Follow-up |
| --- | ---: | ---: |
| CPU preview | 1.883 s | 2.383 s |
| DirectML preview | 1.459 s | 1.562 s |

A separate recording with screen capture active asked who approves a prototype and when updates are preferred. The CPU run took 3.596 s from last input sample to reply. The GPU preview took 1.873 s. Both answered Priya and Friday. These are different runs from the two-question test above.

The initial provider test failed on grouped transposed convolutions. Rewriting the right padding allowed both full-precision and quantized graphs to run. Seven distinct quantized phrases took 1.650 s for the first call and 0.293–0.359 s for the next six. The equivalent full-precision run took 0.485–0.934 s per phrase. Four to twelve CPU threads had previously produced only small changes. These are short experiments, not percentile benchmarks. Graph outputs differ in level and duration. Neither numerical parity nor perceptual preference has been established. The staged GPU package reached text worker readiness in 14.10 s on its first run while other tests ran and 3.65 s on repeat.

## Longer conversations and first use

On the Windows development PC with the staged 4B package on drive I, a new test profile and the conversation launch option reached HTTP health in 3.20 s and worker readiness in 12.30 s. Restarting with that profile took 1.14 s and 3.20 s respectively. Studio speech was selected without opening settings. A typed question after restart recalled both approved fictional facts. The weights shared an NTFS file with a previous preview. This was not a clean install or a controlled cold boot.

A synthetic 5,456-byte formatted prompt repeated “Adjust the schedule.” 255 times and asked for the single word RIVER. First text from an already initialized v2 GPU worker took 7.029 s on the initial trial. A separate process measured 0.280, 0.262 and 0.265 s in succession, followed by 9.556 s for the previous one-shot path with the resident worker closed. All returned RIVER. The runs are ordered, small and susceptible to caching. These numbers exclude recognition, speech generation, audio buffering and playback. A 10,101-byte token-heavy prompt triggered the fallback signal and the same worker answered the next short prompt.

## Playback continuity on the external Windows drive

Same fictional Friday scheduling question, Qwen3 4B GPU mode, Studio Heart, simulated browser microphone and a real WebRTC guest on one PC. A gap inside the reply means consecutive samples below the 480-unit threshold for over 350 ms. The question-to-reply times include approximately two seconds of organizer review.

| Run | Model ready | End of question to guest audio | Pauses over 350 ms inside reply |
| --- | ---: | ---: | --- |
| Earlier executable | 130.69 s | 4.559 s | 1.25 s and 1.54 s |
| Updated preview, fresh verification | 14.29 s | 4.165 s | None |
| Updated preview, repeat | 3.80 s | 3.961 s | None |

The staged preview reused the installed weights on the same external drive through an NTFS hard link. A fresh verification is not a cold-cache test. A separate mapped worker on a different copy reached readiness in 65.43 s while a build was running. These launch timings include different disk cache and load conditions. They do not isolate the effect of mapping.

Studio synthesis for the three clauses on the i5-10400F took 0.962, 1.274 and 1.343 s with four non-spinning inference threads. Six took 0.787, 1.183 and 1.264 s. Two threads and four spinning threads were slower. The private Heart follow-up test below repeated at 1.758 and 2.011 s (500-unit threshold), with correct answers and a spoken stop. Full-duplex hardware performance is unverified.

Kitten Bella used the same call script. Separate sentences initially left 0.94 and 0.77 s pauses. Bounding low-amplitude edge padding left one 0.56 s gap, with 4.362 s from question end to guest speech including 2.032 s review. This change is limited to mono clips without timing metadata. Verify soft consonants with a larger listening panel before release.

## Protected preview on an external USB hard disk

A fresh local Windows copy on drive I took 114.62 s from process start to resident Qwen3 4B readiness with concurrent test activity. Hash progress was reported from 8 to 95 percent. Three repeat launches took 32.84, 35.57 and 45.49 s. These are observations under load, not comparable to an isolated warm benchmark. The cold launch target remains open.

The direct room used a Chrome simulated microphone, real transcription, encrypted personal notes, a local model and Studio Heart. Guest-side audio showed 4.958 s between speech turns including 2.020 s organizer review. There were pauses of 1.76 and 1.85 s inside the reply. The correct text and final speech arrived, but this run fails the conversational continuity goal. A separate five-second physical headset level check returned a peak of -90.3 dB with no usable speech. No physical microphone recording was kept.

For a simulated hands-free conversation in the same installation, Bella took 2.294 and 2.035 s from input end to output onset. Studio Heart took 3.188 and 4.628 s. Both identified Maya, answered the follow-up about Priya and stopped on the third utterance. These are two-channel browser measurements using the 500-unit threshold described below, with other tests running. They do not measure human speech, room echo or acoustic output.

## Sentence preparation during review

Same design-review question and verbatim three-sentence answer as below. Packaged Windows Qwen3 4B in GPU mode and Studio af_heart, two Chrome contexts on one PC, injected English question. Guest-side audio measured from the last question sample to the first remote reply sample above 480 absolute units in signed 16-bit PCM.

| Take | End of question to guest audio | Scripted review | Approval to guest speaking indicator |
| --- | ---: | ---: | ---: |
| Prior two-part path | 9.189 s | 2.020 s | 4.276 s |
| Two-part repeat | 7.131 s | 2.028 s | 3.469 s |
| Three-part path | 3.883 s | 2.015 s | 0.098 s |
| Three-part repeat | 3.908 s | 2.016 s | 0.072 s |

In the new take, the first clip was ready before approval and the following two were generated during playback. The indicator is a control signal, not audio latency. Some work overlapped a local build during the baseline rerun. This is a small observation, not a controlled speedup estimate. Startup is separate. One baseline status request timed out after six seconds. The freshly copied package took 45.08 seconds to reach model readiness, then 3.31 and 3.35 seconds on repeat launches. Keep first-install hash verification enabled.

## Remembered constraints in a direct call

A packaged Windows preview saved three fictional notes and reopened the profile in a new process. Private chat recalled the Friday deep-work preference. After the guest consented, the organizer selected that preference and a design review note, leaving a hiking note out. A synthetic voice asked about Friday, alternatives and approval via the guest's voice control. The guest received the spoken rejection of Friday, Thursday at two and Priya's approval requirement. Both Chrome contexts ran on one PC. This tests the OpenPresence direct room, not external providers or a physical mic.

In this single successful take, guest audio ended at 5.600 s and the first reply audio arrived at 14.789 s relative to capture start. That **9.19 s gap** includes 2.02 s of scripted organizer review. The edited film shortens waits. Earlier attempts included a misheard name and an incorrect availability inference. Review the draft before speaking. This is not a reliability or latency guarantee.

## Private conversation with headphone interruption enabled

A packaged Windows preview used resident Qwen3 4B on an RTX 3060 Ti. Chrome received local synthetic English input in place of a hardware microphone. The first question supplied Maya as demo lead and Priya for questions, then asked who was doing the demo. The second asked "And what about the questions?" The user then said "Please stop listening." Both voices answered Maya and Priya in order and the session ended without a third chat request.

| Voice | First question | Follow-up |
| --- | ---: | ---: |
| Studio Heart | 2.118 s | 2.281 s |
| Kitten Bella | 1.940 s | 1.984 s |
| Kitten Bella repeat | 1.761 s | 1.904 s |

The browser captured synthetic input and generated output on separate channels of one 48 kHz Web Audio recording. Gaps run from the last input sample to the first output sample exceeding 500 absolute signed 16-bit units. Moving that threshold to 280 or 900 changed each gap by less than 45 ms. Bella starts with a breath. The first word takes longer. These recordings do not measure physical audio or meeting transport.

In a prior run with headphone interruption off, three earlier pauses exhausted the recognition attempts. Studio measured 2.692 and 2.104 seconds. Reserving the third attempt for a 450 ms pause alone measured 2.760 and 2.319 seconds. Bella without preparation measured 4.081 and 1.774 seconds. Those are individual observations under different loads, not a controlled speedup. In the updated Studio run, the first recognition request for the final clause overlapped the end of the recording. It took 463 ms. Chat request to first synthesis request took 355 ms and synthesis took 984 ms. The updated first Bella synthesis request took 383 ms.

The new package required 29.27 seconds to report model readiness on first verification and about 3.3 seconds on subsequent launches. Reboot performance, accumulated thermal load and real headphone echo remain open.

## Private hands-free conversation

Windows preview on RTX 3060 Ti, resident Qwen3 4B, Studio Heart, Chrome with muted output. Synthetic speech entered a Web Audio stream in place of a microphone. Recognition, chat and synthesis were local. The time from the input buffer ending to the browser starting the reply buffer was **4.96 s and 3.96 s** on the final run, and **7.04 s and 4.18 s** in an earlier run. These are scheduling measurements. The input includes trailing silence and the measurement excludes output-device latency. Do not compare directly to the WebRTC waveform measurement below.

The speaker asked when to arrive twenty minutes ahead of a four o'clock train and then asked about a departure one hour later. Both runs produced 3:40 then 4:40, assuming PM without evidence. The third utterance, "Please stop listening", ended the session without a chat request. The interruption regression used controlled responses separately. An earlier prompt gave 2:50 on the follow-up. A terser alternative gave 2:40 and repeated the greeting. Neither prompt was retained. This is a narrow example, not a general accuracy guarantee.

The old separate greeting left about 4.3 seconds of silence before substantive speech. The revised Studio path produced a single first buffer. In the discarded short-answer trial with concurrent package tests the first buffer took 39.4 seconds to start. Test load and storage cache varied. One startup without quick-start took 50.46 seconds to model readiness, subsequent launches with quick-start took 3.29 to 7.17 seconds. This does not isolate the effect of quick-start or measure reboot behavior.

## Direct voice calls with automatic private drafts

**Follow-up with overlapping recognition.** The same two-part question and timed 900 ms review produced a 2.686 s gap on a fresh run without video capture (2.680–2.694 s at sample thresholds 280–900). The guest recorded microphone input and received audio on one stereo clock. The first pause produced an early local transcription, which was discarded when the speaker continued. The full question reached the organizer once. The response arrived about 125 ms after approval in this run. This is one observation under variable load, not a sub-second conversational result or a controlled speedup estimate. The earlier screen-recorded run took 4.94 s for the first answer and 6.82 s for the interrupted follow-up.

Windows preview on i5-10400F and RTX 3060 Ti with resident Qwen3 4B and Studio Heart. Both installed clients ran on one PC, with prerecorded English microphone input and a WebRTC connection. The organizer enabled automatic private drafts and the harness waited 900 ms after finding the draft before clicking approval. No speech is authorized by that option.

The guest recorded the microphone input and incoming audio in separate channels of one Web Audio capture. At 48 kHz the gap between the last question sample and first reply sample above 500 absolute 16-bit units was **3.82 s**. Thresholds of 280 and 900 gave 3.82 and 3.83 s. The transcription request took 561 ms and drafting took 658 ms. Speech preparation overlapped the review. The first audible answer arrived about 570 ms after approval in this run. Another run measured 147 ms from approval to incoming speech. Neither is an end-to-end target.

A separate voice interruption during the next approved reply triggered a new local recording and transcript. The speaking indicator cleared about 810 ms after the follow-up recording started replaying, including its leading silence. This is not a measurement of acoustic cutoff. The 480 ms delayed audio branch preserved “And who's doing the demo?” in that test. Check noise, headphones, physical output and cross-device delays separately. No Meet, Teams or Zoom timing was measured.

## Resident text worker after bf23feb

Windows x64 private preview on the same i5-10400F and RTX 3060 Ti, with the bundled Qwen3 4B on drive I. These are single observations under varying system load. No reboot or removal of OS and driver caches between runs.

| Experiment | Observed seconds |
| --- | --- |
| Original single-use runner, launch question in the recorded call | 70.922 to reviewable draft. Another run timed out at 90. |
| Resident CPU, four prompts | 6.94, 5.05, 5.74, 5.06 for complete replies |
| Resident Vulkan with single-token warmup | 34.39 startup including verification, then 17.27 for the first draft and 0.16–0.20 for three follow-ups |
| Vulkan with batch and single-token warmup on a subsequent launch | 6.85 startup including verification, then 0.31, 0.16, 0.20, 0.16 for complete replies |
| Packaged direct call with Studio audio, before adding silent recognition warmup | 12.20 from process launch to text readiness. 0.85, 0.88 and 0.36 from Draft to enabled review controls. |

The call used two local app instances and synthetic guest input. It included explicit admission, an actual local transcript, a selected task, two typed follow-ups with different notes, approval on each turn, guest-side audio capture for the first answer and AI removal. The original draft and the new first draft used the same question and launch facts. The first transcript took 9.00 seconds from recording start including 3.61 seconds of speech and a short lead-in. First audible guest output came about 1.76 seconds after approval. Draft time excludes these stages and human review. Repeating a run changes disk and shader caches. The difference in startup cannot be attributed to warmup alone.

In the repeat packaged run with silent recognition warmup, launch through observed model readiness took 10.884 s. The first editable transcript took 5.812 s including the input and endpoint detection. The local transcription request took 0.704 s. Three draft requests took 0.736, 0.449 and 0.464 s at the browser network boundary. Review controls were observed after 0.887, 0.850 and 0.848 s including UI polling. First audible output reached guest Web Audio about 1.93 s after approval. No physical microphone, external meeting service or acoustic playback measurement was involved.

## Follow-up on Windows after 2fa111f

Same i5-10400F, RTX 3060 Ti and external drive as below. These are individual observations with other work running on the PC. They do not isolate the effect of a code change.

| Observation | Elapsed | Scope |
| --- | --- | --- |
| Voice Design worker readiness | 259.811 s, then 46.754 s after restart | From the start of the session probe until a positive authenticated readiness check, polling at 1.5 s. Model warmup and CUDA synchronization included. The first recording stopped when its test recorder failed to retain the sample. |
| Private dictation | 15.568 s | From starting the test step through capture, silence detection and local transcription of synthetic English audio. |
| Private draft | 13.467 s | From requesting a draft to reviewable text, on the second run with bundled 4B inference. The model used a single selected Today item, with no transcript. |
| Approval to speech | About 0.11 s | On the same call after allowing over seven seconds for review and audio preparation. Recorded guest Web Audio signal, excluding hardware output. |

The second run used the Windows preview, two isolated browser contexts, generated microphone input, actual local speech recognition, local 4B generation and Qwen3-TTS. The guest allowed Nova, received the approved answer over local WebRTC and removed the assistant. The private context cleared and the organizer left. Neither the desktop audio path nor a third-party conferencing service was involved.

A separate fixed-seed CPU experiment primed only public meeting instructions. Startup through priming took 56.891 s. Total generation times in order were 11.518 s uncached, 15.549 s and 27.955 s with reuse, and 15.621 s uncached. The result did not justify adding another cache. The existing optional public chat primer had a 45 s limit, short enough to abandon slow disk loads. Its own background budget is now 150 s. No user turn waits on that primer.

## 0.32 on Windows x64

Local development measurements on an i5-10400F with an RTX 3060 Ti (8 GB), using a USB hard drive on I:. Synthetic English inputs and isolated test profiles. No call to a commercial meeting service. These are observations from individual runs. Storage cache state, simultaneous recordings and memory pressure vary.

| Measurement | Result | What it covers |
| --- | --- | --- |
| Voice file verification | 11.181 s for a full read with OS caching, 0.040 s with a matching receipt | Verification only. A separate cold verification took about 157 s. |
| Bundled 4B GGUF verification | 18.113 s full, 0.009 s with a matching receipt | A fresh Python verification state each time on the same file. Excludes loading for inference. |
| GPU time to first nonquiet packet | 0.357-0.480 s for six repeat-direction requests | Warm worker, fixed synthetic cue retained. Three new directions took 0.917-1.127 s. The first request with full verification before the cross-interpreter receipt fix took 97.827 s. |
| Packaged chat to first scheduled sound | 20.476 s, 4.235 s, 5.394 s | Three successive private turns in one test. Local 4B text generation then streamed Voice Design. The last two turns had buffer gaps up to 112 ms. No acoustic measurement. |
| Local direct-call draft | 71.448 s | Question submitted to reviewable text on an early run. Speech preparation and host review were separate. |

The Windows preview used a synthetic microphone file, a selected Today note, an actual bundled 4B answer and an approved WAV received by a second local browser context over WebRTC. The guest granted consent and later removed Nova. Both a voice audition and presenter test timed out in a subsequent busy-drive session before extending the receipt optimization to the GGUF. These results do not establish conversational latency or isolated causality.

A separate paired, fixed-seed CPU test measured first text from the source runner. Two default Nova turns changed from 7.608 and 10.076 s to 3.733 and 3.949 s. Custom profile turns changed from 6.069 and 6.057 s to 4.178 and 4.902 s. Meeting prompts changed from 5.868 and 5.441 s to 5.620 and 4.557 s. The new runner shortens the guidance and changes prompt-processing parallelism. Do not extrapolate these small samples to end-to-end conversation.

## 0.31 on Windows x64

### VoiceDesign on an RTX 3060 Ti

The 8 GB card ran Qwen3-TTS 12Hz 1.7B VoiceDesign in BF16 with PyTorch 2.15.0+cu132, SDPA, driver 621.01 and faster-qwen3-tts 0.5.4. All eleven files (4,520,159,099 bytes) matched the [pinned digests](openpresence/qwen_manifest.py). See the [reproduction steps](docs/VOICE_DESIGN.md) and [fixed sample lines](scripts/check_voice_design.py).

| Codec frames per chunk | First packet with fresh worker | First nonquiet packet on next five lines | Total synthesis for those five lines | Output duration |
| --- | ---: | ---: | ---: | ---: |
| 6 | 25.419 s | 312–321 ms | 7.186 s | 14.24 s |
| 3, selected | 22.319 s | 218–226 ms | 8.163 s | 14.24 s |

Both trials used the same six sentences in order. The selected size trades some throughput for about 0.1 s earlier audio. Packet arrival kept up with nominal playback for all these short lines. The first request includes file verification, imports and CUDA graph preparation. OS file caching and other work on the PC varied between trials. Do not attribute differences in cold start to the chunk size. Total device memory used, sampled before and after the first line of the three-frame run, rose from 1,470 to 5,951 MiB. These are device-wide readings, not a peak allocation measurement. I also compared five custom English voice descriptions informally. Voice identity, accent, breaths and even pronunciation of the greeting varied.

### Private conversation

The local 0.31 executable ran the bundled Qwen3 4B chat model on CPU and VoiceDesign on GPU. The headless test saved a custom Ink voice direction, reloaded it, stopped an audition and submitted three typed requests. Times start before pressing Send and end at the first scheduled Web Audio buffer. These measurements exclude microphone input, transcription and speaker hardware.

| Request | Speech requested | First scheduled audio |
| --- | ---: | ---: |
| Short demo tip with a private greeting | 3.760 s | 4.243 s |
| Follow-up tip | 4.481 s | 4.989 s |
| Two specific sentences | 4.540 s | 4.961 s |

The last answer had a 40 ms scheduling gap between sentences and no other measured gaps over 10 ms. Opening the first audition soon after launch took 21.25 s. An earlier run took 16.73 s for the audition and **23.29 s** to schedule the first reply. Its test recorder then failed to retrieve the body. The successful run captured and checked the streamed PCM. These are individual examples, not percentiles. Text generation and cold loads still dominate. Neither hands-free latency nor acoustic interruption has been established.

A separate synthetic CPU trial of the bundled model produced the same one-word reply with and without the temporary factory prompt snapshot. Time to first text was 5.47 s initially and 2.33 s with the prepared snapshot. Background preparation took 10.66 s. Custom prompts bypass that optimization.

### Approved audio

A synthetic microphone file asked about a launch date and demo owner in two local scenarios. The private preview used the bundled English recognizer, Qwen3 4B and a 24 kHz VoiceDesign worker. Timing came from test events on the same PC.

- **Direct call** with a guest in a second browser context. Dictation to review took 10.56 s, including the synthetic question. Requesting the draft to enabling approval took 15.60 s. The guest received 4.18 s from the first to last detected sound over WebRTC, including pauses. The recording contained both requested facts. The guest then removed the companion.
- **Presenter** in a separate local tab. The draft took 10.54 s. Another 39.61 s elapsed before the WAV response while the voice runtime loaded. Playback after approval produced a 3.92 s answer. The test captured the actual tab’s Web Audio PCM and confirmed no playback or captions before approval.

No external meeting provider, second physical device, speaker or live microphone was used. The two tests used different characters and load states. They do not support a comparison of provider speeds.

## 0.30 on Windows x64

On one development PC, the private Windows executable ran the bundled Qwen3 4B model and Kitten Nano Jasper with a temporary local profile. After save and reload, two typed prompts asked for short demo tips. From submitting text to receiving the first successful speech response headers took **7.76 s** and **3.49 s** respectively. Three non-silent WAV segments were returned across both answers. The opening appeared once. This includes text inference and the first speech request. It excludes listening, transcription and device playback. The first segment can be a greeting. This run cannot establish time to the first useful word, steady state or full duplex.

### CPU synthesis trials

| Operation | Result |
| --- | ---: |
| Kitten Nano, first complete WAV including initialization | 1.643 s |
| Kitten Nano, median warm WAV, two lines × two voices × two repeats after first round | 0.373 s |
| Earlier Nano vs Mini graph trial, median of 12 warm runs each before trimming and WAV encoding | 0.481 vs 1.274 s |

The graph comparison used preliminary pacing. The later WAV test used the app's English normalization, Jasper and Bella with calibrated rates. The original Kitten graphs ran with the pinned bytes. Structural inspection also found a node ordering issue in both upstream graphs. An in-memory reorder passed the checker. No rewritten graph was bundled. Retest the original assets before changing ONNX runtimes.

| Kokoro voice and line | Quantized 92.36 MB | Full precision 325.53 MB |
| --- | ---: | ---: |
| Heart, “Meow! Hey, I'm Nova. Got a minute?” | 1.858 s | 1.307 s |
| Bella, launch date and presenter | 2.705 s | 2.318 s |
| George, rehearsal invitation | 3.662 s | 2.815 s |

Each Kokoro cell is **one** warm synthesis through the same app code on a shared machine. The full precision graph was substituted only for this test. The Kitten and Kokoro trials had different load and pacing. These are exploratory timings, with no statistical claim or preference score. See the [model comparison](docs/VOICES.md).

## 0.29 on Windows x64

A private Windows build on one development PC used local tiny.en speech recognition, Qwen3 4B and the Studio English voice. A generated spoken question went through browser microphone capture, WebM encoding and the actual local recognizer. The model used a supplied launch date and presenter name. Review preceded every public reply. The direct call used two independent browser sessions on the same machine. The presenter used a private tab and a shared view on that machine.

| Trial | Record to transcript or draft start | Model draft | Approve to playback start |
| --- | ---: | ---: | ---: |
| Direct WebRTC call, concurrent test load | 13.274 s | 59.470 s | 4.960 s |
| Presenter 1 | 6.915 s | 11.023 s | 0.095 s |
| Presenter 2 | 12.720 s | 14.083 s | 0.080 s |

The first column includes speaking time. The last column measures the local playback signal, excluding human review and remote network delivery. In the presenter, speech synthesis starts during review. Changing the answer invalidates prepared speech. Timing samples are individual observations under different loads, unsuitable for comparative performance claims. The introduction film shortens waits. The current delays do not support a natural, overlapping conversation.

A subsequent direct-call build also prepares voice during review. In one separate test with a typed question, the real local model and voice took 6.507 seconds from requesting a draft to receiving synthesized audio. The guest remained silent until approval. After the approval click the guest showed the caption at 31 ms and the test detected remote audio at 255 ms. This measures decoded samples, not the physical speaker. The previous direct-call recording above predates this change.

- The guest received the approved answer as non-silent audio over WebRTC. The recognizer got the date question and the model answered June 18 and Priya. Both live call microphones were muted. No physical microphone, provider or second PC was involved.
- Chromium rendered 63 distinct style combinations plus expression and interruption checks on a GeForce RTX 3060 Ti with Direct3D 11 and separately with SwiftShader. This covers rendering only. Studio mouth animation is not verified phoneme alignment.
- Local checks included 309 Python tests with staged speech dependencies and the native speech worker, 56 Node tests and 17 browser suites. Provider admission tests used controlled responses. See [acceptance](ACCEPTANCE.md) for remaining work.

## 0.28 on Windows x64

One development PC with GeForce RTX 3060 Ti. All timings below are observations from one local run. Do not infer latency on other systems.

- Regression passed 266 Python tests with one warning and 37 Node tests. The local Python run enabled the staged Studio voices and required Windows native timing. SAPI timing evidence does not establish a Studio phoneme timeline.
- Browser checks covered offline use, profiles, Today, voice, delegation, presence, camera, Aster, direct transport, direct room, delayed room operations, character selection, custom avatars, Ink and VRM. The renderer sweep checked 63 nonempty, distinct images across face designs, presets and clothing. Ink also ran on NVIDIA Direct3D 11. Pixel differences establish rendering changes, not perceived quality.
- Synthetic peer tests carried audio tones in both directions and live red/blue video, with hangup and track cleanup. A separate packaged run used an offline guest page, two browser contexts, local Qwen3 4B and Studio speech on the same machine. From the request to draft to the editable reply took 4.44 seconds. The interval between approval and the guest speaking indicator was 3.41 seconds. The guest recording had speech approximately 3.55 seconds after approval. Both microphones were muted. This measures a short prepared question, not a conversational latency target.
- The private packaged app opened a native window, passed a loopback health check and exited normally when closed. See [direct call verification](docs/DIRECT_CALLS.md) for how to separate the default fixture model from the packaged test.

Pending measurements include separate machines, external conference providers, physical microphone input, room echo, interruption accuracy, cold and warm distributions, and Studio phoneme alignment.

## 0.27 on Windows x64, 13 December 2026

One development PC with a GeForce RTX 3060 Ti. The checks below cover different paths.

- Ink rendered in Chromium on SwiftShader and on the physical adapter through ANGLE D3D11. A standalone 850 × 850 speaking loop on D3D11 measured 16.7 ms median and 16.8 ms p95 over 180 frame intervals. This measures the renderer alone. Repeat with `python tests/ink_ui.py --d3d11` for the hardware render checks.
- A direct llama.cpp Vulkan probe offloaded all 37 layers of Qwen3 4B Q4_K_M. In two five-request source API runs, the first request took 20.881 and 39.679 seconds to first text. The following four in each run had medians of 2.469 and 3.861 seconds to first text, 3.075 and 4.471 seconds to completion. The earlier 0.6B comparison had medians of 1.295 and 1.569 seconds after the first request. The machine was doing other work. Generation restarts the runner each turn. These exploratory measurements used earlier wording of the spoken guidance.
- The 4B run retained the specific 20-minute teacher example on a follow-up where 0.6B asked a generic question. An early 4B draft also invented a person in a wedding speech. We revised the drafting instructions. Accuracy, naturalness and cold start time remain open. Use `tests/starter_quality.py` on an isolated test library to inspect actual responses.
- Four English Studio voices generated distinct mono 24 kHz WAVs with real local weights. The staged test blocks network connections. The graph supplies waveform data only. The strict native Windows speech test uses a separate SAPI engine.
- 243 Python tests passed with Studio and native timing required, including PyAV tests. One FastAPI test client deprecation warning. 31 Node tests passed. Eleven Chromium scripts passed locally, covering profiles, offline behavior, Today, voice, presence, camera, delegation, Aster, VRM, Friend and Ink. Synthetic voice input cannot validate a physical microphone or speaker echo.


### Packaged conversation and desktop checks

- On the private Windows build a fresh profile sent a typed question about a first talk at 16.687 s in the recording. Web Audio started the generated answer at 22.824 s, a 6.14 s delay on this run. The following sentence started 4.464 s later. The first WAV was 4.462 s long. This single measured handoff does not establish typical latency or speaker output timing.
- Synthetic microphone audio went through the Chromium recorder, pinned tiny.en recognition, packaged 4B model and Studio voice. In a second capture the request “Can you pause for a moment?” stopped the turn locally. Two transcription responses, one chat request and one speech response were observed. The recorder tracks ended.
- A separate source-host check loaded WebView2 with Studio, showed a real tray icon, registered the shortcut, hid the window, restored it via a posted hotkey message, and shut down the tray, shortcut and service. A physical keypress was not tested.

## v0.26 Windows checks on 13 December 2026

- A Windows x64 Starter build on the RTX 3060 Ti answered a relaxation prompt with Qwen3 0.6B Q8. From clicking Send to the browser speaking state took 2,414 ms. Escape to idle took 8 ms. An initial ZIP extracted into a fresh directory reached speaking in 2,958 ms and idle after Escape in 6 ms. After the composer fix in 3355600 the same test on a fresh extraction took 2,884 ms and 7 ms respectively. These are individual UI measurements, including process startup. They do not measure acoustic latency. An earlier run during development took 8,752 ms. Concurrency and cache state varied. We moved weight verification to startup, retained executable checks and disabled terminal colors.
- Five sequential requests to the packaged Starter chat API asked for one sentence reminding the user to rehearse. The elapsed times to the first nonempty response chunk were 1,988, 1,320, 1,316, 1,343 and 1,341 ms. Median first chunk was 1,341 ms and median completion was 1,521 ms. Each request launched its own model process. This test excluded speech and the browser.
- With the same unmodified llama.cpp b13171 files, one short invitation used all 29 layers on Vulkan in 1.35 s. Forcing CPU only took 2.69 s. These are standalone process times from single runs, unsuitable as throughput or model quality claims.
- Seven rendered looks passed the 3D browser suite on software WebGL and NVIDIA D3D11. In the packaged test three camera compositions each produced 691,200 RGB bytes and different frame checksums. No physical virtual camera test.
- Microsoft David Desktop produced 33 native events and 30 timed poses in a 4.7 s English clip. Strict checks used native sample offsets at two rates and public synthesis at a third. Automated checks covered 18 phrase/rate combinations. No evidence of precise acoustic phoneme alignment or other voices.
- Isolated faster-whisper 1.2.1 with tiny.en, CPU int8, VAD and beam size 1 transcribed a 4.7 s synthesized clip in 924 ms including initial load, then 340 and 326 ms. It wrote “Open Presence” for “OpenPresence”. These checks used an isolated test environment and synthetic speech. Whisper is not in the default package.
- Synthetic Chrome headphone interruption initially lost the opening words in “Can you pause for a moment?” A 600 ms Web Audio delay on the opted-in recording branch restored the entire sentence on two local WebM/Opus to Whisper runs. Playback stopped 550 ms and 510 ms after injected audio started. Transcription took 378 ms and 395 ms. The chat leg was a fixture. Physical echo and conversational accuracy remain open.
- Windows WebView2 and the tray started, the window hid and returned on an injected hotkey message after real registration, and the service and controls shut down. The physical key chord was not pressed.

## v0.25 physical RTX 3060 Ti run

Windows, NVIDIA RTX 3060 Ti 8 GB, driver 621.01. Chromium reported ANGLE NVIDIA Direct3D11 with WebGL 2 after enabling GPU and the D3D11 backend. At 1440 × 900 during actual Windows speech with a customized 3D human, 157 browser animation callbacks had a median interval of 16.7 ms, p95 of 16.8 ms and maximum of 33.3 ms. This is a short scheduling sample. It does not measure physical display refresh. CI uses SwiftShader separately.

The official llama.cpp b13171 Vulkan x64 Windows archive matched GitHub SHA256 71436f810fce3195ce5f90603184cc14da31f5401c60d1624ef8c723ff74a0cd. Used the Qwen3 0.6B Q8_0 file identified below. The server reported 29/29 layers offloaded, a 604.15 MiB Vulkan model buffer and 157.65 MiB CPU-mapped model buffer. Whole-device memory snapshots were 1,750 MiB before launch and 2,434 MiB during warm-up. Other programs also use this GPU.

For reproduction, run llama-server with `-m MODEL --host 127.0.0.1 --port 18862 -c 2048 -t 5 --alias qwen3 --reasoning off -ngl 99 -np 1 --verbosity 4`. Use the compatible provider on `http://127.0.0.1:18862/v1`. The first observed server prompt evaluation took 4.95 seconds. After warm-up, timed from an HTTP client sending each single-turn /api/chat request until first nonempty streamed text and completion.

| Prompt | First text | Completion |
|---|---:|---:|
| Give me a two-line morning routine. | 328 ms | 560 ms |
| In one sentence, what makes the sky blue? | 233 ms | 290 ms |
| Give me one encouraging sentence before my talk. | 231 ms | 287 ms |

The model ignored the requested line count and gave an inadequate explanation for the sky color. Treat this as a connectivity and timing check only. Larger models, extended sessions, VRAM exhaustion, microphone-to-audio latency and concurrent workload guarantees remain untested.

### Packaged application check

After extracting the unsigned 0.25 portable ZIP into a new directory, we opened its loopback UI with Chromium on D3D11, saved a human assistant, reloaded and confirmed the selected look and mobile layout. A separate local Vulkan server reported all 29 layers on the RTX 3060 Ti. In one warm run the UI reached the speaking state 933 ms after starting the Send action and returned to idle 7 ms after starting Escape. These wall times include browser automation. They measure UI state changes, not acoustic onset or microphone interruption. The camera compositor returned three distinct 640 × 360 RGB frames for human, dragon and rabbit without opening a physical camera. A separate WebView2 desktop run reported the NVIDIA adapter, loaded the human rig, displayed the tray icon and restored the hidden window via a synthetic hotkey message.

## Reproducible first test

In AI Engine, choose Set up local AI, check hardware, select a local model and use Run local inference test. It sends a fixed synthetic prompt and reports time to first text, total elapsed time and characters per second. It uses no personal text or key. The numbers include model loading and are not tokens per second or GPU-specific throughput.

For the target PC, record OS, CPU, RAM, GPU/driver, free VRAM, Ollama version, exact model tag/digest and quantization, context settings, power mode and voice/renderer settings. Run one cold start, then at least 20 identical warm trials per model with the same prompt/context; report median and p95 first-text and total time, errors, and peak VRAM/RAM. Do not compare across changed settings without noting them. Measure real microphone end-of-turn to first audible reply with consent and a synthetic utterance; record transcript accuracy and false interruptions separately. Measure avatar frame time, CPU/GPU load and dropped camera frames across idle/speaking/meeting use. Test low-memory failure and recovery without falling back to a paid API.

| Configuration | First text p50/p95 | Total p50/p95 | Peak VRAM/RAM | Result |
|---|---|---|---|---|
| RTX 3060 Ti / Qwen3 1.7B | Not measured | Not measured | Not measured | Pending |
| RTX 3060 Ti / Qwen3 4B | Not measured | Not measured | Not measured | Pending |
| CPU-only / lightweight model | Not measured | Not measured | Not measured | Pending |

The current hardware recommendation is an unbenchmarked starting heuristic. The app-data volume may differ from the actual model-storage volume.


## Actual CPU smoke — 2026-12-13

[GitHub run 49083563957](https://github.com/ThimuthN/OpenPresence/actions/runs/49083563957), commit `c38bb2b07cf25c161b6eb86143c49b8345d28a9f`. GitHub-hosted Linux CPU runner, Ollama 0.40.21, Qwen3 0.6B digest `7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435`. Synthetic bicycle prompt. First text 1229 ms; total 2692 ms; 452 characters, 90 chunks, 167.9 characters/s including loading. Separate real chat reply: 32 characters; system-generated speech: 2.679 s, 22050 Hz, 23 timed viseme events. No physical GPU, microphone, neural TTS, semantic model or meeting was involved. One smoke sample, not percentile measurements or end-to-end response latency. The first attempt failed on a transient container startup connection reset; the bounded readiness retry passed. Evidence artifact is attached to the run.


## Actual CPU neural speech smoke — 2026-12-13

[GitHub run 49102240582](https://github.com/ThimuthN/OpenPresence/actions/runs/49102240582), v0.16 commit `703fcea00ba031692d6ee9ec086cbe1bb0c3fef7`. Kokoro af_heart and Faster Whisper tiny.en on CPU. Three repetitions of a fixed synthetic phrase produced 4.4 s of audio each and the correct transcript. Synthesis: 9.313 s cold (includes loading/download), 1.468 s and 1.362 s warm. Recognition: 0.997 s cold, 0.342 s and 0.342 s warm. Native codec/decoded-duration checks passed. These are not microphone, conversational latency, p95, or physical RTX measurements.

## v0.23 verification boundary

In the earlier v0.23 run, Windows WebView2/tray and packaged PCM checks were run on 2026-12-13, but no conversational latency, physical microphone accuracy, GPU throughput, OOM recovery or new inference measurement was taken. Native SAPI helper compiled; the separate strict check failed with 4698 ms audio and zero events/poses. Do not turn these build/functional results into performance or timing claims. The target-hardware percentile table above remains unmeasured.

## v0.24 Windows developer run

A Playwright Chromium session at 1440 × 900 measured 158 consecutive animation frame intervals around Windows voice preview on the portrait stage. Median 16.7 ms, p95 16.7 ms, maximum 33.3 ms. To repeat, collect requestAnimationFrame timestamp differences starting immediately before Preview voice and stop 2.3 seconds after the stage enters speaking. This short browser scheduling sample does not measure displayed GPU frames or microphone latency.

A separate recording used llama.cpp b13171 with five CPU threads and Qwen3-0.6B-Q8_0.gguf (SHA256 9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031). The compatible endpoint streamed text on loopback. A naming request elicited a generic introduction. A second request for encouragement yielded a short relevant answer. No model weights or llama.cpp runtime are bundled.
