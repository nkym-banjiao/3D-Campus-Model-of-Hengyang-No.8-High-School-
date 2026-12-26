const icons={
 x:'M6 6l12 12M18 6L6 18',pin:'M12 22S4.5 15 4.5 9.5a7.5 7.5 0 1 1 15 0C19.5 15 12 22 12 22M15 9.5a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 map:'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16',
 camera:'M3 6h4l2-3h6l2 3h4v14H3zM16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
 compare:'M3 5h18v14H3zM12 2v20M3 16l4-4 5 4 4-5 5 5',
 full:'M8 3H3v5m13-5h5v5M3 16v5h5m8 0h5v-5',tune:'M3 7h3m5 0h10M3 17h10m5 0h3M11 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0',
 walk:'M15.5 4a1.6 1.6 0 1 1-3.2 0 1.6 1.6 0 1 1 3.2 0M5 13l1.5-4 5-2 3.4 4.3 4.5 1M11.5 7l-2 7 5.2 2.6L16 22m-6.5-8-2 5-4 2',
 fly:'M3 11 21 3l-7 18-3-8-8-2zM11 13 21 3',
 route:'M7 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0M7 18h10.5a3.3 3.3 0 1 0 0-6.6h-11a3.2 3.2 0 0 1 0-6.4H17m-3-3 3 3-3 3',
 show:'M2 12Q12 -3 22 12 12 27 2 12M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 hide:'M3 3l18 18M9 5Q17 4 22 12l-3 4M6 7l-4 5q6 9 15 6m-8-8a3.6 3.6 0 0 0 5 5',up:'M5 15l7-7 7 7',down:'M5 9l7 7 7-7',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0M15 15l6 6',play:'M6 3v18l15-9z',pause:'M8 4v16m8-16v16',go:'M4 12h16m-6-6 6 6-6 6'
};
const all=s=>[...document.querySelectorAll(s)],icon=n=>'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[n]+'"/></svg>';
all('[data-i]').forEach(o=>{o.innerHTML=icon(o.dataset.i);if(o.title)o.setAttribute('aria-label',o.title)});
const act=n=>$('[data-act="'+n+'"]'),openPanel=()=>$('dialog[open]');
let dirty=true,muted=true,timer=0,zone='全部',sensitivity=1,sceneTime=0,touring=false,paused=false,rate=1,nearest=0;
function announce(t){if(muted)return;const o=$('#toast');o.textContent=t;o.style.opacity=1;clearTimeout(timer);timer=setTimeout(()=>o.style.opacity=0,1700)}
function setStatus(s,v){$('#phase').textContent=s+'　'+Math.round(v*100)+'%';$('#bar span').style.width=v*100+'%'}
function ui(){
 for(const n of ['walk','fly'])act(n).classList.toggle('active',n==='fly'?fly:!fly);
 $('#sink').hidden=!fly;$('#dock').hidden=touring;$('#route').hidden=!touring;$('#pad').hidden=touring;$('#lift').hidden=touring;
 all('[data-qual]').forEach(b=>b.classList.toggle('active',+b.dataset.qual===quality));
 dirty=true;recast=true;locate()
}
const radar=$('#radar').getContext('2d'),mapImg=$('#mapImg');
mapImg.src=D.plan;mapImg.onload=()=>locate();
$('#old').src=D.before;$('#new').src=D.after;
$('#slide').oninput=e=>$('#split').style.setProperty('--pos',e.target.value+'%');
const XY=(u,v)=>[50+u/3.08,(340-v)/4.2];
function locate(){
 const [l,h]=XY(x,y);
 document.documentElement.style.setProperty('--angle',yaw+'rad');
 $('#here').style.left=clamp(l,1,99)+'%';$('#here').style.top=clamp(h,1,99)+'%';
 let best=1e6;
 places.forEach(([n,a,b,c],i)=>{if(dataPlaces[i][2]==='航拍')return;let d=hyp(x-a,y-b,(z-c)*1.6);if(d<best){best=d;nearest=i}});
 $('#where').textContent=fly&&z>27?'校园上空':best>44?'校园漫游':places[nearest][0];
 if(mapImg.complete&&mapImg.naturalWidth){
  radar.fillStyle='#809886';radar.fillRect(0,0,300,300);
  const k=fly?clamp(2-z/90,.23,1):1.24;
  radar.drawImage(mapImg,150-l*8.36*k,150-h*11.4*k,836*k,1140*k);
  radar.fillStyle='#10392f49';radar.fillRect(0,0,300,300);
  radar.beginPath();radar.arc(150,150,29,0,2*PI);radar.fillStyle='#086053';radar.fill();radar.strokeStyle='#fffe';radar.lineWidth=3;radar.stroke();
 }
}
function filter(){
 const q=$('#q').value.trim(),hit=i=>{let [id,n,g]=dataPlaces[i];return (!q||n.includes(q)||D.cams[id][0].includes(q))&&(zone==='全部'||zone===g)};
 $('#tabs').innerHTML=['全部','校道','教学','运动','生活','航拍'].map(t=>'<button data-tag="'+t+'" class="'+(zone===t?'active':'')+'">'+t+'</button>').join('');
 $('#list').innerHTML=dataPlaces.map(([id,n,t],i)=>hit(i)?'<button data-place="'+i+'" class="'+(i===nearest?'active':'')+'"><i>'+icon(t==='航拍'?'fly':'pin')+'</i>'+n+'<small>'+t+'</small>'+icon('go')+'</button>':'').join('')||'<p>没有匹配的地点，换个关键词试试。</p>';
 $('#list').scrollTop=0;
 const marks=[[1,9,-35],[2,-43,18],[0,-9,50],[6,-73,81],[5,-29,103],[9,17,118],[11,-17,170],[14,-82,172],[15,-52,207],[16,52,239],[19,-68,251],[25,16,66],[26,61,97],[28,38,1],[17,39,161]];
 $('#pins').innerHTML=marks.filter(([i])=>hit(i)).map(([i,u,v])=>{let [l,h]=XY(u,v);return '<button data-place="'+i+'" style="left:'+l+'%;top:'+h+'%" class="'+(i===nearest?'active':'')+'">'+places[i][0]+'</button>'}).join('')
}
$('#q').oninput=()=>{zone='全部';filter()};
let offset=0;
function pointAt(t){const j=clamp(t*24,0,2736),a=Math.floor(j),b=Math.min(2736,a+1);return D.route[a].map((v,i)=>v+(D.route[b][i]-v)*(j-a))}
function follow(seek=false){
 const t=sceneTime;[x,y,z]=pointAt(t);viewZ=z;
 const [ax,ay,az]=pointAt(t-.17),[bx,by,bz]=pointAt(t+.36);
 if(seek||hyp(bx-ax,by-ay)>.036){
  let angle=hyp(bx-ax,by-ay)>.036?Math.atan2(bx-ax,by-ay):t<6?.29:-1.54;
  let p=clamp(Math.atan2(bz-az,hyp(bx-ax,by-ay))*.68-.075,-.59,.38);
  if(seek){yaw=angle;pitch=p}else{yaw+=Math.atan2(sin(angle-yaw),cos(angle-yaw))*.18;pitch+=(p-pitch)*.19}
 }
 $('#segment').textContent=t<15?'励志楼 · 下课':t<37?'下楼':t<52?'穿过校道':t<58?'兰蕙广场':t<68?'两楼夹道':t<84?'四号门':t<103?'走向餐厅':'取餐窗口';
 $('#clock').textContent=Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0')+' / 1:54';$('#seek').value=t;dirty=true
}
function pause(p){paused=p;act('play').innerHTML=icon(p?'play':'pause')}
function leave(){
 if(!touring)return;
 touring=false;stopTour();fly=false;grounded=true;vx=vy=vz=0;
 const f=floorAt(x,y,z+.45);if(f>MIN_FLOOR+.05)z=viewZ=f;else fly=true;
 if(!fly&&blocked(x,y))fly=true;
 ui();announce(fly?'已接管 · 飞行模式':'已接管 · 步行模式')
}
function go(i){leave();place(i);recast=true;camera.zoom=1;resize()}
$('#seek').oninput=e=>{sceneTime=+e.target.value;follow(true);recast=true};
function clear(){stopTour();$('#pad div').style.transform='none';drag=null}
function panel(n){
 if(document.pointerLockElement)document.exitPointerLock();clear();if(n==='atlas'){$('#q').value='';zone='全部';filter();locate()}
 $('#'+n).showModal()
}
async function capture(){
 render(performance.now());
 cv.toBlob(b=>{if(!b)return;const a=document.createElement('a');a.download='衡阳八中_'+$('#where').textContent+'_'+Date.now()+'.png';a.href=URL.createObjectURL(b);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),8000);announce('已保存无界面画面')})
}
function command(n){
 if(!window.started)return;
 switch(n){
 case 'close':openPanel()?.close();break;
 case 'home':go(1);break;
 case 'atlas':case 'prefs':case 'compare':panel(n);break;
 case 'full':(document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()).catch(()=>announce('可按 F11 切换全屏'));break;
 case 'shot':capture();break;
 case 'walk':case 'fly':leave();if((n==='fly')!==fly)flight();break;
 case 'run':clear();sceneTime=0;rate=1;act('speed').textContent='1×';touring=true;pause(false);fly=false;vx=vy=vz=0;follow(true);ui();break;
 case 'play':pause(!paused);break;
 case 'speed':rate=rate===1?1.5:rate===1.5?2:rate===2?.5:1;act('speed').textContent=rate+'×';break;
 case 'leave':leave();break;
 case 'hide':$('#hud').hidden=!$('#hud').hidden;$('#show').hidden=!$('#hud').hidden;break;
 }
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');
 if(!b){if(e.target instanceof HTMLDialogElement){const r=e.target.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)e.target.close()}return}
 const d=b.dataset;
 if(d.act)command(d.act);
 if(d.place!=null){$('#atlas').close();go(+d.place)}
 if(d.tag){zone=d.tag;filter()}
 if(d.qual){quality=+d.qual;resize();setShadowQuality();ui()}
 b.blur()
});
$('#light').oninput=e=>{lightBias=+e.target.value;dirty=true};
$('#speed').oninput=e=>sensitivity=+e.target.value;
const keys={KeyM:'atlas',KeyP:'shot',KeyH:'hide',KeyR:'home'};
let drag=null;
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.altKey||e.metaKey||!window.started)return;
 const code=e.code;
 if(openPanel()){if(code==='KeyM'&&e.target.tagName!=='INPUT')command('close');if(code==='Enter'&&e.target.id==='q')$('#list button')?.click();return}
 if(code==='Space'||code.startsWith('Arrow'))e.preventDefault();
 if(e.repeat)return;
 if(code==='Escape'){if(touring)leave();if($('#hud').hidden)command('hide');return}
 if(keys[code]){command(keys[code]);return}
 if(touring&&code==='Space'){pause(!paused);return}
 if(touring&&/Key[WASDEFQ]|Arrow/.test(code))leave();
 if(code==='KeyF'){flight();return}
 if(code==='Space')jump();down.add(code);dirty=true;
});
window.addEventListener('keyup',e=>down.delete(e.code));window.addEventListener('blur',clear);
cv.onpointerdown=e=>{if(document.pointerLockElement)return;cv.setPointerCapture(e.pointerId);drag=[e.pointerId,e.clientX,e.clientY]};
cv.onlostpointercapture=()=>drag=null;
cv.ondblclick=()=>{if(!matchMedia('(pointer:coarse)').matches)try{cv.requestPointerLock()?.catch(()=>announce('可按住鼠标拖动环视'))}catch{}};
cv.oncontextmenu=e=>e.preventDefault();
function look(a,b){
 if(touring&&!paused)pause(true);
 yaw+=a*.0032*sensitivity;pitch=clamp(pitch-b*.0032*sensitivity,-1.54,1.54);dirty=true
}
cv.onpointermove=e=>{if(document.pointerLockElement||!drag||e.pointerId!==drag[0])return;
 const k=e.pointerType==='touch'?1.5:1;look((e.clientX-drag[1])*k,(e.clientY-drag[2])*k);drag=[e.pointerId,e.clientX,e.clientY]};
