from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import collect_desktop_sources as collector


def distributions(tmp_path, monkeypatch, *, version='0.19.5', license_missing=False):
    source = tmp_path / 'installed'
    source.mkdir()
    items = ['pystray/__init__.py', 'pystray/_win32.py', 'pystray.dist-info/COPYING']
    if not license_missing:items.append('pystray.dist-info/COPYING.LGPL')
    for item in items + ['Pillow/LICENSE', 'six/LICENSE']:
        path = source / item
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('Source/notice: ' + item, encoding='utf-8')
    def distribution(name):
        files = items if name == 'pystray' else [name + '/LICENSE']
        return SimpleNamespace(version=version if name == 'pystray' else '1',
                               files=[Path(item) for item in files],
                               locate_file=lambda item: source / item)
    monkeypatch.setattr(collector, 'distribution', distribution)


def test_replaceable_source_and_all_new_dependency_notices(tmp_path, monkeypatch):
    distributions(tmp_path, monkeypatch)
    source, notice = collector.collect(tmp_path)
    assert (source / '__init__.py').read_text(encoding='utf-8') == 'Source/notice: pystray/__init__.py'
    assert (source / 'COPYING.LGPL').is_file() and (source / 'COPYING').is_file()
    text = notice.read_text(encoding='utf-8')
    assert 'Pillow/LICENSE' in text and 'six/LICENSE' in text
    assert 'modify or\nreplace' in text


@pytest.mark.parametrize('version,missing,match', [('0.20', False, 'Review'), ('0.19.5', True, 'Missing tray license')])
def test_packaging_rejects_unreviewed_version_or_missing_license(tmp_path, monkeypatch, version, missing, match):
    distributions(tmp_path, monkeypatch, version=version, license_missing=missing)
    with pytest.raises(ValueError, match=match):collector.collect(tmp_path)
