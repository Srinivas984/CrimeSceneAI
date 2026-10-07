"""Install pinned, isolated inference dependencies from checksum-verified wheels."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import requests
from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename


PACKAGES = {'transformers': '4.57.1', 'huggingface-hub': '0.36.0',
            'tokenizers': '0.22.1', 'safetensors': '0.6.2', 'regex': '2025.9.18', 'tqdm': '4.67.1'}


def main():
    root = Path(__file__).resolve().parents[1]
    folder = root/'.runtime/grounding-wheels'
    folder.mkdir(parents=True, exist_ok=True)
    supported = set(sys_tags())
    manifest = []
    for name, version in PACKAGES.items():
        response = requests.get(f'https://pypi.org/pypi/{name}/{version}/json', timeout=30)
        response.raise_for_status()
        wheels = [item for item in response.json()['urls'] if item['filename'].endswith('.whl')
                  and parse_wheel_filename(item['filename'])[3] & supported]
        if not wheels:
            raise ValueError(f'No compatible wheel for {name}')
        item = sorted(wheels, key=lambda value: value['filename'])[0]
        path = folder/item['filename']
        print(f'Downloading {path.name}', flush=True)
        if not path.exists():
            response = requests.get(item['url'], timeout=60)
            response.raise_for_status()
            if hashlib.sha256(response.content).hexdigest() != item['digests']['sha256']:
                raise ValueError('Wheel checksum mismatch')
            with path.open('xb') as target:
                target.write(response.content)
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['digests']['sha256']:
            raise ValueError('Existing wheel checksum mismatch')
        manifest.append({'name': name, 'version': version, 'url': item['url'], 'sha256': item['digests']['sha256'], 'wheel': str(path)})
    (folder/'manifest.json').write_text(json.dumps(manifest, indent=2))
    target = root/'.runtime/grounding-deps'
    if target.exists() and any(target.iterdir()):
        raise ValueError('Isolated dependency target is not empty')
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check',
                    '--no-index', '--no-deps', '--no-compile', '--target', str(target),
                    *(item['wheel'] for item in manifest)], check=True)


if __name__ == '__main__':
    main()
