"""Kokoro model-predicted phone durations -> coarse visual poses.

KModel filters unknown symbols through its vocabulary, adds BOS/EOS and
predicts frames at 40 Hz. These are model alignments, not acoustic measurements.
Invalid or incompatible metadata falls back to the existing amplitude rig.
"""
import json
import math
from collections.abc import Mapping
from .espeak_timing import viseme

RATE = 24000
MAX_METADATA = 5500


def segment_poses(phones, predicted, vocab, samples, offset=0):
    if not isinstance(phones, str) or not 1 <= len(phones) <= 510 or not isinstance(vocab, Mapping):
        return None
    if predicted is None or samples <= 0:
        return None
    try:
        if hasattr(predicted, 'numel') and predicted.numel() > 512:
            return None
        if hasattr(predicted, 'detach'):
            predicted = predicted.detach().cpu().reshape(-1).tolist()
        elif hasattr(predicted, 'tolist'):
            predicted = predicted.tolist()
        known = [p for p in phones if vocab.get(p) is not None]
        if not known or not isinstance(predicted, (list, tuple)) or len(predicted) != len(known) + 2:
            return None
        if any(type(n) not in (int, float) or not math.isfinite(n) or n <= 0 or n != int(n) or n > 7200 for n in predicted):
            return None
        nominal = sum(predicted)*600
        # Reject incompatible duration conventions instead of inventing a timeline.
        if abs(nominal-samples) > max(3600, samples*0.08):
            return None
        positions = []
        cursor = 0
        for phone, frames in zip([' ', *known, ' '], predicted):
            shape = viseme(phone)
            if phone in 'ˈˌːˑ' and positions:
                shape = positions[-1][1]
            ms = int((offset+cursor*samples/nominal)*1000/RATE)
            if not positions or positions[-1][1] != shape:
                positions.append([ms, shape])
            cursor += frames*600
        return positions
    except (TypeError, ValueError, AttributeError, OverflowError):
        return None


def finish_poses(poses, samples):
    if not poses:
        return []
    result = []
    for ms, shape in poses:
        if result and ms == result[-1][0]:
            result[-1] = [ms, shape]
        elif not result or result[-1][1] != shape:
            result.append([ms, shape])
    end = samples*1000//RATE
    if result[-1][0] > end:
        return []
    if result[-1][0] == end:
        result[-1] = [end, 'closed']
    else:
        result.append([end, 'closed'])
    return result if len(result) <= 4096 and len(json.dumps(result, separators=(',',':'))) <= MAX_METADATA else []
