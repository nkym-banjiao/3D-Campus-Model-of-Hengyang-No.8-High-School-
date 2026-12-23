"""Fast Cycles CPU QA renderer for V9 review cameras (2890..2904)."""
import sys
from pathlib import Path
import bpy

OUT_DIR = Path(__file__).resolve().parents[1] / '03_校对' / 'QA成图'
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 8
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x = 800
    sc.render.resolution_y = 450
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 88

    # Optional CLI filter: pass camera numbers after '--', e.g. -- 2890 2894 2901
    filt = None
    if '--' in sys.argv:
        idx = sys.argv.index('--')
        args = sys.argv[idx + 1:]
        if args:
            filt = set(args)

    cams = sorted(
        [o for o in sc.objects if o.type == 'CAMERA' and o.name[:4].isdigit() and int(o.name[:4]) >= 2890],
        key=lambda o: o.name,
    )
    for c in cams:
        cid = c.name[:4]
        if filt and cid not in filt:
            continue
        sc.frame_set(int(cid))
        sc.camera = c
        out = OUT_DIR / f'qa_{cid}.jpg'
        sc.render.filepath = str(out)
        bpy.ops.render.render(write_still=True)
        print(f"V9_QA_RENDERED: {out.name} ({c.name})", flush=True)


if __name__ == '__main__':
    main()
