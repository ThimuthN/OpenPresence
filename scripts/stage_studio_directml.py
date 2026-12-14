"""Build an optional DirectML graph locally with onnx 1.20.1. No downloads."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from openpresence.local_voice import DML_ASSET, DML_FILE, _read
from scripts.stage_voice import verify


def convert(data):
    import onnx

    graph = onnx.load_from_string(data)
    changed = 0
    for node in graph.graph.node:
        if node.op_type != 'ConvTranspose':
            continue
        attrs = {item.name:item for item in node.attribute}
        if 'output_padding' not in attrs or list(attrs['output_padding'].ints) != [1]:
            continue
        # A one-sample extension on the right cancels the one-sample crop
        # on that edge. DirectML rejects output_padding for these grouped layers.
        if list(attrs['pads'].ints) != [1, 1]:
            raise ValueError('Unexpected transposed convolution padding.')
        attrs['pads'].ints[1] = 0
        node.attribute.remove(attrs['output_padding'])
        changed += 1
    if changed != 3:
        raise ValueError('Unexpected Studio graph.')
    onnx.checker.check_model(graph)
    return verify(graph.SerializeToString(), DML_ASSET)


def stage(directory):
    output = directory / DML_FILE
    data = convert(_read(directory, 'model_quantized.onnx'))
    if output.exists():
        _read(directory, DML_FILE)
    else:
        with output.open('xb') as stream:
            stream.write(data)
    print(f'Verified {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    stage(parser.parse_args().directory)
