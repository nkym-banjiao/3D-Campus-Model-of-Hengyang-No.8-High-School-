const $=s=>document.querySelector(s),cv=$('#view');
const PI=Math.PI,sin=Math.sin,cos=Math.cos,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),hyp=Math.hypot,sqrt=Math.sqrt;
const D=window.__META__;
const MCOLL=D.matColl,TYPE=D.matType;
const TESTMODE=/[?&]q=test/.test(location.search);
let quality=1,scene=null,camera=null,renderer=null,sunLight=null,avatar=null,ready3=false;
let geo=[],objs=[],recs=[],triSeq=0;
let W=1,H=1,aspect=1,tanHalf=.655,triangles=0,frameNo=0;
const lin=(r,g,b)=>new THREE.Color().setRGB(r,g,b,THREE.LinearSRGBColorSpace);
const status=(s,f)=>{if(typeof setStatus==='function')setStatus(s,f);};
const nextFrame=()=>new Promise(r=>requestAnimationFrame(()=>r()));

// ---------- decode helpers ----------
function octDecode(ex,ey){
 let x=ex/127,y=ey/127,z=1-Math.abs(x)-Math.abs(y);
 if(z<0){const ox=(1-Math.abs(y))*(x<0?-1:1),oy=(1-Math.abs(x))*(y<0?-1:1);x=ox;y=oy;}
 const l=Math.hypot(x,y,z)||1;return [x/l,y/l,z/l];
}
function hash3(x,y,z){let h=Math.sin(x*12.9898+y*78.233+z*37.719)*43758.5453;return h-Math.floor(h);}

