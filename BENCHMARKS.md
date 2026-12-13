# Benchmarks and measurement protocol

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
