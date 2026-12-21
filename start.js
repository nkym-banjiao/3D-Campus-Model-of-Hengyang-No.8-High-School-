'use strict';
// The same gzip parts as the downloadable edition. Only decode data, never execute HTML.
async function readCampus(m,report,get=fetch){
  const completed=m.parts.map(()=>0),sum=a=>a.reduce((x,y)=>x+y,0);
  const total=sum(m.parts.map(p=>p.size));
  let fraction=0,disposed=false,consumed=0;
  function update(){
    const b=sum(completed);
    fraction=Math.max(fraction,.68*b/total+.11*consumed/m.bytes);
    report(b===total?'正在还原校园':'加载场景　'+(b/1e6).toFixed(1)+' / '+Math.round(total/1e6)+' MB',fraction);
  }
  async function match(buf,sha){
    const val=await crypto.subtle.digest('SHA-256',buf);
    return Array.from(new Uint8Array(val),c=>c.toString(16).padStart(2,'0')).join('')===sha;
  }
  const active=new Set();
  async function part(i){
    const spec=m.parts[i];
    for(let retry=0;retry<3&&!disposed;retry++){
      const controller=new AbortController();active.add(controller);
      let timer;const reset=()=>{clearTimeout(timer);timer=setTimeout(()=>controller.abort(),60000)};
      try{
        reset();completed[i]=0;
        const r=await get(spec.name,{signal:controller.signal,cache:retry?'reload':'default'});
        if(!r.ok)throw Error('HTTP '+r.status);
        const file=new Uint8Array(spec.size),reader=r.body.getReader();
        for(;;){
          const {value,done}=await reader.read();if(done)break;
          reset();file.set(value,completed[i]);completed[i]+=value.length;update();
        }
        if(completed[i]!==spec.size||!await match(file,spec.sha256))throw Error('校验失败');
        return file;
      }catch(e){
        controller.abort();
        if(retry===2||disposed)throw Error('第 '+(i+1)+' 个分块加载失败，请检查网络后重试。');
        await new Promise(r=>setTimeout(r,450*(1+retry)));
      }finally{clearTimeout(timer);active.delete(controller)}
    }
  }
  // Keep at most three parts in flight and feed the inflater in file order.
  let next=0;const waiting=[];
  function fill(){while(next<m.parts.length&&waiting.length<3)waiting.push(part(next++).catch(e=>({error:e})))}
  const stream=new ReadableStream({async pull(c){
    fill();if(!waiting.length){c.close();return}
    const piece=await waiting.shift();
    if(piece.error)throw piece.error;
    c.enqueue(piece);fill();
  }});
  const meta=new Uint8Array(m.metadata+1),geo=new Uint8Array(m.geoLength);
  const ascii=new TextDecoder(),reader=stream.pipeThrough(new DecompressionStream('gzip')).getReader();
  let carry='',written=0;
  function flush(){
    const n=carry.length-carry.length%4;
    if(!n)return;
    const b64=carry.slice(0,n);carry=carry.slice(n);
    if(Uint8Array.fromBase64){
      const block=Uint8Array.fromBase64(b64);geo.set(block,written);written+=block.length;
    }else{
      const binary=atob(b64);
      for(let j=0;j<binary.length;j++)geo[written++]=binary.charCodeAt(j);
    }
  }
  try{
    for(;;){
      const {value,done}=await reader.read();if(done)break;
      const end=consumed+value.length;
      const a=Math.max(consumed,m.offset),b=Math.min(end,m.offset+m.metadata);
      if(a<b)meta.set(value.subarray(a-consumed,b-consumed),a-m.offset);
      const lo=Math.max(consumed,m.geoOffset),hi=Math.min(end,m.geoEnd);
      if(lo<hi){
        carry+=ascii.decode(value.subarray(lo-consumed,hi-consumed));
        if(carry.length>=262144)flush();
      }
      consumed=end;
    }
    flush();update();
    if(consumed!==m.bytes||written!==m.geoLength||carry.length||!await match(geo,m.geoHash))throw Error('模型数据校验失败，请刷新后重试。');
    meta[m.metadata]=125;
    const data=JSON.parse(new TextDecoder().decode(meta));
    delete data.after;data.geoPacked=geo;
    return data;
  }finally{
    disposed=true;for(const c of active)c.abort();
    reader.cancel().catch(()=>{});
  }
}
if(typeof document!=='undefined'){
  const by=id=>document.getElementById(id);
  let running=false,shown=0;
  const script=src=>new Promise((resolve,reject)=>{
    const s=document.createElement('script');s.src=src;
    s.onload=resolve;s.onerror=()=>reject(Error('无法下载漫游程序，请重试。'));document.head.appendChild(s);
  });
  const report=(msg,p)=>{
    shown=Math.max(shown,Math.min(100,Math.round(100*p)));
    by('phase').textContent=msg;
    by('amount').textContent=shown+'%';by('bar').firstElementChild.style.width=shown+'%';
  };
  window.campusFailure=message=>{
    by('load').hidden=false;by('load').style.opacity=1;
    by('choose').hidden=by('bar').hidden=by('amount').hidden=true;
    by('retry').hidden=by('transfer').hidden=false;
    by('phase').textContent=message;
    by('sizeNote').textContent='建议使用新版 Edge 或 Chrome，开启图形加速。';
  };
  async function enter(mode){
    if(running)return;
    running=true;by('choose').hidden=true;by('transfer').hidden=false;
    report('准备漫游',0);
    try{
      if(!window.DecompressionStream||!window.crypto?.subtle||!window.ReadableStream)throw Error('请用新版浏览器，通过 HTTPS 访问校园。');
      const test=document.createElement('canvas'),gl=test.getContext('webgl2')||test.getContext('webgl');
      if(!gl)throw Error('浏览器暂时无法使用 WebGL，请开启图形加速。');
      gl.getExtension('WEBGL_lose_context')?.loseContext();
      const [r]=await Promise.all([fetch('./campus.json',{cache:'no-cache'}),script('./assets/three.min.js').then(()=>script('./app.js'))]);
      if(!r.ok)throw Error('无法读取校园清单，请重试。');
      const d=await readCampus(await r.json(),report);
      by('sizeNote').textContent='正在构建三维场景，请稍候。';
      await window.startCampus(d,mode,report);
    }catch(e){
      console.error(e);window.campusFailure(/[\u4e00-\u9fa5]/.test(e.message)?e.message:'校园加载失败，请检查网络与可用内存。');
    }
  }
  by('retry').onclick=()=>location.reload();
  by('enter').onclick=()=>enter('walk');
  by('follow').onclick=()=>enter('run');
}
