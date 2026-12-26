"""Reassemble the two V10 binary assets. Standard library only. No network."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parent
FILES = {'model': 'HY8_Campus_V10.blend', 'web': '衡阳八中_V10_校园漫游.html'}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def restore(key, check):
    folder = ROOT / 'dist' / key
    info = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    target = ROOT / FILES[key]
    if info['file'] != target.name:
        raise ValueError('Unexpected output name')
    if target.exists() and not check:
        if digest(target) == info['sha256']:
            print('Already verified:', target.name)
            return
        raise FileExistsError(f'{target.name} was edited. Rename it first. No changes made.')
    with tempfile.TemporaryDirectory(dir=ROOT) as stage:
        intermediate = Path(stage) / 'payload'
        output = Path(stage) / 'verified'
        with intermediate.open('xb') as combined:
            for part in info['parts']:
                path = folder / part['name']
                if path.resolve().parent != folder.resolve() or path.stat().st_size != part['size'] or digest(path) != part['sha256']:
                    raise ValueError(f'Invalid file: {path}')
                with path.open('rb') as src:
                    shutil.copyfileobj(src, combined, 1024 * 1024)
        if key == 'web':
            with gzip.open(intermediate, 'rb') as src, output.open('xb') as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
        else:
            intermediate.rename(output)
        if output.stat().st_size != info['bytes'] or digest(output) != info['sha256']:
            raise ValueError('Verification failed: ' + target.name)
        if not check:
            if target.exists():
                raise FileExistsError(target)
            output.rename(target)
        print('Verified:', target.name, info['bytes'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', nargs='?', default='all', choices=['all', *FILES])
    parser.add_argument('--check', action='store_true', help='Verify only, without writing final files')
    args = parser.parse_args()
    for key in FILES if args.target == 'all' else (args.target,):
        restore(key, args.check)