// ---------- scene init ----------
async function initThree(){
 if(!window.THREE)throw Error('Three.js 未加载');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:false,powerPreference:'high-performance',stencil:false});
 renderer.outputColorSpace=THREE.SRGBColorSpace;
 renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.04;
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
 scene=new THREE.Scene();
 camera=new THREE.PerspectiveCamera(66,1,0.07,2100);camera.up.set(0,0,1);
 scene.fog=new THREE.Fog(0xbcd4ea,180,1080);
 scene.fog=new THREE.FogExp2(0xc3d1db,.00141);
 THREE.Object3D.DEFAULT_UP.set(0,0,1);
 sunLight=new THREE.DirectionalLight(lin(...D.sun.color),3.12);
 sunLight.position.fromArray(D.sun.to).multiplyScalar(545);
 sunLight.castShadow=true;sunLight.shadow.camera.near=1;sunLight.shadow.camera.far=1080;
 sunLight.shadow.bias=-.000014;sunLight.shadow.normalBias=.027;
 scene.add(sunLight,sunLight.target);
 const skyFill=new THREE.HemisphereLight(0xfffaf3,0xd4c9bd,.75);
 skyFill.position.set(0,0,10);scene.add(skyFill);
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(3500,3500),new THREE.MeshStandardMaterial({color:0x49573d}));
 floor.position.z=-4;floor.receiveShadow=true;scene.add(floor);
 if(matchMedia('(pointer:coarse)').matches||navigator.hardwareConcurrency<=4)quality=.67;
 renderer.shadowMap.autoUpdate=false;setShadowQuality();resize();
}
const cache=new Map(),textures={},texVariant=i=>textures['tree'+i+'.png'];
let recast=true,skyMesh=null,lightBias=1;
function decode(value){const s=atob(value),b=new Uint8Array(s.length);for(let i=0;i<b.length;i++)b[i]=s.charCodeAt(i);return b}
async function loadImages(){
 status('读取实拍天空与表面纹理',.12);
 const hdr=new RGBELoader().parse(decode(D.hdr).buffer);D.hdr=null;
 const tex=new THREE.DataTexture(hdr.data,hdr.width,hdr.height,THREE.RGBAFormat,THREE.HalfFloatType);
 tex.colorSpace=THREE.LinearSRGBColorSpace;tex.flipY=true;tex.minFilter=tex.magFilter=THREE.LinearFilter;tex.needsUpdate=true;
 const ball=new THREE.SphereGeometry(1300,64,32);ball.scale(-1,1,1);
 skyMesh=new THREE.Mesh(ball,new THREE.MeshBasicMaterial({map:tex,fog:false,side:THREE.FrontSide,depthWrite:false}));
 skyMesh.rotation.x=PI/2;skyMesh.renderOrder=-9999;skyMesh.frustumCulled=false;scene.add(skyMesh);
 const pm=new THREE.PMREMGenerator(renderer);
 scene.environment=pm.fromEquirectangular(tex).texture;pm.dispose();
 // Rotate environment sampling from Blender Z-up to the lat-long texture's Y-up frame.
 const box=THREE.ShaderChunk.envmap_physical_pars_fragment;
 THREE.ShaderChunk.envmap_physical_pars_fragment=box.replaceAll('textureCubeUV( envMap, worldNormal,','textureCubeUV( envMap, vec3(worldNormal.x,worldNormal.z,-worldNormal.y),').replaceAll('textureCubeUV( envMap, reflectVec,','textureCubeUV( envMap, vec3(reflectVec.x,reflectVec.z,-reflectVec.y),');
 const loader=new THREE.TextureLoader(),names=Object.keys(D.img);
 let count=0;
 for(let a=0;a<names.length;a+=10)await Promise.all(names.slice(a,a+10).map(async k=>{
  const t=await loader.loadAsync(D.img[k]);delete D.img[k];
  if(!/\/(normal|rough|alpha)$/.test(k))t.colorSpace=THREE.SRGBColorSpace;
  if(k.includes('/')||k.startsWith('pbr_'))t.wrapS=t.wrapT=THREE.RepeatWrapping;
  t.anisotropy=Math.min(quality<.8?2:6,renderer.capabilities.getMaxAnisotropy());
  textures[k]=t;status('铺设校道、外墙和植被',.13+.2*(++count)/names.length);
 }));
}
function getMaterial(i){
 if(cache.has(i))return cache.get(i);
 const [n,c,r,mt,lt,k]=D.palette[i],su=D.surfaces[n],leaf=TYPE[i]===6;
 const std=new THREE.MeshStandardMaterial({name:n,side:THREE.DoubleSide,color:lin(...c),roughness:clamp(r,.074,1),metalness:mt,envMapIntensity:.30});
 std.shadowSide=THREE.DoubleSide;
 let scale=0,base=0;
 if(su){
  const [a,sz,tint,rough,old,fac,strength]=su;
  std.map=textures[a+'/color'];std.normalMap=textures[a+'/normal'];std.roughnessMap=textures[a+'/rough'];
  std.normalScale.setScalar(strength*1.14);std.roughness=clamp(rough*1.24,.33,1);
  scale=sz;
  std.color=old?lin(...c):lin(...tint);
  if(old&&k.startsWith('pbr_')&&textures[k]&&!k.includes('oak'))base=textures[k];
 }else if(n.startsWith('乔木 PH / ')){
  const a=n.split(' / ')[1];std.color.setScalar(.91);std.map=textures[a+'/color'];std.normalMap=textures[a+'/normal'];std.normalScale.setScalar(.68);
  if(a==='bark'){
   std.onBeforeCompile=sh=>{
    sh.vertexShader='varying float localHeight;\n'+sh.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nlocalHeight=position.z;');
    sh.fragmentShader='varying float localHeight;\n'+sh.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\nif(localHeight<1.04)diffuseColor.rgb=mix(vec3(.605,.587,.56),diffuseColor.rgb,.08);');
   };
  }
 }else if(n.startsWith('PH ')){
  const a=n.slice(3).split('.')[0];std.map=textures[a+'/color'];std.alphaMap=textures[a+'/alpha'];std.alphaTest=.4;std.color=lin(.59,.71,.56);std.roughness=.85;
 }else if(leaf){
  std.map=textures['leaf/color'];std.color=lin(c[0]/.125,c[1]/.167,c[2]/.06);std.envMapIntensity=.45;
 }else if(k){
  std.map=textures[k];std.color.setScalar(1);
  if(k.startsWith('pbr_')){scale=/track|turf|court/.test(k)?5.8:1.75;std.color.setScalar(.91)}
  else if(/desktop|canteen/.test(k)){std.emissiveMap=std.map;std.emissive.setScalar(.48)}
 }else if(TYPE[i]===5){
  std.transparent=true;std.opacity=.285;std.depthWrite=false;std.color.setRGB(.2,.34,.39);std.envMapIntensity=.58;
 }else if(/^窗 · |蓝窗|玻璃幕墙|玻璃$|湖面/.test(n)){
  std.roughness=.098;std.metalness=.53;std.envMapIntensity=.83;
 }else if(lt>.01||n.includes('日光灯')){std.emissive=lin(1,.97,.89);std.emissiveIntensity=clamp(lt,.55,2.1)}
 if(scale){
  const mapping='vec3 aa=abs(normal);vec3 p=position;vec2 pUV=aa.z>.66?p.xy:(aa.x>aa.y?p.yz:p.xz);';
  const ms=mapping+'vMapUv=pUV/'+scale.toFixed(5)+';'+(std.normalMap?'vNormalMapUv=vMapUv;vRoughnessMapUv=vMapUv;':'');
  std.customProgramCacheKey=()=>ms+(base?'brick':'')+(su&&su[4]?su[0]:'');
  std.onBeforeCompile=sh=>{
   sh.vertexShader=sh.vertexShader.replace('#include <uv_vertex>','#include <uv_vertex>\n'+ms);
   if(su&&su[4]){
    const gain=(su[0]==='wood_table_001'?12:su[0]==='granite_tile_02'?1.7:3.3).toFixed(2);
    sh.fragmentShader=sh.fragmentShader.replace('#include <map_fragment>','float micro=dot(texture2D(map,vMapUv).rgb,vec3(.21,.72,.07));diffuseColor.rgb*=mix(1.,clamp(micro*'+gain+',.55,1.35),.22);'+(base?'float gv=dot(texture2D(facade,vMapUv*.54).rgb,vec3(.25,.55,.2));diffuseColor.rgb*=clamp(gv*1.35+.245,.78,1.055);':''));
   }
   if(base){
    sh.uniforms.facade={value:base};
    sh.fragmentShader='uniform sampler2D facade;\n'+sh.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\nvec3 tile=texture2D(facade,vMapUv*.54).rgb;float gv=dot(tile,vec3(.25,.55,.2));diffuseColor.rgb*=clamp(gv*1.35+.225,.62,1.19);');
   }
  };
 }
 cache.set(i,std);return std;
}
// ---------- geometry ----------
function buildGeometries(data){
 status('正在构建校园三维模型…',.35);
 geo.length=0;
 D.geo.forEach((g,mi)=>{
  // decode all chunks into unified arrays
  const chunks=[];let totalV=0,totalT=0;
  for(const ch of g.chunks){
   const [off,idxOff,nV,nT,triStart,lo,sc,ul,us]=ch;
   const pos=new Float32Array(nV*3),nrm=new Float32Array(nV*3),uv=new Float32Array(nV*2),attr=new Uint16Array(nV);
   const dv=new DataView(data.buffer,data.byteOffset+off,nV*14);
   for(let i=0;i<nV;i++){
    const qx=dv.getUint16(i*2,true),qy=dv.getUint16((nV+i)*2,true),qz=dv.getUint16((2*nV+i)*2,true);
    pos[i*3]=lo[0]+qx*sc[0];pos[i*3+1]=lo[1]+qy*sc[1];pos[i*3+2]=lo[2]+qz*sc[2];
    const qu=dv.getUint16((3*nV+i)*2,true),qv=dv.getUint16((4*nV+i)*2,true);
    uv[i*2]=ul[0]+qu*us[0];uv[i*2+1]=ul[1]+qv*us[1];
    attr[i]=dv.getUint16((5*nV+i)*2,true);
   }
   // normals: planar na|nb
   for(let i=0;i<nV;i++){
    const flat=(attr[i]&0x8000)!==0;
    if(!flat){const na=dv.getInt8(12*nV+i),nb=dv.getInt8(13*nV+i);const n=octDecode(na,nb);nrm[i*3]=n[0];nrm[i*3+1]=n[1];nrm[i*3+2]=n[2];}
   }
   const idx=new Uint32Array(nT*3);const iv=new DataView(data.buffer,data.byteOffset+idxOff,nT*6);
   for(let i=0;i<nT*3;i++)idx[i]=iv.getUint16(i*2,true);
   chunks.push({pos,nrm,uv,attr,idx,nV,nT,triStart,off:totalV});
   totalV+=nV;totalT+=nT;
  }
  // merge
  const pos=new Float32Array(totalV*3),nrm=new Float32Array(totalV*3),uv=new Float32Array(totalV*2),attr=new Uint16Array(totalV);
  const idx=new Uint32Array(totalT*3);const rank=new Uint8Array(totalT);const triMat=new Uint16Array(totalT);
  const counts=g.counts;let vo=0,to=0;
  for(const ch of chunks){
   pos.set(ch.pos,vo*3);nrm.set(ch.nrm,vo*3);uv.set(ch.uv,vo*2);attr.set(ch.attr,vo);
   for(let t=0;t<ch.nT;t++){const gid=to+t;idx[gid*3]=ch.idx[t*3]+vo;idx[gid*3+1]=ch.idx[t*3+1]+vo;idx[gid*3+2]=ch.idx[t*3+2]+vo;triMat[gid]=attr[ch.idx[t*3]+vo]&0x7fff;rank[gid]=gid<counts[0]?0:gid<counts[1]?1:gid<counts[2]?2:3;}
   vo+=ch.nV;to+=ch.nT;
  }
  // face normals for flat triangles
  for(let t=0;t<totalT;t++){
   const i0=idx[t*3],i1=idx[t*3+1],i2=idx[t*3+2];
   if((attr[i0]&0x8000)===0)continue;
   const ax=pos[i0*3],ay=pos[i0*3+1],az=pos[i0*3+2];
   const ux=pos[i1*3]-ax,uy=pos[i1*3+1]-ay,uz=pos[i1*3+2]-az;
   const wx=pos[i2*3]-ax,wy=pos[i2*3+1]-ay,wz=pos[i2*3+2]-az;
   let nx=uy*wz-uz*wy,ny=uz*wx-ux*wz,nz=ux*wy-uy*wx;const l=Math.hypot(nx,ny,nz)||1;nx/=l;ny/=l;nz/=l;
   nrm[i0*3]=nrm[i1*3]=nrm[i2*3]=nx;nrm[i0*3+1]=nrm[i1*3+1]=nrm[i2*3+1]=ny;nrm[i0*3+2]=nrm[i1*3+2]=nrm[i2*3+2]=nz;
  }
  const usedMats=new Set(triMat);let col=null;
  // local material list: sorted ids, glass last
  const matIds=[...usedMats].sort((a,b)=>{const ga=TYPE[a]===5?1:0,gb=TYPE[b]===5?1:0;return ga-gb||a-b;});
  const localOf=new Map();matIds.forEach((m,i)=>localOf.set(m,i));
  const matsArr=matIds.map(id=>getMaterial(id));
  const posAttr=new THREE.BufferAttribute(pos,3),nrmAttr=new THREE.BufferAttribute(nrm,3),uvAttr=new THREE.BufferAttribute(uv,2);
  let colAttr=null;if(col)colAttr=new THREE.BufferAttribute(col,3);
  function makeLod(maxRank){
   // choose triangles; count per material
   const cnt=new Uint32Array(matIds.length);let n=0;
   for(let t=0;t<totalT;t++){if(rank[t]>maxRank&&rank[t]!==3)continue;cnt[localOf.get(triMat[t])]++;n++;}
   if(n===0)return null;
   const indices=new Uint32Array(n*3);const groups=[];let off=0;
   const start=new Uint32Array(matIds.length);
   for(let li=0;li<matIds.length;li++){start[li]=off;off+=cnt[li]*3;}
   const cur=start.slice();
   for(let t=0;t<totalT;t++){
    if(rank[t]>maxRank&&rank[t]!==3)continue;
    const li=localOf.get(triMat[t]);const p=cur[li];indices[p]=idx[t*3];indices[p+1]=idx[t*3+1];indices[p+2]=idx[t*3+2];cur[li]=p+3;
   }
   off=0;
   for(let li=0;li<matIds.length;li++){if(cnt[li]>0){groups.push([off,cnt[li]*3,li]);off+=cnt[li]*3;}}
   const geom=new THREE.BufferGeometry();
   geom.setAttribute('position',posAttr);geom.setAttribute('normal',nrmAttr);geom.setAttribute('uv',uvAttr);if(colAttr)geom.setAttribute('color',colAttr);
   geom.setIndex(new THREE.BufferAttribute(indices,1));
   for(const gr of groups)geom.addGroup(gr[0],gr[1],gr[2]);
   geom.boundingSphere=new THREE.Sphere(new THREE.Vector3(0,0,0),1e7);
   return geom;
  }
  geo[mi]={g,cls:g.cls,lo:g.lo,hi:g.hi,chunks:chunks.map(ch=>({pos:ch.pos,attr:ch.attr,ix:ch.idx,cells:null})),mats:matsArr,matIds,makeLod,counts}; });
}
function chunkCollisionData(ch){if(ch.cells!==undefined&&ch.pos)return;}
function buildObjects(){
 objs.length=0;
 D.inst.forEach((a,idx)=>{
  const [mi,fl,m00,m01,m10,m11,tx,ty,z0,sz,cx,cy,cz,dx,dy,dz]=a;
  const g=geo[mi];
  const m16=new Float32Array([m00,m10,0,0,m01,m11,0,0,0,0,sz,0,tx,ty,z0,1]);
  const tree=(fl&1)?D.imp.findIndex(t=>t.mesh===mi):-1;
  const o={idx,mi,g,fl,m00,m01,m10,m11,tx,ty,z0,sz,cx,cy,cz,dx,dy,dz,r:hyp(dx,dy,dz),tree,m16,list:{}};
  o.sph=new THREE.Sphere(new THREE.Vector3(cx,cy,cz),o.r);
  objs.push(o);
 });
}
function buildInstances(){
 status('正在实例化校园场景…',.78);
 recs=[];
 const dummy=new THREE.Object3D();
 geo.forEach((g,mi)=>{
  const list=objs.filter(o=>o.mi===mi);const cap=list.length||1;
  const rec={mi,cls:g.cls,tree:g.cls===2,cap,list,full:null,mid:null,far:null,bill:null,cnt:{full:[],mid:[],far:[],bill:[]}};
  if(g.cls!==2){
   const gf=g.makeLod(3); // all (opaque+glass)
   const cast=g.cls!==1&&g.cls!==4;
   const mk=(geom,castS)=>{const im=new THREE.InstancedMesh(geom,g.mats,cap);im.frustumCulled=false;im.castShadow=castS;im.receiveShadow=true;im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);im.count=0;im.visible=false;scene.add(im);return im;};
   if(gf){
    rec.full=mk(gf,cast);
    // mid & far share same mats array
    const gm=g.makeLod(1);if(gm){rec.mid=mk(gm,cast);}
    const gfa=g.makeLod(0);if(gfa&&g.counts[0]>0){rec.far=mk(gfa,cast);}else rec.far=null;
   }
  }else{
   const gf=g.makeLod(3);
   if(gf){const im=new THREE.InstancedMesh(gf,g.mats,cap);im.frustumCulled=false;im.castShadow=true;im.receiveShadow=true;im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);im.count=0;im.visible=false;scene.add(im);rec.full=im;}
   // billboard
   const imp=D.imp.find(t=>t.mesh===mi);
   if(imp){
    const tex=texVariant(imp.tile,1,true);const bm=new THREE.MeshBasicMaterial({map:tex,alphaTest:.49,side:THREE.DoubleSide,toneMapped:false,color:0xe9efe5});
    const bg=makeBillboardGeom(imp);
    const im=new THREE.InstancedMesh(bg,bm,cap);im.frustumCulled=false;im.castShadow=false;im.receiveShadow=false;im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);im.count=0;im.visible=false;scene.add(im);rec.bill=im;
   }
  }
  recs.push(rec);
 });
 // release JS-only decode buffers not needed after geom creation? need chunk pos for collision; keep.
}
function makeBillboardGeom(imp){
 const S=imp.S,cx=imp.cx,cy=imp.cy,cz=imp.cz,h=S*.5,x0=cx-h,x1=cx+h,y0=cy-h,y1=cy+h,z0=cz-h,z1=cz+h;
 const pos=new Float32Array([x0,cy,z0,x1,cy,z0,x1,cy,z1,x0,cy,z1, cx,y0,z0,cx,y1,z0,cx,y1,z1,cx,y0,z1]);
 const uv=new Float32Array([0,0,1,0,1,1,0,1, 0,0,1,0,1,1,0,1]);
 const nr=new Float32Array([0,-1,0,0,-1,0,0,-1,0,0,-1,0, 1,0,0,1,0,0,1,0,0,1,0,0]);
 const idx=new Uint16Array([0,1,2,0,2,3, 4,5,6,4,6,7]);
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('uv',new THREE.BufferAttribute(uv,2));g.setAttribute('normal',new THREE.BufferAttribute(nr,3));g.setIndex(new THREE.BufferAttribute(idx,1));g.boundingSphere=new THREE.Sphere(new THREE.Vector3(cx,cy,cz),S*1.2);return g;
}

