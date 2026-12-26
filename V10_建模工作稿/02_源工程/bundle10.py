"""Bundle self-contained offline HTML walkthrough: 衡阳八中_V10_校园漫游.html"""
import base64
import json
import subprocess
import sys
from pathlib import Path

V10_SRC = Path(__file__).resolve().parent
V10_DIR = V10_SRC.parent
ROOT_DIR = V10_DIR.parent
V9_DIR = ROOT_DIR / 'V9_建模工作稿'
V82_DIR = ROOT_DIR / 'V8_2_建模工作稿'
if str(V9_DIR / '02_源工程') not in sys.path:
    sys.path.insert(0, str(V9_DIR / '02_源工程'))

from path9 import run9

W10 = V10_DIR / '04_网站'
ART10 = W10 / 'art'
ART10.mkdir(parents=True, exist_ok=True)
A9 = V9_DIR / '01_素材'
ART9 = V9_DIR / '04_网站' / 'art'
W82 = V82_DIR / '04_网站'
A82 = V82_DIR / '01_素材'
ART82 = W82 / 'art'
C82 = V82_DIR / '03_校对' / '成图'


def txt(p):
    return p.read_text(encoding='utf-8-sig')


def b64(p):
    return base64.b64encode(p.read_bytes()).decode('ascii')


def data_uri(p):
    with p.open('rb') as f:
        typ = 'png' if f.read(4) == b'\x89PNG' else 'jpeg'
    return 'data:image/' + typ + ';base64,' + b64(p)


def encode_cached(p, to, q=3, sz=1024):
    if to.exists() and to.stat().st_mtime >= p.stat().st_mtime:
        return to
    subprocess.run(
        ['ffmpeg', '-loglevel', 'error', '-y', '-i', str(p), '-vf', f'scale=min(iw\\,{sz}):-2:flags=lanczos', '-q:v', str(q), '-pix_fmt', 'yuvj444p', str(to)],
        check=True,
    )
    return to


meta = json.loads(txt(W10 / 'meta_core.json'))
img = {n: data_uri(W10 / 'geo' / v) for n, v in meta.pop('tex').items()}
for k in range(2):
    img[f'tree{k}.png'] = data_uri(ART82 / f'tree{k}.png')
for a in sorted({v[0] for v in meta['surfaces'].values()}):
    src_dir = (A9 / a) if (A9 / a / 'color.jpg').exists() else (A82 / a)
    for k in ('color', 'normal', 'rough'):
        src_img = src_dir / f'{k}.jpg'
        if src_dir.parent == A82 and (ART82 / f'{a}_{k}.jpg').exists():
            cached = ART82 / f'{a}_{k}.jpg'
        elif (ART9 / f'{a}_{k}.jpg').exists():
            cached = ART9 / f'{a}_{k}.jpg'
        else:
            cached = ART10 / f'{a}_{k}.jpg'
            sz = 1024 if k == 'color' else (768 if k == 'normal' else 512)
            q = 3 if k == 'color' else 4
            encode_cached(src_img, cached, q, sz)
        img[a + '/' + k] = data_uri(cached)
for a in ('fern_02', 'flower_gazania', 'grass_bermuda_01', 'shrub_02'):
    img[a + '/color'] = data_uri(A82 / a / 'textures' / f'{a}_diff_1k.jpg')
    img[a + '/alpha'] = data_uri(A82 / a / 'alpha.jpg')
img['leaf/color'] = data_uri(A82 / 'tree_small_02/textures/tree_small_02_leaves_diff_1k.jpg')
for idx, suffix in (('bark', ''), ('branch', 'branch_')):
    for field, name in (('color', 'diff'), ('normal', 'nor_gl')):
        img[idx + '/' + field] = data_uri(A82 / f'tree_small_02/textures/tree_small_02_{suffix}{name}_1k.jpg')

meta['img'] = img
meta['hdr'] = b64(A82 / 'kloofendal_48d_partly_cloudy_puresky_1k.hdr')
meta['route'] = [[round(j, 4) for j in run9(i / 24.0)] for i in range(2737)]
meta['plan'] = data_uri(ART82 / 'plan.png')
meta['before'] = data_uri(ART82 / 'before_2885.jpg') if (ART82 / 'before_2885.jpg').exists() else data_uri(C82 / 'print_2885.png')
poster_v10 = V10_DIR / '05_交付' / '操场看台与主席台_V10.jpg'
if not poster_v10.exists():
    poster_v10 = V10_DIR / '04_QA成图' / 'V10_精简版_食堂与看台复检' / 'qa_01_stadium_rostrum_corridor_flags.png'
if poster_v10.exists():
    poster_jpg = encode_cached(poster_v10, ART10 / 'poster_v10.jpg', q=3, sz=1280)
    meta['after'] = data_uri(poster_jpg)
else:
    meta['after'] = data_uri(ART82 / 'print_2885.jpg')
meta['geoB64'] = b64(W10 / 'data.gz')

lib = W82 / 'lib'
loader = (
    txt(lib / 'examples/jsm/loaders/RGBELoader.js')
    .replace('import {', '(()=>{const {', 1)
    .replace("} from 'three';", '}=THREE;')
    .replace('export { RGBELoader };', 'window.RGBELoader=RGBELoader;})();')
)

html = (
    txt(W82 / 'index.html')
    .replace('/*STYLE*/', txt(W82 / 'style.css'))
    .replace('@POSTER', meta['after'])
    .replace('<title>衡阳八中 · 校园漫游</title>', '<title>衡阳八中 V10 · 校园漫游</title>')
    .replace('衡阳八中 V8.2', '衡阳八中 V10')
)
walk_js = (
    txt(W82 / 'walk.js')
    .replace("[75,'四号门','校道']", "[2896,'四号门','校道']")
    .replace("[84,'第一多媒体教室','教学']", "[2895,'第一多媒体教室','教学']")
    .replace("[62,'男生二栋','生活']", "[2898,'男生二栋角门','生活']")
    .replace("[2854,'二楼横廊','运动']", "[2906,'体育馆琴房走廊','运动']")
    .replace("[95,'取餐窗口','生活'],", "[95,'取餐窗口','生活'],[2902,'食堂小卖部入口','生活'],[2910,'食堂方正厅堂','生活'],[2901,'高三食堂大楼梯','生活'],[2903,'高二食堂','生活'],[2904,'高一食堂','生活'],[2912,'明德第一多媒体广场','教学'],[2914,'明德东路与石栏','教学'],[2915,'睿学后路与体育馆','运动'],[2905,'体育馆礼堂大门','运动'],[2908,'体育馆A梯上三楼','运动'],[2911,'体育馆B梯上三楼','运动'],[2919,'明德楼北端半圆台','航拍'],[2920,'四层教学楼中庭','航拍'],[2921,'三鹰楼六层与科技楼','航拍'],")
)

out = ROOT_DIR / '衡阳八中_V10_校园漫游.html'
with out.open('w', encoding='utf8') as f:
    f.write(html.split('<!--APP-->')[0])
    f.write('<script>/*! ' + txt(lib / 'LICENSE') + ' */\n' + txt(lib / 'three.min.js') + '\n' + loader + '\n</script>\n')
    f.write('<script>window.__META__=')
    json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n</script><script>\n')
    f.write(txt(W82 / 'render.js') + '\n')
    f.write(walk_js + '\n')
    f.write(txt(W82 / 'ui.js') + '\n')
    f.write('\n</script></body></html>')

print(f"V10_HTML_BUNDLED: {out} ({out.stat().st_size / (1024*1024):.1f} MB)", flush=True)
