# Voice and personality

For an NVIDIA GPU on Windows, [install Voice Design](VOICE_DESIGN.md) to describe the sound in your own words. Leave the personality field for the way your companion answers.

## Make Cat your own

1. Choose **Change look → Cat → Save look**. Open the voice control beside the message box.
2. Choose **Playful** or write your own instructions. Try “Keep the jokes gentle. If I sound worried, help me pick one thing I can do in two minutes.”
3. Keep “Meow!” in **First reply in a private chat** or clear it. Try **Studio → Heart**, blend in **Bella** at **35%** and set the pace to **0.96×**. Use **Hear a sample** to watch and listen. The preview uses a short example line. It never sends a message to the model.
4. Choose **Save for this look**. Enable **Speak replies** for audible chat. Start an empty conversation to hear the opening. It is added to the first reply only. Returning to a conversation with history keeps that history.
5. Switch to Presenter and try **Direct**, Michael and “All right.” Return to Cat to recover the earlier choices. Changing clothes keeps the same settings. **Use agent defaults** removes this character's overrides.

![Cat in the Windows voice editor](voice-studio-windows.png)

The personality controls the wording requested from the text model. The voice, blend and pace control the sound. The tone buttons supply editable writing suggestions. They do not train a model or guarantee an emotion. Studio interpolates two voices with the same accent. At 35%, the second contributes 35% of the voice vector. There is no voice cloning or microphone capture in this editor.

Settings are stored locally per agent and character, including one common profile for imported portraits. Treat the personality and opening as conversation content. They may reach your selected inference service through the prompt or history. Keep secrets out. Auditioning or cancelling leaves the saved profile alone. On a PC missing a saved voice, you can edit the personality without discarding that voice. Older four-voice packs still work.

Private openings never authorize meeting speech. Keep the AI visible, ask everyone for permission and review each answer before sharing. The local presenter and direct call can use local speech. A separate Joinly participant uses its own speech engine and can sound different. See [presenter](PRESENTER.md) and [direct calls](DIRECT_CALLS.md).

## Run locally

Standard builds use the system voice. The optional Studio pack adds 16 English voices. The separate Kitten Nano pack adds Jasper and Bella with its own engine. Both use local CPU inference and English dictionaries. Names, numbers and non-English input still need listening tests.

For a source checkout with the base dependencies installed, run these commands in PowerShell from the project root. Staging downloads pinned assets. Speech playback uses local files.

```powershell
python -m pip install -r requirements-studio.txt
python scripts/stage_voice.py
python scripts/stage_kitten.py build/kitten_voice
$env:OPENPRESENCE_STUDIO_DIR = (Resolve-Path build/studio_voice).Path
$env:OPENPRESENCE_KITTEN_DIR = (Resolve-Path build/kitten_voice).Path
python run.py
```

Omit both Kitten lines for Studio alone. For Windows packaging follow the [Starter build prerequisites](STARTER.md#studio-build). Keep the license files with your build. Model licenses alone do not establish the rights history of every speaker recording. See [third-party notices](../THIRD_PARTY_NOTICES.md).

## How the models were chosen

Criteria were natural short replies, local privacy, latency while another model is running, speaker control, package size and redistribution terms. [Local measurements](../BENCHMARKS.md) include a real two-turn run. A single listener and a few utterances cannot settle naturalness.

| Candidate | Decision and evidence |
| --- | --- |
| [Kokoro 82M ONNX](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/tree/1939ad2a8e416c0acfeecc08a694d14ef25f2231) | Keep the quantized Studio graph and expand the [voice selection](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md). The full precision graph ran faster on three lines here, but adds about 233 MB. Informal listening did not establish a clear quality gain. |
| [Kitten Nano 0.8 INT8](https://huggingface.co/KittenML/kitten-tts-nano-0.8-int8/tree/84781d74e29ee25217551556398b42f80593a813) and [Mini](https://huggingface.co/KittenML/kitten-tts-mini-0.8/tree/c02725660cea441db4c383af69f1f26f5cd00947) | Offer Nano as the faster experimental choice for short English turns. The app checks model bytes, loads plain speaker vectors and uses the existing ONNX runtime. See [upstream code license](https://github.com/KittenML/KittenTTS/blob/0c61f684b54fe962e4b7c2fa0285ed75f64ad402/LICENSE). |
| [Qwen3-TTS 1.7B VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) | Optional Windows GPU worker for a voice described in words. The tradeoff is a multi-gigabyte runtime and a long cold start. The smaller CustomVoice 0.6B implementation [disables instructions](https://github.com/QwenLM/Qwen3-TTS/blob/main/qwen_tts/inference/qwen3_tts_model.py) as reflected in the [feature matrix](https://github.com/QwenLM/Qwen3-TTS/blob/main/README.md). |
| [Pocket TTS](https://huggingface.co/kyutai/pocket-tts) | Candidate for multilingual CPU tests. Check attribution and reference-audio consent before enabling imported voices. |
| [Chatterbox Turbo](https://huggingface.co/ResembleAI/chatterbox-turbo) | Explicit laughter and other performance tags are interesting for character acting. Require controlled tags and preserve watermarking. |
| [Supertonic 3](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE) | Review the model's OpenRAIL restrictions separately from the runtime before shipping. |

Kokoro and Kitten deliver audio one text segment at a time. Voice Design streams shorter chunks for private playback. All three use the audio level to animate speech. For the next listening panel, randomize loudness-matched clips of the same lines. Include interruptions, reassuring answers, names and dates. Record listener preferences separately from timing and error rates.