const frustum=new THREE.Frustum(),_m=new THREE.Matrix4(),_v=new THREE.Vector3();
const LOD={near:48,mid:164,maxD:620,treeNear:17,treeFar:680,interior:19,nearS:27,midS:93,maxDS:420,treeNearS:9,treeFarS:280,interiorS:13};
function updateBatches(){
 if(!camera)return;
 const eye=cam.eye;const ex=eye[0],ey=eye[1],ez=eye[2];
 for(const r of recs){r.cnt.full.length=0;r.cnt.mid.length=0;r.cnt.far.length=0;r.cnt.bill.length=0;}
 const low=quality<.8;
 const nearD=low?LOD.nearS:LOD.near,midD=low?LOD.midS:LOD.mid,maxD=low?LOD.maxDS:LOD.maxD,treeNear=low?LOD.treeNearS:LOD.treeNear,treeFar=low?LOD.treeFarS:LOD.treeFar,interiorD=low?LOD.interiorS:LOD.interior;
 // reconstruct frustum from camera matrices
 camera.updateMatrixWorld();_m.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);frustum.setFromProjectionMatrix(_m);
 for(const o of objs){
  if(!frustum.intersectsSphere(o.sph)&&Math.hypot(ex-o.cx,ey-o.cy)>o.r+22)continue;
  const dx=o.cx-ex,dy=o.cy-ey,dz=o.cz-ez;
  const dist=Math.max(0,Math.sqrt(dx*dx+dy*dy+dz*dz)-o.r*0.6);
  if((o.fl&8)&&dist>(low?28:61))continue;
  if(o.r<2&&dist>(fly?480:180))continue;if(o.r<6&&dist>510&&!fly)continue;if(dist>maxD&&!fly)continue;
  const r=recs[o.mi];if(!r)continue;
  if(o.fl&2){if(dist>interiorD||Math.abs(dz)>5)continue;r.cnt.full.push(o);continue;}
  if(o.tree>=0){if(dist<treeNear||(fly&&dist<treeNear*1.12)){if(r.full)r.cnt.full.push(o);}else if(r.bill&&(dist<treeFar||fly))r.cnt.bill.push(o);continue;}
  if(o.fl&16){r.cnt.full.push(o);continue;}
  if(dist<nearD){if(r.full)r.cnt.full.push(o);else if(r.mid)r.cnt.mid.push(o);}
  else if(dist<midD){if(r.mid)r.cnt.mid.push(o);else if(r.far)r.cnt.far.push(o);}
  else{if(r.far)r.cnt.far.push(o);else if(r.mid)r.cnt.mid.push(o);else if(r.full)r.cnt.full.push(o);}
 }
 for(const r of recs){
  for(const k of ['full','mid','far','bill']){
   const im=r[k];if(!im)continue;const arr=r.cnt[k];const n=arr.length;
   if(n===0){im.visible=false;continue;}
   const a=im.instanceMatrix.array;
   for(let i=0;i<n;i++){const s=arr[i].m16;a.set(s,i*16);}
   im.count=n;im.visible=true;im.instanceMatrix.needsUpdate=true;
  }
 }
}

