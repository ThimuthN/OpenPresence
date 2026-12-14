"""Exercise the offline packaging boundary without bundling actual weights in CI."""
from hashlib import sha256
from zipfile import ZipFile

import pytest

from scripts import pack_starter


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    archive = tmp_path / 'runtime.zip'
    with ZipFile(archive, 'w') as source:
        source.writestr('llama-completion.exe', b'fixture')
        source.writestr('llama-server.exe', b'excluded')
        source.writestr('../outside.dll', b'excluded')
    model = tmp_path / 'model.gguf'
    model.write_bytes(b'weights')
    monkeypatch.setattr(pack_starter, 'ARCHIVE_SHA256', sha256(archive.read_bytes()).hexdigest())
    monkeypatch.setattr(pack_starter, 'FILES', {
        'llama-completion.exe': sha256(b'fixture').hexdigest(),
        'qwen.gguf': sha256(b'weights').hexdigest(),
    })
    return archive, model, tmp_path / 'output'


def test_stages_only_manifest_and_notices_and_preserves_existing_output(inputs):
    archive, model, output = inputs
    pack_starter.pack(archive, model, output)
    notices = {f'LICENSE-{name}.txt' for name in pack_starter.LICENSES}
    assert {entry.name for entry in output.iterdir()} == notices | set(pack_starter.FILES)
    assert all((output / name).stat().st_size > 0 for name in notices)
    assert (output / 'qwen.gguf').read_bytes() == b'weights'
    with pytest.raises(FileExistsError):
        pack_starter.pack(archive, model, output)
    assert (output / 'llama-completion.exe').read_bytes() == b'fixture'


@pytest.mark.parametrize('damaged', ['archive', 'model', 'member'])
def test_invalid_hash_never_publishes_partial_runtime(inputs, damaged):
    archive, model, output = inputs
    if damaged == 'archive':
        archive.write_bytes(b'invalid')
    elif damaged == 'model':
        model.write_bytes(b'invalid')
    else:
        pack_starter.FILES['llama-completion.exe'] = '0' * 64
    with pytest.raises(ValueError, match='SHA-256'):
        pack_starter.pack(archive, model, output)
    assert set(output.parent.iterdir()) == {archive, model}


def test_upgrade_requires_opt_in_and_checks_its_own_digest(inputs, monkeypatch):
    archive, model, output = inputs
    monkeypatch.setattr(pack_starter, 'QWEN_4B_DIGEST', sha256(b'larger').hexdigest())
    with pytest.raises(ValueError, match='SHA-256'):
        pack_starter.pack(archive, model, output, variant='4b', hardlink=True)
    model.write_bytes(b'larger')
    with pytest.raises(ValueError, match='SHA-256'):
        pack_starter.pack(archive, model, output)
    pack_starter.pack(archive, model, output, variant='4b', hardlink=True)
    assert (output / 'qwen.gguf').samefile(model)
    assert 'Qwen3-4B-Q4_K_M.gguf' in (output / 'LICENSE-SOURCES.txt').read_text(encoding='utf-8')


def test_rejects_unsupported_package_variant(inputs):
    with pytest.raises(ValueError, match='variant'):
        pack_starter.pack(*inputs, variant='unreviewed')


def test_local_install_uses_verified_destination_for_first_launch(inputs, monkeypatch):
    from openpresence import weight_check
    archive, model, output = inputs
    monkeypatch.setattr(weight_check, '_identity', lambda f: [123, 456, 7])
    pack_starter.pack(archive, model, output, local_install=True)
    assert len(list(output.glob('.verified-*.json'))) == 1
    digest = pack_starter.FILES['qwen.gguf']
    with (output / 'qwen.gguf').open('rb') as f:
        assert weight_check.verified(f, digest, receipts=output)
        assert f.tell() == 0
    monkeypatch.setattr(weight_check, '_identity', lambda f: [123, 456, 8])
    (output / 'qwen.gguf').write_bytes(b'changed')
    with (output / 'qwen.gguf').open('rb') as f:
        assert not weight_check.verified(f, digest, receipts=output)
        assert f.tell() == 7


def test_local_install_does_not_trust_receipt_at_source(inputs, monkeypatch):
    from openpresence import weight_check
    archive, model, output = inputs
    monkeypatch.setattr(weight_check, '_identity', lambda f: [123, 456, 7])
    with model.open('rb') as f:
        assert weight_check.verified(f, pack_starter.FILES['qwen.gguf'], receipts=model.parent)
    model.write_bytes(b'changed')
    with pytest.raises(ValueError, match='SHA-256'):
        pack_starter.pack(archive, model, output, local_install=True)
    assert not output.exists()
