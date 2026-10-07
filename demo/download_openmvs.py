"""Download the official pinned Windows tool archive into local runtime only."""
import hashlib
import json
from pathlib import Path
import zipfile

import requests


def main():
    root = Path('.runtime/openmvs-2.4.0').resolve()
    root.mkdir(parents=True, exist_ok=True)
    target = root/'release.zip'
    if target.exists():
        raise ValueError('Archive exists; do not overwrite')
    url = 'https://github.com/cdcseacave/openMVS/releases/download/v2.4.0/OpenMVS_Windows_x64.zip'
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    target.write_bytes(response.content)
    destination = root/'bin'
    with zipfile.ZipFile(target) as archive:
        for info in archive.infolist():
            path = (destination/info.filename).resolve()
            if destination != path and destination not in path.parents:
                raise ValueError('Unsafe archive path')
        archive.extractall(destination)
    report = {'url': url, 'sha256': hashlib.sha256(response.content).hexdigest(),
              'license': 'AGPL-3.0; experimental local tool, not redistributed with app'}
    (root/'provenance.json').write_text(json.dumps(report, indent=2))
    print(report)


if __name__ == '__main__':
    main()
