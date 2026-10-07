"""Render the saved authored room then independently recover it with COLMAP.

Never imports truth poses/objects into COLMAP. Known synthetic intrinsics are
explicitly supplied, so this is a calibrated synthetic experiment, not real-photo
validation. No application database writes or production-model replacement.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone
from PIL import Image


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True)
    args=parser.parse_args()
    root=Path(args.root).resolve()
    destination=root/'reconstruction'
    if destination.exists() or (root/'pipeline.json').exists():
        parser.error('This run already exists; preserve it and choose a new run')
    truth=json.loads((root/'truth.json').read_text())
    manifest={'status':'RUNNING','stage':'render','started_at':datetime.now(timezone.utc).isoformat(),
              'notice':'Synthetic rendered photos; known intrinsics supplied. Truth poses, objects and authored mesh are NOT reconstruction inputs.', 'commands':[]}

    def save(): (root/'pipeline.json').write_text(json.dumps(manifest,indent=2))
    def run(stage,command):
        manifest.update(stage=stage);manifest['commands'].append(command);save()
        with (root/f'{stage}.log').open('w',encoding='utf-8') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)

    try:
        run('render',['C:/Program Files/Blender Foundation/Blender 5.1/blender.exe','--background',str(root/'source-scene.blend'),'--python-exit-code','1','--python','demo/build_showcase_room.py','--','--output',str(root),'--resume'])
        images=list((root/'photos').glob('*.png'))
        expected={c['name'] for c in truth['cameras']}
        if {p.name for p in images}!=expected: raise RuntimeError('Incomplete or unexpected rendered photograph set')
        for image in images:
            with Image.open(image) as photo:
                if photo.size!=(1440,1080): raise RuntimeError('Unexpected image resolution')
                photo.verify()
        manifest['source_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(images)}
        calibration=truth['intrinsics']
        run('colmap',[sys.executable,'-m','demo.run_calibrated_reconstruction','--images',str(root/'photos'),'--output',str(destination),'--intrinsics',*[str(calibration[k]) for k in ('fx','fy','cx','cy')]])
        for image in images:
            if hashlib.sha256(image.read_bytes()).hexdigest()!=manifest['source_sha256'][image.name]:
                raise RuntimeError('Source photograph changed during processing')
        manifest.update(status='COMPLETED',stage='dense_cloud_ready',completed_at=datetime.now(timezone.utc).isoformat())
        save()
    except Exception as error:
        manifest.update(status='FAILED',error=str(error));save();raise


if __name__=='__main__': main()
