"""Copy completed coverage plus original photos into a new reconstruction input.

Only known intrinsics are exported. Authored poses/geometry never become
reconstruction inputs. Originals and previous experiments remain untouched.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path


def prepare(original, coverage, destination):
    original, coverage, destination = map(Path, (original, coverage, destination))
    report = json.loads((coverage / 'render.json').read_text())
    if report.get('status') != 'COMPLETE' or report.get('preview_only') is not False:
        raise ValueError('Only completed photographic renders are eligible')
    records = report['images']
    if not records or len(records) != report.get('expected_images'):
        raise ValueError('Incomplete coverage manifest')
    truth = json.loads((original / 'truth.json').read_text())
    calibration = truth['intrinsics']
    sources = list(sorted((original / 'photos').glob('*.png')))
    if not sources:
        raise ValueError('Original photograph set is empty')
    names = {p.name for p in sources}
    expected = {camera['name'] for camera in truth['cameras']}
    if names != expected:
        raise ValueError('Original photo set does not match its manifest')
    for record in records:
        name = record['file']
        if Path(name).name != name or name in names:
            raise ValueError('Unsafe or duplicate image name')
        names.add(name)
        if record['intrinsics'] != calibration:
            raise ValueError('Mixed intrinsics require separate camera groups')
        path = coverage / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
            raise ValueError('Coverage image changed')
        sources.append(path)
    destination.mkdir(parents=True, exist_ok=False)
    photos = destination / 'photos'
    photos.mkdir()
    hashes = {}
    for source in sources:
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        target = photos / source.name
        shutil.copy2(source, target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Copy checksum mismatch')
        hashes[source.name] = digest
    manifest = {'status': 'INPUTS_READY', 'intrinsics': calibration,
                'source_sha256': hashes,
                'notice': 'Synthetic photos with known intrinsics. No truth poses or geometry supplied.'}
    (destination / 'inputs.json').write_text(json.dumps(manifest, indent=2))
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', required=True)
    parser.add_argument('--coverage', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    prepare(args.original, args.coverage, args.output)