// ---------- camera & render ----------
const cam={eye:[0,0,2],fw:[0,1,0],rt:[1,0,0],up:[0,0,1]};
function setupCam(){
 const sy=sin(yaw),cy=cos(yaw),sp=sin(pitch),cp=cos(pitch);
 cam.fw=[sy*cp,cy*cp,sp];cam.rt=[cy,-sy,0];cam.up=[-sy*sp,-cy*sp,cp];
 let e=[x,y,viewZ+1.62];
 if(fly)e=[x,y,z+1.62];
 else if(third){
  const arm=followArm(cam.fw);
  e=[x-cam.fw[0]*arm,y-cam.fw[1]*arm,viewZ+1.45-cam.fw[2]*arm];
  if(arm<.55)e=[x,y,viewZ+1.62];
 }
 cam.eye=e;
}
function resize(){
 if(!renderer)return;
 const cap=quality>1.2?2:quality>.8?1.25:.8;
 const dpr=window.devicePixelRatio||1;
 renderer.setPixelRatio(TESTMODE?1:Math.min(Math.sqrt((quality>1.2?4200000:quality>.8?2350000:1300000)/(innerWidth*innerHeight)),Math.max(dpr,quality>1.2?1.5:1),cap));
 renderer.setSize(innerWidth,innerHeight,false);
 W=innerWidth;H=innerHeight;aspect=W/H;tanHalf=.655;
 camera.aspect=aspect;camera.fov=clamp(2*Math.atan(tanHalf/Math.min(1,aspect))*180/PI,58,96);camera.updateProjectionMatrix();
}
function render(now){
 if(!renderer)return;
 const time=now/1000;
 setupCam();
 skyMesh.position.fromArray(cam.eye);
 camera.position.set(cam.eye[0],cam.eye[1],cam.eye[2]);
 camera.up.set(0,0,1);
 camera.lookAt(cam.eye[0]+cam.fw[0],cam.eye[1]+cam.fw[1],cam.eye[2]+cam.fw[2]);
 updateBatches();
 
 // animate cloud drift very slightly by offsetting background? skip (static sky)
 const inside=(x>10&&x<48&&y>-21&&y<23&&z<12)||(x>-83&&x<-13&&y>138&&y<209&&z<18)||(x>-7&&x<27&&y>100&&y<141&&z<20)||(x>0&&x<68&&y>31&&y<105&&z<19);
 renderer.toneMappingExposure=(inside?1.08:.94)*lightBias;
 const refX=Math.round(x/12)*12, refY=Math.round(y/12)*12;
 const reach=fly&&z>28?Math.max(124,Math.min(340,z*1.6+90)):quality>1.2?39:45;
 const sh=sunLight.shadow.camera;const tgt=sunLight.target.position;
 const tx=reach>160?12:refX,ty=reach>160?145:refY;
 if(sh.right!==reach||tgt.x!==tx||tgt.y!==ty){
   renderer.shadowMap.needsUpdate=true;sh.left=-reach;sh.right=reach;sh.bottom=-reach;sh.top=reach;sh.updateProjectionMatrix();
   sunLight.position.x+=tx-tgt.x;sunLight.position.y+=ty-tgt.y;tgt.x=tx;tgt.y=ty;
   sunLight.shadow.normalBias=reach>130?.14:.028;
 }
 if(recast||frameNo%90===0){renderer.shadowMap.needsUpdate=true;recast=false} renderer.render(scene,camera);triangles=renderer.info.render.triangles;
 frameNo++;
}
function setShadowQuality(){
 if(!sunLight)return;
 const sz=Math.min(renderer.capabilities.maxTextureSize,quality<.8?1024:quality>1.2?4096:2048);
 if(sunLight.shadow.mapSize.x!==sz){sunLight.shadow.mapSize.set(sz,sz);if(sunLight.shadow.map){sunLight.shadow.map.dispose();sunLight.shadow.map=null;}}
}
async function initAll(){
 await initThree();
 await loadImages();
 const bin=atob(D.geoB64);D.geoB64=null;
 const bytes=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)bytes[i]=bin.charCodeAt(i);
 let raw;
 if(typeof DecompressionStream!=='undefined'){raw=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
 else throw Error('浏览器不支持离线解压，请改用新版 Edge 或 Chrome。');
 const data=new Uint8Array(raw);
 buildGeometries(data);
 buildObjects();
 buildInstances();
 
 ready3=true;
}


