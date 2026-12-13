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
