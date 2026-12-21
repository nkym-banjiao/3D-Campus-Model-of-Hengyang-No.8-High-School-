from pathlib import Path
import json,re,sys,base64,subprocess
from path8 import run8
D=Path(__file__).resolve().parents[1]
W=D/'04_网站';A=D/'01_素材';C=D/'03_校对'/'成图';ART=W/'art'
def txt(p):return p.read_text(encoding="utf-8-sig")
def b64(p):return base64.b64encode(p.read_bytes()).decode('ascii')
def data(p):
 with p.open('rb') as f:typ='png' if f.read(4)==b'\x89PNG' else 'jpeg'
 return 'data:image/'+typ+';base64,'+b64(p)
def encode(p,to,q=3,sz=1024):
 if not to.exists() or to.stat().st_mtime<p.stat().st_mtime:
  subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(p),'-vf',f'scale=min(iw\\,{sz}):-2:flags=lanczos','-q:v',str(q),'-pix_fmt','yuvj444p',str(to)],check=True)
 return to
def art(p):return data(encode(p,ART/(p.stem+'.jpg'),2,1920))
meta=json.loads(txt(W/'meta_core.json'))
img={n:data(W/'geo'/v) for n,v in meta.pop('tex').items()}
for k in range(2):img[f'tree{k}.png']=data(ART/f'tree{k}.png')
for a in {v[0]for v in meta['surfaces'].values()}:
 for k in ('color','normal','rough'):
  img[a+'/'+k]=data(encode(A/a/(k+'.jpg'),ART/(a+'_'+k+'.jpg'),3 if k!='normal' else 4,1024 if k!='rough' else 512))
for a in ['fern_02','flower_gazania','grass_bermuda_01','shrub_02']:
 img[a+'/color']=data(A/a/'textures'/(a+'_diff_1k.jpg'));img[a+'/alpha']=data(A/a/'alpha.jpg')
img['leaf/color']=data(A/'tree_small_02/textures/tree_small_02_leaves_diff_1k.jpg')
for idx,suffix in [('bark',''),('branch','branch_')]:
 for field,name in [('color','diff'),('normal','nor_gl')]:img[idx+'/'+field]=data(A/('tree_small_02/textures/tree_small_02_'+suffix+name+'_1k.jpg'))
meta['img']=img
meta['hdr']=b64(A/'kloofendal_48d_partly_cloudy_puresky_1k.hdr')
meta['route']=[[round(j,4)for j in run8(i/24)] for i in range(2737)]
meta['plan']=data(ART/'plan.png')
meta['after']=art(D/'05_交付'/'图书馆校道_V8_2.png')
if 'assets' in sys.argv:
 print('packed textures',len(img),sum(map(len,img.values())));sys.exit()
meta['geoB64']=b64(W/'data.gz')
lib=W/'lib'
loader=txt(lib/'examples/jsm/loaders/RGBELoader.js').replace('import {','(()=>{const {',1).replace("} from 'three';","}=THREE;").replace('export { RGBELoader };','window.RGBELoader=RGBELoader;})();')
html=txt(W/'index.html').replace('/*STYLE*/',txt(W/'style.css')).replace('@POSTER',meta['after'])
out=D.parent/'衡阳八中_V8_2_校园漫游.html'
with out.open('w',encoding='utf8')as f:
 f.write(html.split('<!--APP-->')[0])
 f.write('<script>/*! '+txt(lib/'LICENSE')+' */\n'+txt(lib/'three.min.js')+'\n'+loader+'\n</script>\n')
 f.write('<script>window.__META__=')
 json.dump(meta,f,ensure_ascii=False,separators=(',',':'))
 f.write(';\n</script><script>\n')
 for file in ('render.js','walk.js','ui.js'):f.write(txt(W/file)+'\n')
 f.write('\n</script></body></html>')
print(out,out.stat().st_size)


