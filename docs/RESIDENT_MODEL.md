# Keeping the Windows model loaded

This is an opt-in Windows x64 preview. It works with the bundled model. A separate process retains the weights until exit and clears the model’s attention memory between requests. A caller still has to submit a question, and the organizer still approves every spoken answer. Preparing recognition uses generated silence and never asks for microphone access.

## Build a private preview

1. Follow the existing Windows packaging steps, including the pinned starter from `scripts/pack_starter.py`. Use a trusted installation directory. The helper uses the exact llama.cpp ABI in the starter manifest. Do not substitute DLLs.
2. In a Visual Studio x64 developer shell run `pwsh -File scripts/build_text_worker.ps1 -Headers ../work/text-headers`. The script obtains seven MIT-licensed headers from the same pinned llama.cpp revision as the Vulkan package, checks each SHA-256 and builds `native/bin/op-text.exe`. Use a clean dedicated header folder. Retain the starter notices.
3. Place the worker in `OpenPresence/_internal/native/bin`, alongside the packaged native helpers. Keep the verified runtime under `OpenPresence/_internal/starter`. Copy `scripts/start_conversation.cmd` beside the OpenPresence folder. The optional recognizer and Studio weights must already be included to use offline voice.
4. Launch with that command file. Watch the stage for the local model readiness notice. Choose the included engine and Studio speech. Launching the normal executable without the opt-in settings keeps on-demand text generation.

## Behavior and limits

- `OPENPRESENCE_KEEP_MODEL=gpu` requests Vulkan. The pinned engine chooses the available device. Set it to `cpu` for CPU inference. Configuring the separate VoiceDesign directory reserves the GPU for speech and selects CPU text generation. The conversation launcher instead uses the included speech engines.
- `OPENPRESENCE_WARM_RECOGNITION=1` preloads recognition in the packaged application. `OPENPRESENCE_QWEN_QUICK_START=1` enables the existing NTFS receipt optimization in a trusted install. The first verification still reads the entire model.
- The worker accepts up to 3,584 formatted UTF-8 bytes and returns at most 384 generated tokens. It uses greedy sampling, so repeated answers may be less varied. Longer prompts and unavailable workers use the existing one-shot runner with its context limit. Cancellation terminates the worker to discard any outstanding text. The next short turn may need a new load.
- Requests and token frames use anonymous pipes. The worker never opens a server or writes a prompt to disk. Clearing model state prevents attention reuse across turns and does not promise secure erasure of process memory. Sending conversation history intentionally still works.
- Measure launch through authenticated `/api/model-status` readiness separately from dictation, request to draft, time spent reviewing and approval to first received audio. Keep the app running between turns. Startup and memory usage vary with storage, GPU load and other apps. See [benchmarks](../BENCHMARKS.md).
