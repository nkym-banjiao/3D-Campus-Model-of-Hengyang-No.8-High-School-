"""Fetch just the external CC0 textures required by bundle82.py. Skip verified files."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from tempfile import NamedTemporaryFile
import hashlib, json, time

base = Path(__file__).resolve().parents[1]/'01_素材'
def checksum(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def fetch(item):
    f=(base/item['path']).resolve()
    if base not in f.parents or urlparse(item['url']).hostname!='dl.polyhaven.org' or not item['url'].startswith('https://'):
        raise ValueError(item['path'])
    if f.is_file():
        if checksum(f)==item['sha256']:
            return 'OK '+item['path']
        raise FileExistsError(f'Please move the edited file first: {f}')
    f.parent.mkdir(parents=True,exist_ok=True)
    for retry in range(3):
        temp=None
        try:
            req=Request(item['url'],headers={'User-Agent':'HY8-campus-3D/8.2 (asset download)'})
            with urlopen(req,timeout=90) as response, NamedTemporaryFile(dir=f.parent,delete=False) as part:
                temp=Path(part.name)
                while True:
                    data=response.read(1024*1024)
                    if not data: break
                    part.write(data)
            if checksum(temp)!=item['sha256']:
                raise ValueError('SHA256 mismatch: '+item['path'])
            temp.rename(f)
            return 'OK '+item['path']
        except (OSError,ValueError):
            if retry==2: raise
            time.sleep(retry+1)
        finally:
            if temp: temp.unlink(missing_ok=True)

if __name__=='__main__':
    jobs=json.loads((base/'web-assets.json').read_text(encoding='utf-8'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        for status in pool.map(fetch,jobs): print(status)
