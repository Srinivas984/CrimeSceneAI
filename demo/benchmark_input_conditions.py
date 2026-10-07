"""Isolated photographic-input stress matrix; never uses the app database.

Fixed known synthetic intrinsics, sparse reconstruction only, no parameter tuning.
Darkening and image-space masks are synthetic perturbations, not claims about
physical lighting or occlusion. Original images and reconstructions stay untouched.
"""
import argparse
import hashlib
import json
import shutil
import struct
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageEnhance, ImageDraw
from demo.run_calibrated_reconstruction import commands
from backend.config.settings import get_colmap_executable


SCENARIOS = {
    'one-photo': ([1], 'original'),
    'two-photos': ([1, 2], 'original'),
    'five-photos': ([1, 2, 3, 4, 5], 'original'),
    'low-light-five': ([1, 2, 3, 4, 5], 'darkened'),
    'masked-five': ([1, 2, 3, 4, 5], 'image-space-mask'),
    'wide-angles-five': ([1, 5, 9, 13, 16], 'original'),
}


def prepare_images(source, destination, numbers, perturbation):
    if destination.exists():
        raise ValueError('Output must be new; refusing to overwrite')
    paths = [source/f'photo-{number:02}.png' for number in numbers]
    if not all(path.is_file() for path in paths):
        raise ValueError('Required source photographs are missing')
    destination.mkdir(parents=True)
    hashes = {}
    for path in paths:
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        target = destination/path.name
        if perturbation == 'original':
            shutil.copyfile(path, target)
        else:
            with Image.open(path) as original:
                image = original.convert('RGB')
                if perturbation == 'darkened':
                    image = ImageEnhance.Brightness(image).enhance(.15)
                elif perturbation == 'image-space-mask':
                    width, height = image.size
                    ImageDraw.Draw(image).rectangle((width*.25,height*.25,width*.75,height*.75),fill=(0,0,0))
                else:
                    raise ValueError('Unknown perturbation')
                image.save(target)
    return hashes


def binary_count(path):
    try:
        with path.open('rb') as stream:
            return struct.unpack('<Q',stream.read(8))[0]
    except (OSError,struct.error):
        return 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',default='demo/generated-rich/photos')
    parser.add_argument('--output',required=True)
    parser.add_argument('--intrinsics',required=True,nargs=4,type=float)
    parser.add_argument('--timeout',type=int,default=180)
    args=parser.parse_args()
    source,output=Path(args.source).resolve(),Path(args.output).resolve()
    if output.exists() or not source.is_dir() or output==source or source in output.parents:
        parser.error('Use a NEW output directory separate from source photos')
    colmap=get_colmap_executable()
    if not colmap: parser.error('COLMAP unavailable')
    output.mkdir(parents=True)
    report={'scope':'Fixed-calibration sparse-only synthetic input stress test; not a forensic accuracy certification',
            'intrinsics':args.intrinsics,'source':str(source),'scenarios':[],
            'limitations':['No dense reconstruction, YOLO accuracy, real low-light noise, or physically consistent occluder evaluation.',
                          'Missing reconstruction is a measured outcome, never replaced with authored geometry.',
                          'No parameter tuning or app database writes. Object/camera errors are not inferred from point counts.']}
    for name,(numbers,perturbation) in SCENARIOS.items():
        directory=output/name
        hashes=prepare_images(source,directory/'images',numbers,perturbation)
        (directory/'sparse').mkdir()
        steps,_=commands(colmap,directory/'images',directory,args.intrinsics)
        result={'name':name,'photos':len(numbers),'perturbation':perturbation,'source_hashes':hashes,'commands':[]}
        started=time.monotonic()
        for command in steps:
            stage={'command':command}
            with (directory/f'{command[1]}.log').open('w',encoding='utf-8') as log:
                try:
                    completed=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,timeout=args.timeout,check=False)
                    stage['exit_code']=completed.returncode
                except subprocess.TimeoutExpired:
                    stage['timeout']=True
            result['commands'].append(stage)
            if stage.get('exit_code')!=0: break
        models=list((directory/'sparse').glob('*/images.bin'))
        best=max(models,key=binary_count,default=None)
        result.update(elapsed_seconds=round(time.monotonic()-started,3),
                      registered_images=binary_count(best) if best else 0,
                      sparse_points=binary_count(best.parent/'points3D.bin') if best else 0,
                      status='ESTIMATED' if best else 'UNKNOWN',confidence=None,
                      source_unchanged=all(hashlib.sha256((source/file).read_bytes()).hexdigest()==digest for file,digest in hashes.items()))
        report['scenarios'].append(result)
        (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({k:v for k,v in result.items() if k not in ('commands','source_hashes')}),flush=True)
        if not result['source_unchanged']: raise RuntimeError('Source image changed during evaluation')


if __name__=='__main__': main()
