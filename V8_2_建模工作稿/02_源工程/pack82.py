from pathlib import Path
import numpy as np,json,gzip
ROOT=Path(__file__).resolve().parents[1]/'04_网站'
exp=json.loads((ROOT/'geo/scene_export.json').read_text(encoding='utf8'))
mtype=[5 if n in ('平板玻璃 · 透光','服务楼 · 透光玻璃','餐厅明窗 · 透光玻璃','门帘 · 透明软胶') else 6 if '叶片 PH' in n else 0 for n in exp['mats']]
out=bytearray()
meshes_meta=[]; imp_mesh={}
for i,t in enumerate(exp['trees']): imp_mesh[t]=i
geo_root=ROOT/'geo'
def pack_chunk(used_local,verts,uvs,matv,norv,idx16):
    pos=verts[used_local]; uv=uvs[used_local]; mat=matv[used_local]; nor=norv[used_local]
    lo=pos.min(0); hi=pos.max(0); sc=np.maximum(hi-lo,1e-4)/65535.0
    q=np.rint((pos-lo)/sc).clip(0,65535).astype('<u2')
    ulo=uv.min(0); uhi=uv.max(0); usc=np.maximum(uhi-ulo,1e-4)/65535.0
    # if range is zero, keep simple
    usc=np.where(uhi-ulo<1e-5,1.0,usc)
    qu=np.rint((uv-ulo)/usc).clip(0,65535).astype('<u2')
    attr=mat.astype('<u2')
    flat=(mat & 0x8000)!=0
    nrm=nor.astype(np.float64).copy()
    nrm[flat]=0.0
    n=nrm/np.maximum(np.abs(nrm).sum(1,keepdims=True),1e-9)
    x=n[:,0]; y=n[:,1]; z=n[:,2]; neg=z<0
    ox=np.where(neg,(1-np.abs(y))*np.where(x>=0,1.0,-1.0),x)
    oy=np.where(neg,(1-np.abs(x))*np.where(y>=0,1.0,-1.0),y)
    na=np.rint(ox*127).clip(-127,127).astype('i1'); nb=np.rint(oy*127).clip(-127,127).astype('i1')
    off=len(out)
    out.extend(q[:,0].tobytes()); out.extend(q[:,1].tobytes()); out.extend(q[:,2].tobytes())
    out.extend(qu[:,0].tobytes()); out.extend(qu[:,1].tobytes())
    out.extend(attr.tobytes()); out.extend(na.tobytes()); out.extend(nb.tobytes())
    idxOff=len(out); out.extend(idx16.astype('<u2').tobytes())
    return [off,idxOff,len(used_local),int(idx16.size//3),[round(float(v),6) for v in lo],[round(float(v),8) for v in sc],[round(float(v),6) for v in ulo],[round(float(v),8) for v in usc]]
ORDER={}
for mi,minfo in enumerate(exp['meshes']):
    name=minfo['name']
    d=np.load(geo_root/f'm{mi:03d}.npz')
    pos=d['pos'].astype(np.float64); nor=d['nor'].astype(np.float32); uv=d['uv'].astype(np.float64); mat=d['mat'].astype(np.int32); idx=d['idx'].astype(np.int64)
    nt=len(idx)
    p0=pos[idx[:,0]]; p1=pos[idx[:,1]]; p2=pos[idx[:,2]]
    cr=np.cross(p1-p0,p2-p0); area=0.5*np.linalg.norm(cr,axis=1)
    tmat=mat[idx[:,0]] & 0x7fff
    ttype=np.array(mtype)[tmat]
    glass=(ttype==5)
    cls=0
    if name in imp_mesh: cls=2
    elif name.startswith('PH '):cls=3
    elif name.startswith('远景 / '):cls=4
    elif name.startswith('标准教室') or name.startswith('宿舍内装'): cls=1
    # weights
    w=np.ones(nt)
    w[np.isin(ttype,[1,2,3,4,7])]=1.5
    score=area*w
    isLeaf=(ttype==6)
    score[isLeaf]=area[isLeaf]*8.0
    if cls in (1,2):
        rank=np.full(nt,2,dtype=np.int8)
        rank[glass]=3
    else:
        rank=np.where(score>0.085,0,np.where(score>0.0055,1,2)).astype(np.int8)
        if isLeaf.mean()>0.3: rank[isLeaf]=0
        rank[glass]=3
    order=np.argsort(rank,kind='stable')
    idx=idx[order]; rank=rank[order]; tmat=tmat[order]
    n0=int((rank==0).sum()); n1=int((rank<=1).sum()); n2=int((rank<=2).sum())
    counts=[n0,n1,n2,nt]
    # chunks
    chunks=[]; triStart=0
    used=np.zeros(len(pos),dtype=bool); nused=0
    def emit(a,b):
        sub=idx[a:b]
        uv_ids=np.unique(sub)
        remap=np.full(len(pos),-1,dtype=np.int32); remap[uv_ids]=np.arange(len(uv_ids),dtype=np.int32)
        idx16=remap[sub]
        ch=pack_chunk(uv_ids,pos,uv,mat,nor,idx16)
        ts=(chunks[-1][4]+chunks[-1][3]) if chunks else 0
        chunks.append([ch[0],ch[1],ch[2],ch[3],ts,*ch[4:]])
    for a in range(0,nt,21000):emit(a,min(nt,a+21000))
    lo=pos.min(0); hi=pos.max(0)
    meshes_meta.append(dict(chunks=chunks,counts=counts,cls=cls,lo=[round(float(v),4) for v in lo],hi=[round(float(v),4) for v in hi],name=name))
    if mi%20==0 or nt>50000: print("mesh",mi,name[:22],"tris",nt,"cls",cls,"counts",counts,"chunks",len(chunks),flush=True)
# ---------------- objects ----------------
instances=[]; skipped=0; badm=0
DOOR_MESH='内黄外绿 · 铰链为原点'
for ob in exp['objects']:
    if ob['name']=='展示底面': skipped+=1; continue
    mi=ob['mesh']; mm=meshes_meta[mi]; m=ob['m']
    if abs(m[2])>2e-4 or abs(m[6])>2e-4 or abs(m[8])>2e-4 or abs(m[9])>2e-4: badm+=1
    m00,m01,m10,m11,tx,ty=m[0],m[1],m[4],m[5],m[3],m[7]
    z0,sz=m[11],m[10]
    cls=mm['cls']
    fl=0
    if cls==2: fl|=1
    if cls==3:fl|=8
    if cls==4:fl|=16
    if cls==1: fl|=2
    if mm['name']==DOOR_MESH: fl|=4
    lo=mm['lo']; hi=mm['hi']
    xs=[];ys=[];zs=[]
    for x in (lo[0],hi[0]):
        for y in (lo[1],hi[1]):
            xs.append(m00*x+m01*y+tx); ys.append(m10*x+m11*y+ty)
    for z in (lo[2],hi[2]): zs.append(z0+sz*z)
    cx=(min(xs)+max(xs))/2; cy=(min(ys)+max(ys))/2; cz=(min(zs)+max(zs))/2
    dx=(max(xs)-min(xs))/2; dy=(max(ys)-min(ys))/2; dz=(max(zs)-min(zs))/2
    instances.append([mi,fl,round(m00,5),round(m01,5),round(m10,5),round(m11,5),round(tx,4),round(ty,4),round(z0,4),round(sz,5),round(cx,4),round(cy,4),round(cz,4),round(dx,4),round(dy,4),round(dz,4)])
print("instances",len(instances),"skipped",skipped,"badm",badm)

trees=json.loads((ROOT/'art/trees.json').read_text(encoding='utf8'))
imp_meta=[]
for i,t in enumerate(trees):
    for j,me in enumerate(exp['meshes']):
        if me['name']==t['name']:imp_meta.append(dict(mesh=j,tile=i,**{k:t[k]for k in ('S','cx','cy','cz')}))
meta=dict(geo=meshes_meta,inst=instances,imp=imp_meta,matType=mtype,matColl=[int(t not in [5,6] and not n.startswith(('PH ','远景 / '))) for t,n in zip(mtype,exp['mats'])],surfaces=json.loads((ROOT.parent/'03_校对/surfaces.json').read_text(encoding='utf8')),**{k:exp[k]for k in ('cams','palette','sun','tex')})
(ROOT/'meta_core.json').write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf8')
(ROOT/'data.gz').write_bytes(gzip.compress(out,compresslevel=3))
print(len(out),len(imp_meta),len(instances))
