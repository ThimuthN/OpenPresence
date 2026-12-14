# Local Voice Design for Windows

Choose a character, open **Voice & personality**, choose **Voice Design** and listen before saving. Start with Warm, Bright, Calm or Direct. Rewrite the direction in plain English. For example, try “A soft, warm alto. Talk to one friend over coffee. Quick, amused start, then slow down a little for the question.” Keep the separate personality field about how the character answers. **Reset direction** restores the preset. Clearing the private opening keeps the character from adding a greeting.

This experiment uses [Qwen3-TTS 12Hz 1.7B VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign). The direction guides the acoustics. The model can sound different on another line. It does not guarantee a consistent actor, accent, name pronunciation or feeling. No voice samples, reference microphone recordings or celebrity identities are needed. Pace is part of the direction. Studio's percentage blend applies only to the separate Studio engine.

The voice editor checks whether the local worker has completed model warmup and GPU synchronization. Checking the status does not start the model or transmit your voice direction. A loaded model may still need to prepare the selected direction and generate the first samples. Initial loading on an external drive can take several minutes.

## Setup

Use a checkout you control, Windows x64, CPython 3.11 for the separate voice environment, a compatible NVIDIA GPU with BF16 support and a CUDA 13.2 compatible driver. The normal install still works without any of these optional voice dependencies. The app and voice environments can use different Python versions. Allow at least 16 GB free on the destination drive. Expect about 7 GB of downloads. The setup does not install or update system drivers.

1. Complete the ordinary source setup using `Start OpenPresence.cmd`. Close that app before launching another instance.
2. Run `Start With Voice Design.cmd`. First setup creates a dedicated environment under `build\voice-design`. It downloads fixed wheels and a pinned model, verifies the model and synthesizes short, fixed test phrases. No user conversation is used in this test.
3. In the app, set a voice on the chosen character and select **Speak replies**. Keep the drive connected. To use the regular runtime without reserving GPU memory, close the app and run the standard launcher. A saved Voice Design selection remains saved. Switch engines explicitly if the add-on is missing.

For an existing installation, run the following from the checkout. Replace the directory with your trusted local add-on folder. Use an empty output folder for new test clips.

```powershell
$root = (Resolve-Path .\build\voice-design).Path
.\.venv\Scripts\python.exe -m scripts.stage_qwen $root --verify-only
.\.venv\Scripts\python.exe -m scripts.check_voice_design $root --samples .\build\listening-test
$env:OPENPRESENCE_QWEN_TTS_DIR = $root
$env:OPENPRESENCE_QWEN_PRELOAD = '1'
.\.venv\Scripts\python.exe run.py --browser
```

Set the same two variables before starting a 0.32 portable executable to use an existing add-on with it. Omit preloading to defer model initialization to the first request. Never point the environment at an untrusted Python installation. Configuration and model hashes do not validate the interpreter or its dependencies.

## How the voice path works

- The private conversation and audition paths use an authenticated stream of 24 kHz mono PCM. The player queues successive chunks on the Web Audio clock. It stops queued audio on cancellation. Dropped or incomplete streams report an error. A stopped generation can require a new model load if the worker does not answer promptly.
- One private subprocess hosts [faster-qwen3-tts](https://github.com/andimarafioti/faster-qwen3-tts) and the [community Transformers port](https://pypi.org/project/qwen-tts-hf/). Input and audio travel over anonymous pipes. Runtime Hub access is disabled. The worker loads only the staged model and its speech tokenizer. No network listener, automatic cloud fallback or conversation audio cache is added. The idle worker is released after five minutes, or 30 minutes with preloading.
- For a familiar sound across phrases, the worker creates one fixed, synthetic line per direction and keeps the last eight cues in memory. These cues condition later phrases. They are never played to participants. Changing a direction, eviction or a worker restart can change the sound. This relies on internal methods of the pinned inference library. Check speaker consistency, pauses, clipping and cancellation when changing versions.
- The Voice Design launcher sets `OPENPRESENCE_QWEN_QUICK_START=1`. On a trusted local NTFS installation this allows the two large voice weight files and bundled Starter GGUF to reuse a successful verification when volume and file IDs, size, creation, write and change times still match. A missing or changed record requires a full hash. Other files still get full checks. A receipt is only a speed optimization. Anyone who can write to the trusted installation could forge one. Leave this option unset for full hashing, or use the explicit verification command above. Never rely on receipts for installation or distribution verification.
- The optional launcher keeps the included 4B chat model on CPU to leave space for speech. During opted-in preloading or after an eligible turn, a two-thread background task can prepare the exact public factory Nova instructions for reuse. Custom profiles, retrieval, meeting prompts and private history are excluded from this cache. The preparation job can compete for CPU on the next turn. Closing the app releases the snapshot.
- In a direct WebRTC call or shared presenter tab, OpenPresence prepares a complete WAV for the review flow. Only approved audio can be shared. A separate Joinly bot still speaks with the engine configured inside Joinly. Never assume it will use this voice. See [meeting verification](MEETINGS.md).
- Speech synthesis here is in English. The avatar follows audio level. Native per-phoneme timing, full-duplex capture and physical echo cancellation are separate work.

## Diagnostics and limitations

If no Voice Design option appears, check the exact root path, `venv\Scripts\python.exe` and the `model` subfolder. If verifying a download fails, check the reported file before retrying. The installer avoids replacing unexpected existing model files. A cold start verifies 4.5 GB, initializes the Python runtime and prepares CUDA graphs. Close GPU-heavy applications if allocation fails. Select Studio or Kitten if the hardware cannot sustain generation.

The isolated lock deliberately omits the upstream web demo dependency Gradio. It replaces the upstream Accelerate pin with a newer version after advisory review. Generic `pip check` reports these exceptions. Do not install this environment into the main application. Wheel hashes lock artifacts, without certifying all dependencies safe to redistribute. Review [third-party notices](../THIRD_PARTY_NOTICES.md), [benchmarks](../BENCHMARKS.md) and [release holds](../ACCEPTANCE.md).
