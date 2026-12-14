"""Exercise actual local VoiceDesign generation without chat, a microphone or a call."""
import argparse
from array import array
import json
import os
from pathlib import Path
import threading
from time import perf_counter
import wave

from openpresence import qwen_voice as engine

SAMPLES = [
    ('qd_warm', 'Hey, what are we working on today?'),
    ('qd_warm', 'Meow! What are we working on today?'),
    ('qd_bright', 'Meow! What are we working on today?'),
    ('qd_calm', "All right. Let's get you ready for that call."),
    ('qd_direct', "All right. Let's get you ready for that call."),
    ('qd_warm', "We launch on June eighteenth, and Priya's running the demo."),
]


def trial(voice, text, output=None):
    start = perf_counter()
    frames = []
    audible = None
    peak = 0
    ready = 0
    gap = 0

    def receive(data):
        nonlocal ready, peak, audible, gap
        now = perf_counter() - start
        if frames:
            gap = max(gap, now - ready)
        ready = max(ready, now) + len(data) / (2 * engine.SAMPLE_RATE)
        pcm = array('h', data)
        level = max(map(abs, pcm))
        peak = max(peak, level)
        if audible is None and level > 200:
            audible = now
        frames.append((now, data))

    engine._render(engine._request(text, voice, None), receive, threading.Event())
    elapsed = perf_counter() - start
    if not frames or audible is None or peak < 1000:
        raise RuntimeError('Speech test produced no usable signal.')
    pcm = b''.join(packet for _, packet in frames)
    if output:
        with output.open('xb') as stream, wave.open(stream, 'wb') as wav:
            wav.setparams((1, 2, engine.SAMPLE_RATE, 0, 'NONE', 'NONE'))
            wav.writeframes(pcm)
    return dict(voice=voice, first_packet=round(frames[0][0], 3),
                first_nonquiet_packet=round(audible, 3), elapsed=round(elapsed, 3),
                audio=round(len(pcm) / (2 * engine.SAMPLE_RATE), 3),
                longest_starvation=round(max(0, gap), 3), chunks=len(frames), peak=peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='Folder containing venv and model')
    parser.add_argument('--samples', type=Path, help='Create a new folder of fixed WAV test lines')
    args = parser.parse_args()
    os.environ['OPENPRESENCE_QWEN_TTS_DIR'] = str(args.directory.resolve())
    if not engine.available_voices():
        parser.error('Check the voice environment and staged model files.')
    if args.samples:
        args.samples.mkdir(parents=True, exist_ok=False)
    try:
        for i, (voice, text) in enumerate(SAMPLES):
            output = args.samples / f'{i + 1:02}-{voice}.wav' if args.samples else None
            print(json.dumps(trial(voice, text, output)), flush=True)
    finally:
        engine.close()


if __name__ == '__main__':
    main()
