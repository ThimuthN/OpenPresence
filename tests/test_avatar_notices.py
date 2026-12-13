import json

import pytest

from scripts.collect_avatar_notices import collect


def fixture(root, license_name='MIT'):
    vendor = root / 'web/vendor'
    vendor.mkdir(parents=True)
    package = root / 'node_modules/@example/avatar'
    package.mkdir(parents=True)
    (vendor / 'vrm-meta.json').write_text(json.dumps({'inputs': {'node_modules/@example/avatar/index.js': {}, 'avatar/vrm.js': {}}}))
    (package / 'package.json').write_text(json.dumps({'name': '@example/avatar', 'version': '1.0.0', 'license': license_name}))
    (package / 'LICENSE').write_text('Example license text')
    return package


def test_notices_from_actual_inputs(tmp_path):
    fixture(tmp_path)
    result = collect(tmp_path)
    assert '@example/avatar 1.0.0 (MIT)' in result
    assert 'Example license text' in result
    assert (tmp_path / 'web/vendor/THIRD_PARTY_LICENSES.txt').read_text(encoding='utf-8') == result


def test_unreviewed_license_rejected(tmp_path):
    fixture(tmp_path, 'UNLICENSED')
    with pytest.raises(ValueError, match='Review license'):
        collect(tmp_path)


def test_missing_notice_rejected(tmp_path):
    package = fixture(tmp_path)
    (package / 'LICENSE').unlink()
    with pytest.raises(ValueError, match='Missing or invalid'):
        collect(tmp_path)
