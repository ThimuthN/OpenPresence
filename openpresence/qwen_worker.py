"""Private pipe worker for the optional CUDA VoiceDesign environment.

Run only via qwen_voice. No HTTP, reference audio, model URLs or code downloads.
"""
import base64
import json
import os
import re
import sys
import textwrap


def phrases(text):
    # Keep short, closely related sentences together for more natural pacing.
    clean = re.sub(r'<\|[^<>]{0,128}\|>', '', text)
    clean = ' '.join(clean.split())
    if not clean:
        raise ValueError('No speakable input')
    for part in textwrap.wrap(clean, width=240, break_on_hyphens=False):
        yield part


def generate(model, request):
    import numpy as np
    import torch
    direction = request['instruct']
    for phrase in phrases(request['text']):
        # Reset the sampling sequence to reduce speaker drift across short turns.
        torch.manual_seed(47)
        pieces = model.generate_voice_design_streaming(
            text=phrase, language='English', instruct=direction, chunk_size=3,
            temperature=0.78, top_p=0.95, max_new_tokens=400,
        )
        for audio, rate, _ in pieces:
            if rate != 24000 or not np.isfinite(audio).all():
                raise ValueError('Invalid samples')
            if audio.size:
                yield (np.clip(audio, -1, 1) * 32767).astype('<i2').tobytes()


def serve(model, source, send):
    for line in source:
        request = json.loads(line)
        del line
        _speak(model, request, source, send)
        del request
        send({'done': True})


def _speak(model, request, source, send):
    for pcm in generate(model, request):
        send({'pcm': base64.b64encode(pcm).decode('ascii')})
        if source.readline() != 'next\n':
            return


def main():
    if os.name == 'nt':
        # Reset PyInstaller's inherited DLL search directory before importing CUDA.
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    pipe = sys.stdout
    sys.stdout = sys.stderr

    def send(data):
        print(json.dumps(data), file=pipe, flush=True)

    try:
        import torch
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
            send({'error': 'cuda'})
            return
        from faster_qwen3_tts import FasterQwen3TTS
        torch.set_num_threads(2)
        model = FasterQwen3TTS.from_pretrained(
            sys.argv[1], device='cuda', dtype=torch.bfloat16,
            attn_implementation='sdpa', max_seq_len=1024, local_files_only=True,
        )
        model.warmup()
        serve(model, sys.stdin, send)
    except (EOFError, BrokenPipeError):
        return
    except Exception as exc:
        send({'error': 'memory' if 'out of memory' in str(exc).lower() else 'inference'})
        if os.getenv('OPENPRESENCE_QWEN_DEBUG') == '1':
            raise


if __name__ == '__main__':
    main()
