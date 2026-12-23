"""Download 16 curated 2K CC0 PBR texture sets from Poly Haven into V9_建模工作稿/01_素材/.
Computes exact mean linear RGB for every Diffuse map into pbr_stats.json for accurate color calibration.
"""
import concurrent.futures
import json
import subprocess
import urllib.request
from pathlib import Path

V9_DIR = Path(__file__).resolve().parents[1]
ASSETS_DIR = V9_DIR / '01_素材'
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {'User-Agent': 'HY8-Campus-V9/1.0 (Educational 3D Campus Project)'}

TEXTURE_IDS = [
    'rectangular_facade_tiles',
    'square_tiled_wall',
    'terrazzo_tiles',
    'floor_tiles_06',
    'granite_tile_03',
    'asphalt_04',
    'oak_veneer_01',
    'american_walnut_veneer',
    'metal_plate_02',
    'velour_velvet',
    'clay_roof_tiles_02',
    'running_track',
    'brick_wall_005',
    'concrete_slab_wall_02',
    'leafy_grass',
    'marble_01',
]

# Poly Haven map key candidates -> local filename
MAP_CANDIDATES = {
    'color': ('Diffuse', 'diff', 'Albedo', 'Col'),
    'normal': ('nor_gl', 'Normal'),
    'rough': ('Rough', 'rough', 'arm'),
    'height': ('Displacement', 'disp', 'bump', 'Bump'),
}


def fetch_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode('utf-8'))


def download_file(url, dest: Path):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())


def pick_url(files_dict, key_names):
    for k in key_names:
        if k not in files_dict:
            continue
        entry = files_dict[k]
        if not isinstance(entry, dict):
            continue
        for res in ('2k', '1k', '4k'):
            if res not in entry:
                continue
            formats = entry[res]
            for fmt in ('jpg', 'png', 'exr'):
                if fmt in formats and 'url' in formats[fmt]:
                    return formats[fmt]['url'], fmt, k
    return None, None, None


def to_jpg(src: Path, dst: Path, is_normal=False):
    if src.suffix.lower() == '.jpg' and src == dst:
        return
    q = '3' if not is_normal else '2'
    subprocess.run(
        ['ffmpeg', '-loglevel', 'error', '-y', '-i', str(src), '-q:v', q, '-pix_fmt', 'yuvj444p', str(dst)],
        check=True,
    )
    if src != dst and src.exists():
        src.unlink()


def ensure_flat_fallback(dst: Path, rgb_hex: str):
    subprocess.run(
        ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'color=c={rgb_hex}:s=256x256', '-frames:v', '1', '-q:v', '3', str(dst)],
        check=True,
    )


def download_one(tex_id):
    out_dir = ASSETS_DIR / tex_id
    out_dir.mkdir(parents=True, exist_ok=True)
    needed = ['color.jpg', 'normal.jpg', 'rough.jpg', 'height.jpg']
    if all((out_dir / f).exists() and (out_dir / f).stat().st_size > 2000 for f in needed):
        return tex_id, 'cached'

    files_data = fetch_json(f'https://api.polyhaven.com/files/{tex_id}')
    got = []
    for target, candidates in MAP_CANDIDATES.items():
        dst = out_dir / f'{target}.jpg'
        if dst.exists() and dst.stat().st_size > 2000:
            got.append(f'{target}:cached')
            continue
        url, fmt, used_k = pick_url(files_data, candidates)
        if url:
            tmp = out_dir / f'{target}.{fmt}'
            download_file(url, tmp)
            if used_k == 'arm':
                # Extract G channel (roughness) from ORM/ARM packed texture via ffmpeg
                subprocess.run(
                    ['ffmpeg', '-loglevel', 'error', '-y', '-i', str(tmp), '-vf', 'extractplanes=g', '-q:v', '3', str(dst)],
                    check=True,
                )
                tmp.unlink()
            elif fmt != 'jpg':
                to_jpg(tmp, dst, is_normal=(target == 'normal'))
            got.append(f'{target}:{used_k}({fmt})')
        else:
            # Clean fallback so Cycles bump/rough nodes never fail
            if target == 'height':
                ensure_flat_fallback(dst, '0x808080')
                got.append('height:flat')
            elif target == 'rough':
                ensure_flat_fallback(dst, '0x999999')
                got.append('rough:flat')
            elif target == 'normal':
                ensure_flat_fallback(dst, '0x8080ff')
                got.append('normal:flat')
            else:
                raise RuntimeError(f'No Diffuse map found for {tex_id}')
    return tex_id, ', '.join(got)


def compute_linear_stats():
    """Measure exact average linear RGB of each color.jpg (including V8.2 assets) via PIL or ffmpeg->numpy."""
    import numpy as np
    stats = {}
    v82_assets = V9_DIR.parent / 'V8_2_建模工作稿' / '01_素材'
    dirs = [(ASSETS_DIR / t, t) for t in TEXTURE_IDS]
    for sub in v82_assets.iterdir():
        if sub.is_dir() and (sub / 'color.jpg').exists() and sub.name not in TEXTURE_IDS:
            dirs.append((sub, sub.name))

    for d, tid in dirs:
        p = d / 'color.jpg'
        if not p.exists():
            continue
        # Decode resized 128x128 raw RGB24 via ffmpeg (zero PIL dependency needed!)
        proc = subprocess.run(
            ['ffmpeg', '-loglevel', 'error', '-i', str(p), '-vf', 'scale=128:128', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
            capture_output=True,
            check=True,
        )
        arr = np.frombuffer(proc.stdout, dtype=np.uint8).reshape(-1, 3).astype(np.float64) / 255.0
        # Exact sRGB -> Linear conversion matching Blender & Three.js
        lin = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)
        mean_lin = lin.mean(axis=0)
        stats[tid] = {
            'mean_lin': [round(float(v), 5) for v in mean_lin],
            'luma_lin': round(float(0.2126 * mean_lin[0] + 0.7152 * mean_lin[1] + 0.0722 * mean_lin[2]), 5),
        }
    (ASSETS_DIR / 'pbr_stats.json').write_text(json.dumps(stats, indent=2), encoding='utf-8')
    return stats


def main():
    print(f'Downloading {len(TEXTURE_IDS)} Poly Haven 2K CC0 PBR sets -> {ASSETS_DIR}', flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(download_one, tid): tid for tid in TEXTURE_IDS}
        for fut in concurrent.futures.as_completed(futs):
            tid = futs[fut]
            try:
                t, status = fut.result()
                print(f'  [OK] {t:28s} -> {status}', flush=True)
            except Exception as e:
                print(f'  [ERR] {tid:28s} -> {e}', flush=True)
                raise
    stats = compute_linear_stats()
    print(f'Computed linear RGB stats for {len(stats)} texture sets -> pbr_stats.json', flush=True)
    for tid in TEXTURE_IDS:
        if tid in stats:
            print(f'  {tid:28s} mean_lin={stats[tid]["mean_lin"]}', flush=True)


if __name__ == '__main__':
    main()
