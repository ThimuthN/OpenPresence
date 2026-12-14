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


# Only this fixed sentence is used to establish a synthetic speaker. Its audio
# is never returned. Directions and the resulting codes stay in the worker.
CUE = 'How can I help you today?'
SAMPLES_PER_FRAME = 1920  # Pinned 12.5 Hz tokenizer at 24 kHz.


class Designer:
    """Reuse the same short vocal context across turns without a second model."""

    def __init__(self, model):
        from functools import lru_cache
        self.model = model
        self.cue = lru_cache(maxsize=8)(self._cue)

    def _codes(self, text, direction, context=None):
        import torch
        from faster_qwen3_tts.streaming import fast_generate_streaming
        # Pinned faster-qwen3-tts 0.5.4 internal API. Place codebook embeddings
        # after the complete text prompt, exactly as in audio continuation.
        torch.manual_seed(47)
        model = self.model
        _, talker, config, inputs, mask, trailing, pad = model._prepare_generation_custom(
            text=text, language='English', speaker=None, instruct=direction, non_streaming_mode=True,
        )
        if context is not None:
            inputs = torch.cat((inputs, context + pad), dim=1)
            mask = torch.cat((mask, mask.new_ones((1, context.shape[1]))), dim=1)
        if inputs.shape[1] + 32 >= model.talker_graph.max_seq_len:
            raise ValueError('Prompt too long')
        for ids, _ in fast_generate_streaming(
            talker, inputs, mask, trailing, pad, config, model.predictor_graph, model.talker_graph,
            max_new_tokens=400 if context is not None else 64, chunk_size=3, temperature=.78, top_p=.95,
        ):
            yield ids

    def _cue(self, direction):
        import torch
        frames = torch.cat(list(self._codes(CUE, direction)), dim=0)
        if not 3 <= len(frames) < 64:
            raise ValueError('Invalid speaker cue')
        talker = self.model.model.model.talker
        context = talker.get_input_embeddings()(frames[:, 0])
        for index, layer in enumerate(talker.code_predictor.get_input_embeddings(), 1):
            context = context + layer(frames[:, index])
        return frames[-30:], context.unsqueeze(0)

    def prepare(self, direction):
        import torch
        with torch.inference_mode():
            self.cue(direction)

    def samples(self, phrase, direction):
        import torch
        with torch.inference_mode():
            frames, context = self.cue(direction)
            decoder = self.model.model.model.speech_tokenizer
            for part in self._codes(CUE + ' ' + phrase, direction, context):
                # Decode with left context to avoid discontinuities. Only the
                # new code frames belong to the requested sentence.
                frames = torch.cat((frames, part), dim=0)[-30:]
                audio, rate = decoder.decode({'audio_codes': frames.unsqueeze(0)})
                current = audio[0].flatten()
                if hasattr(current, 'cpu'):
                    current = current.cpu().numpy()
                if rate != 24000 or len(current) != len(frames) * SAMPLES_PER_FRAME:
                    raise ValueError('Unexpected tokenizer output')
                yield current[-len(part) * SAMPLES_PER_FRAME:]


def trim_start(chunks):
    """Keep 25 ms of lead-in. Never gate quiet sounds after speech starts."""
    import numpy as np
    tail = None
    started = False
    for audio in chunks:
        if not np.isfinite(audio).all():
            raise ValueError('Invalid samples')
        if started:
            yield audio
            continue
        if tail is not None:
            audio = np.concatenate((tail, audio))
        onset = np.flatnonzero(np.abs(audio) >= .006)
        if onset.size:
            started = True
            yield audio[max(0, int(onset[0]) - 600):]
        else:
            tail = audio[-600:]


def generate(model, request):
    import numpy as np
    direction = request['instruct']
    for phrase in phrases(request['text']):
        for audio in trim_start(model.samples(phrase, direction)):
            if audio.size:
                yield (np.clip(audio, -1, 1) * 32767).astype('<i2').tobytes()


def serve(model, source, send):
    for line in source:
        request = json.loads(line)
        del line
        if request.get('prepare'):
            model.prepare(request['instruct'])
        else:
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
        torch.cuda.synchronize()
        designer = Designer(model)
        send({'ready': True})
        serve(designer, sys.stdin, send)
    except (EOFError, BrokenPipeError):
        return
    except Exception as exc:
        send({'error': 'memory' if 'out of memory' in str(exc).lower() else 'inference'})
        if os.getenv('OPENPRESENCE_QWEN_DEBUG') == '1':
            raise


if __name__ == '__main__':
    main()