document.addEventListener('mousemove',e=>{if(document.pointerLockElement===cv)look(e.movementX,e.movementY)});
cv.onwheel=e=>{e.preventDefault();camera.zoom=clamp(camera.zoom*Math.exp(-e.deltaY*.0012),.75,2.4);camera.updateProjectionMatrix();dirty=true};
const pad=$('#pad');
function joy(e){
 if(!pad.hasPointerCapture(e.pointerId))return;const r=pad.getBoundingClientRect(),a=e.clientX-r.left-r.width/2,b=e.clientY-r.top-r.height/2,m=Math.max(32,hyp(a,b));
 stickX=a/m;stickY=-b/m;$('#pad div').style.transform='translate('+stickX*32+'px,'+(-stickY*32)+'px)';dirty=true
}
pad.onpointerdown=e=>{pad.setPointerCapture(e.pointerId);joy(e)};pad.onpointermove=joy;
pad.onlostpointercapture=()=>{stickX=stickY=0;$('#pad div').style.transform='none'};
for(const b of [$('#rise'),$('#sink')]){
 const up=b.id==='rise';b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);if(up){if(!fly)jump();virtualUp=true}else virtualDown=true;dirty=true};
 b.onlostpointercapture=()=>{if(up)virtualUp=false;else virtualDown=false}
}
let last=0,lastMap=0;
function tick(now){
 const dt=clamp((now-last)/1000,0,.098);last=now;
 if(!openPanel()){
  if(touring&&!paused){sceneTime=Math.min(114,sceneTime+dt*rate);follow();if(sceneTime>=114)leave()}
  else if(!touring&&(dirty||down.size||stickX||stickY||virtualUp||virtualDown||(!fly&&!grounded)||hyp(vx,vy,vz)>.025||Math.abs(viewZ-z)>.002)){
   let left=dt;while(left>.000001){let d=Math.min(left,1/60);step(d);left-=d}dirty=true
  }
  if(dirty){render(now);dirty=false;if(now-lastMap>66){locate();lastMap=now}}
 }requestAnimationFrame(tick)
}
addEventListener('resize',()=>{resize();dirty=true});cv.addEventListener('webglcontextlost',e=>{e.preventDefault();$('#load').hidden=false;$('#load').style.opacity=1;$('#phase').textContent='显卡连接中断，请刷新页面。'});
(async()=>{
 try{
  setStatus('准备三维校园',.06);await nextFrame();await initAll();grid();setStatus('定位校道和楼层',.86);await nextFrame();settle();go(0);
  setStatus('计算第一束日光',.96);await nextFrame();render(performance.now());locate();
  window.started=true;muted=false;setStatus('漫游已就绪',1);await nextFrame();
  $('#load').style.opacity=0;setTimeout(()=>$('#load').hidden=true,650);setTimeout(()=>$('#hint').style.opacity=0,12000);requestAnimationFrame(tick)
 }catch(e){console.error(e);$('#phase').textContent='打开失败。请在电脑端新版 Edge 或 Chrome 开启硬件加速后重试。'+(e.message||'')}
})();
