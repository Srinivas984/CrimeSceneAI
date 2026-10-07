"""Fetch CC0 glTF models with their declared dependencies and hash provenance."""
import hashlib
import json
from pathlib import Path
import requests

root=Path('demo/showcase-assets')
for asset in ('sofa_02','industrial_coffee_table','painted_wooden_cabinet','service_pistol','cross_pein_hammer','fish_knife'):
    r=requests.get(f'https://api.polyhaven.com/files/{asset}',timeout=60);r.raise_for_status()
    entry=r.json()['gltf']['2k']['gltf']
    directory=root/asset
    directory.mkdir(exist_ok=True)
    manifest=[]
    for relative,info in {f'{asset}.gltf':entry,**entry.get('include',{})}.items():
        target=(directory/relative).resolve()
        if not target.is_relative_to(directory.resolve()): raise ValueError('Unsafe asset path')
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            response=requests.get(info['url'],timeout=120);response.raise_for_status()
            if hashlib.md5(response.content).hexdigest()!=info['md5']: raise ValueError('Checksum mismatch')
            target.write_bytes(response.content)
        manifest.append({'file':relative,'url':info['url'],'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
    (directory/'provenance.json').write_text(json.dumps({'license':'CC0','source':f'https://polyhaven.com/a/{asset}','files':manifest},indent=2))
    print(asset,'downloaded',flush=True)
