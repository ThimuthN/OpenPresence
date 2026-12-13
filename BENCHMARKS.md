# Benchmarks and measurement protocol

No physical RTX 3060 Ti results are available. Do not infer performance from fixture timings or test counts.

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

Actual local Windows WebView2/tray and packaged PCM checks were run on 2026-12-13, but no conversational latency, physical microphone accuracy, GPU throughput, OOM recovery or new inference measurement was taken. Native SAPI helper compiled; the separate strict check failed with 4698 ms audio and zero events/poses. Do not turn these build/functional results into performance or timing claims. The target-hardware percentile table above remains unmeasured.

## v0.24 Windows developer run

A Playwright Chromium session at 1440 × 900 measured 158 consecutive animation frame intervals around Windows voice preview on the portrait stage. Median 16.7 ms, p95 16.7 ms, maximum 33.3 ms. To repeat, collect requestAnimationFrame timestamp differences starting immediately before Preview voice and stop 2.3 seconds after the stage enters speaking. This short browser scheduling sample does not measure displayed GPU frames or microphone latency.

A separate recording used llama.cpp b13171 with five CPU threads and Qwen3-0.6B-Q8_0.gguf (SHA256 9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031). The compatible endpoint streamed text on loopback. A naming request elicited a generic introduction. A second request for encouragement yielded a short relevant answer. No model weights or llama.cpp runtime are bundled.
