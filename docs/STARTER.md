# Windows Starter preview

The [optional Voice Design launcher](VOICE_DESIGN.md) can reuse a verification receipt for an unchanged local GGUF on Windows NTFS. Executables and DLLs still receive full verification. Use the ordinary launcher for full model hashing at startup.

Starter is an optional Windows x64 portable build. The standard GitHub Actions installer continues to ship without weights. Both use the same app code.

## Optional Voice Design

With an [existing Voice Design environment](VOICE_DESIGN.md), set `OPENPRESENCE_QWEN_TTS_DIR` to its absolute path before launching the executable. Add `OPENPRESENCE_QWEN_PRELOAD=1` to start preparing the voice and default prompt at launch. In this mode the included local chat model runs on CPU to leave GPU memory for speech. Close the app and clear the two variables to return to ordinary Starter behavior.

## First run

Extract the entire folder into a location you control. Run OpenPresence.exe. A new library starts with Nova using the Ink cat. Choose **Plan my day** or type a short request. The included engine is labeled with its model size in Settings. If you have already saved an engine, select the included model under **AI engine** and save the choice for this companion. No paid API or separate inference server is needed for the included model.

Use Windows x64 with WebView2, the Microsoft Visual C++ x64 runtime and a supported graphics driver. The model can use Vulkan on compatible hardware and has a CPU backend. Keep all DLLs and notices together. This preview is unsigned. Check the source, provenance and artifact integrity before running it. Do not disable operating system protections.

## Data and limits

- The runner starts a fresh llama.cpp completion process for each request. It opens no extra network listener. There is no automatic fallback to a remote provider.
- Prompt text goes into a temporary local file, outside the command line. It is removed when output starts or on normal cleanup. A crash can leave a file behind. The local SQLite library is also unencrypted. Keep sensitive content out of test prompts.
- Each prompt has a conservative 15,872 byte limit including conversation framing and any retrieved excerpts. Generation is limited to 384 tokens. Start a new chat or choose a larger model for long documents. Small models can be confidently wrong or stop mid-answer.
- Native Windows speech is included. Studio also includes English neural speech. The microphone recognizer, meeting engine and virtual camera drivers are separate. See the [setup guide](../README.md).
- The app checks executable and DLL hashes before launching the model and hashes the weights on startup or file changes. These checks help detect corruption. They cannot protect against an attacker who can modify an installed application or replace its verifier.

## Rebuild

1. Follow the source build instructions in the [README](../README.md), including the WebGL renderer. Build on Windows x64 with the Windows SDK and Visual Studio C++ tools for native visemes.
2. Obtain the exact [llama.cpp b13171 Vulkan archive](https://github.com/ggml-org/llama.cpp/releases/download/b13171/llama-b13171-bin-win-vulkan-x64.zip) and [Qwen3 0.6B Q8_0 GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) from their maintainers. Save as `build/vulkan.zip` and `build/qwen.gguf`. Review [license sources](../scripts/starter-licenses/LICENSE-SOURCES.txt) and [file hashes](../openpresence/starter_manifest.py).
3. From a command prompt run `"Build Windows Portable.cmd" starter`. The staging step verifies the archive and each required file, copies notices and refuses to overwrite an existing `build/starter` directory. Keep an earlier staging directory separately before rebuilding. The standard build without the argument omits these files.
4. Test a fresh extraction of the entire `dist/OpenPresence` folder in a clean Windows account. Check the included provider, loading, response, audio, cancellation, saved profile and license files. Repeat tests on CPU-only and low-memory machines before broader distribution.

Do not commit the downloaded archive, model or generated executable. Verify upstream licenses and all bundled runtime dependencies again before public distribution.

## Studio build

For development on Windows x64 with Python 3.13, use the same Vulkan archive as Starter and substitute the [Qwen3 4B Q4_K_M GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF/tree/bc640142c66e1fdd12af0bd68f40445458f3869b) as `build/qwen.gguf`. Start with an empty staging area. Run `"Build Windows Portable.cmd" studio`. This selects `--variant 4b`, installs the dependencies in `requirements-studio.txt`, fetches the verified English voice pack and includes its notices. Allow room for the 2.50 GB model, staging files and a separate PyInstaller output. A fresh profile selects Heart. Existing settings win.

For the optional Kitten Nano English voices, use `"Build Windows Portable.cmd" studio kitten` after staging the same 4B model. This adds the verified Nano graph and two voices. It shares Studio's dictionaries and runtime. A regular Studio build omits Kitten. Read the [voice guide](VOICES.md) before testing or redistributing a build.

For a source voice test only, install `requirements-studio.txt`, run `python scripts/stage_voice.py`, set `OPENPRESENCE_STUDIO_DIR` to the absolute path of `build/studio_voice` and set `OPENPRESENCE_REQUIRE_STUDIO_VOICE=1`. Run `python -m pytest tests/test_local_voice.py`. Keep the entire pack and notices together. English pronunciation uses a dictionary, approximate sounds for some unfamiliar capitalized names and a spelling fallback. Review names before relying on spoken answers. There is no phoneme timing track in this pack.

The private QA build also staged a pinned tiny.en recognizer and PyAV for testing. The Studio command omits those components. Do not distribute that QA folder while the dependency and redistribution review is open. No model, voice data or private build is published by the standard CI workflow.
