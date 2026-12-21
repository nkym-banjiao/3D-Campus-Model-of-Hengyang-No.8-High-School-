"""Rebuild the application without copying textures or meshes into the source archive."""
from pathlib import Path
import sys
D = Path(__file__).resolve().parents[1]
W = D / '04_网站'
src = D.parent / '衡阳八中_V8_2_校园漫游.html'
out = D.parent / '衡阳八中_V8_2_校园漫游_自改.html'
def text(p): return p.read_text(encoding='utf-8-sig')
raw = text(src)
top, body = raw.split('<script>',1)
poster = top.rsplit('url(',1)[1].split(')',1)[0]
assert poster.startswith('data:image/')
html = text(W/'index.html').replace('/*STYLE*/',text(W/'style.css')).replace('@POSTER',poster)
parts = body.rsplit('<script>',1)
assert len(parts)==2 and 'window.__META__=' in parts[0]
result = html.split('<!--APP-->')[0]+'<script>'+parts[0]+'<script>\n'
result += ''.join(text(W/f)+'\n' for f in ('render.js','walk.js','ui.js'))
result += '\n</script></body></html>'
if '--check' in sys.argv:
    if result!=raw: raise SystemExit('HTML differs from the original application')
    print('MATCH (normalized line endings)')
else:
    if out.exists() and '--overwrite' not in sys.argv: raise SystemExit('Output already exists. Use --overwrite or rename your earlier edited file.')
    out.write_text(result,encoding='utf-8')
    print(out)
