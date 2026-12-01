"""Download pinned DaSCI detection files with Git blob integrity checks."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time
from urllib.parse import quote
import requests


def main():
    root = Path('training/datasets/dasci-detection-20261008')
    root.mkdir(parents=True, exist_ok=True)
    response = requests.get('https://api.github.com/repos/ari-dasci/OD-WeaponDetection/git/trees/master', timeout=90)
    response.raise_for_status()
    tree = response.json()
    if tree.get('truncated'):
        raise ValueError('Incomplete upstream tree')
    revision = tree['sha']
    files = [r for r in tree['tree'] if r['type']=='blob' and r['path'] in ('README.md','License.md')]
    for folder in tree['tree']:
        if folder['path'] not in ('Knife_detection', 'Pistol detection'):
            continue
        response = requests.get(folder['url'] + '?recursive=1', timeout=90)
        response.raise_for_status()
        subtree = response.json()
        if subtree.get('truncated'):
            raise ValueError('Incomplete detection subtree')
        files.extend(dict(row, path=folder['path']+'/'+row['path']) for row in subtree['tree'] if row['type']=='blob')
    status = {'state':'DOWNLOADING','revision':revision,'total_files':len(files),'completed':0,
              'notice':'Raw acquisition only; annotation conversion, source/sequence split audit and overlap review pending.'}
    def save():
        (root/'status.json').write_text(json.dumps(status, indent=2))
    save()
    def fetch(row):
        path = root / row['path']
        path.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://raw.githubusercontent.com/ari-dasci/OD-WeaponDetection/{revision}/{quote(row['path'])}"
        for attempt in range(3):
            try:
                if path.exists():
                    content = path.read_bytes()
                else:
                    response = requests.get(url, timeout=(20,90))
                    response.raise_for_status()
                    content = response.content
                blob = hashlib.sha1(f'blob {len(content)}\0'.encode()+content).hexdigest()
                if blob != row['sha']:
                    raise ValueError('Git blob hash mismatch')
                if not path.exists():
                    path.write_bytes(content)
                return dict(row, url=url, sha256=hashlib.sha256(content).hexdigest())
            except Exception as error:
                if attempt == 2:
                    return dict(row,error=str(error))
                time.sleep(attempt+1)
    records = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for index, row in enumerate(pool.map(fetch, files),1):
            records.append(row)
            if index % 100 == 0:
                status.update(completed=index, failures=sum('error' in r for r in records))
                save()
                print(f'{index}/{len(files)}',flush=True)
    (root/'manifest.json').write_text(json.dumps(records,indent=2))
    status.update(state='READY_FOR_REVIEW',completed=len(records), failures=sum('error' in r for r in records))
    save()


if __name__ == '__main__':
    main()
