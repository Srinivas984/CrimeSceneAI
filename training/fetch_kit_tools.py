"""Fetch the official KIT detection archive and verify its published SHA256."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import time
import zipfile
import requests

ROOT = Path('training/datasets/kit-bimanual-20261020').resolve()
URL = 'https://bimanual-actions.humanoids.kit.edu/download/bimacs_object_detection_data.zip'
EXPECTED = 'a5e4f2f6918edfbbda7c30e1c719678223fc5c83c3938344cc4f15ea95cc379f'


def main():
    ROOT.mkdir(parents=True, exist_ok=False)
    status = {'state':'DOWNLOADING', 'url':URL, 'expected_sha256':EXPECTED,
              'terms':'Images: scientific purposes only; annotations: CC0. See terms-of-use.html.'}
    def save():
        (ROOT/'status.json').write_text(json.dumps(status,indent=2))
    save()
    try:
        for name,url in [('source-page.html','https://bimanual-actions.humanoids.kit.edu/original_dataset'),
                         ('terms-of-use.html','https://bimanual-actions.humanoids.kit.edu/terms-of-use')]:
            response = requests.get(url,timeout=60)
            response.raise_for_status()
            (ROOT/name).write_bytes(response.content)
        archive = ROOT/'original.zip'
        with requests.get(URL,stream=True,timeout=(30,120)) as response:
            response.raise_for_status()
            status['total_bytes'] = int(response.headers.get('Content-Length',0))
            downloaded,last = 0,time.monotonic()
            digest = hashlib.sha256()
            with archive.open('xb') as target:
                for block in response.iter_content(1024*1024):
                    target.write(block)
                    digest.update(block)
                    downloaded += len(block)
                    if time.monotonic()-last > 5:
                        status['downloaded_bytes'] = downloaded
                        save()
                        last = time.monotonic()
        actual = digest.hexdigest()
        if actual != EXPECTED:
            raise ValueError(f'Archive checksum mismatch: {actual}')
        status.update(state='EXTRACTING',sha256=actual,downloaded_bytes=downloaded)
        save()
        destination = ROOT/'raw'
        destination.mkdir()
        with zipfile.ZipFile(archive) as source:
            members = source.infolist()
            if sum(m.file_size for m in members) > shutil.disk_usage(ROOT).free:
                raise ValueError('Insufficient disk space for extraction')
            for member in members:
                target = (destination/member.filename).resolve()
                if not target.is_relative_to(destination) or stat.S_ISLNK(member.external_attr >> 16):
                    raise ValueError('Unsafe archive entry')
            source.extractall(destination)
        status.update(state='DOWNLOADED_VERIFIED',archive_entries=len(members))
        save()
        print(json.dumps(status,indent=2))
    except BaseException as error:
        status.update(state='FAILED',error=f'{type(error).__name__}: {error}')
        save()
        raise


if __name__ == '__main__':
    main()
