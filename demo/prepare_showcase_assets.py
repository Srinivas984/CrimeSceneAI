"""Download only public CC0 texture maps; record checksums and attribution."""
import hashlib
import json
from pathlib import Path
import requests

root = Path('demo/showcase-assets')
root.mkdir(exist_ok=True)
manifest = []
for asset in ('wood_floor',):
    response = requests.get(f'https://api.polyhaven.com/files/{asset}', timeout=60)
    response.raise_for_status()
    files = response.json()
    for kind in ('Diffuse', 'Rough', 'nor_gl'):
        entry = files[kind]['2k']['jpg']
        path = root / f'{asset}_{kind}.jpg'
        if not path.exists():
            data = requests.get(entry['url'], timeout=120)
            data.raise_for_status()
            if hashlib.md5(data.content).hexdigest() != entry['md5']:
                raise RuntimeError('Downloaded asset checksum mismatch')
            path.write_bytes(data.content)
        manifest.append({'file':path.name, 'url':entry['url'], 'license':'CC0',
                         'source':f'https://polyhaven.com/a/{asset}',
                         'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(root/'sources.json').write_text(json.dumps(manifest, indent=2))
print(json.dumps(manifest, indent=2))
