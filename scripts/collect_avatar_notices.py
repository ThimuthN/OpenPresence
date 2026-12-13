"""Collect notices for actual npm inputs included in the renderer bundle.

This is a packaging check, not a legal or vulnerability audit.
"""
import json
from pathlib import Path

ALLOWED = {'MIT', 'ISC', 'BSD-2-Clause', 'BSD-3-Clause', 'Apache-2.0'}


def collect(root: Path) -> str:
    root = root.resolve()
    vendor = root / 'web/vendor'
    metadata = json.loads((vendor / 'vrm-meta.json').read_text(encoding='utf-8'))
    packages = set()
    for filename in metadata['inputs']:
        parts = Path(filename).parts
        positions = [i for i, p in enumerate(parts) if p == 'node_modules']
        if not positions:
            continue
        i = positions[-1] + 1
        count = 2 if parts[i].startswith('@') else 1
        package = (root / Path(*parts[:i + count])).resolve()
        if not package.is_relative_to(root / 'node_modules'):
            raise ValueError(f'Unexpected package location: {filename}')
        packages.add(package)
    if not packages:
        raise ValueError('Renderer metadata contains no npm dependencies')
    sections = ['OpenPresence renderer — third-party notices\n'
                'Collected from installed dependencies used by esbuild.\n'
                'This inventory is not a complete legal or security audit.']
    for package in sorted(packages):
        manifest = json.loads((package / 'package.json').read_text(encoding='utf-8'))
        license_name = manifest.get('license')
        if license_name not in ALLOWED:
            raise ValueError(f'Review license for {manifest["name"]}: {license_name}')
        files = [p for p in sorted(package.iterdir())
                 if p.is_file() and p.name.lower().startswith(('license', 'licence', 'copying', 'notice'))]
        if not files or any(p.stat().st_size > 1_000_000 or not p.resolve().is_relative_to(package) for p in files):
            raise ValueError(f'Missing or invalid notice files for {manifest["name"]}')
        sections.append(f'{manifest["name"]} {manifest["version"]} ({license_name})\n' +
                        '\n\n'.join(f'{p.name}\n{p.read_text(encoding="utf-8")}' for p in files))
    result = '\n\n' + ('\n\n' + '-' * 72 + '\n\n').join(sections) + '\n'
    (vendor / 'THIRD_PARTY_LICENSES.txt').write_text(result, encoding='utf-8')
    return result


if __name__ == '__main__':
    collect(Path(__file__).resolve().parents[1])
    print('Collected bundled renderer dependency notices.')
