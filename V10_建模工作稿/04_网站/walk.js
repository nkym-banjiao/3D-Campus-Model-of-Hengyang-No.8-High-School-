// ============ motion, collision, places ============
let x=0,y=0,z=0,yaw=0,pitch=-.08,vz=0,vx=0,vy=0,viewZ=0,grounded=false,fly=false,third=false,facing=0,stride=0,pace=0,age=0;
const down=new Set(),regions=new Map();
const key2=(a,b)=>((a+512)<<12)+(b+512);
const MIN_FLOOR=-4.1;
function grid(){
 for(const o of objs){
  if(o.fl&30)continue; // doors & interiors not colliding
  for(let a=Math.floor((o.cx-o.dx-.5)/5);a<=Math.floor((o.cx+o.dx+.5)/5);a++)for(let b=Math.floor((o.cy-o.dy-.5)/5);b<=Math.floor((o.cy+o.dy+.5)/5);b++){
   const k=key2(a,b);if(!regions.has(k))regions.set(k,[]);regions.get(k).push(o);
  }
 }
}
function buildCollider(g,o){
 const tree=g.cls===2;
 g.cells=new Map();
 for(const ch of g.chunks){
  chunkCollisionData(ch);
  const v=ch.pos,ix=ch.ix,at=ch.attr;
  for(let i=0;i<ix.length;i+=3){
   const material=at[ix[i]]&0x7fff;
   if(!MCOLL[material])continue;
   const a=ix[i]*3,b=ix[i+1]*3,c=ix[i+2]*3;
   let ax=v[a],ay=v[a+1],az=v[a+2];const bx=v[b],by=v[b+1],bz=v[b+2],cx=v[c],cy=v[c+1],cz=v[c+2];
   const l=Math.min(az,bz,cz),h=Math.max(az,bz,cz);
   if(tree&&l>2.4)continue;
   let ux=bx-ax,uy=by-ay,uz=bz-az;const wx=cx-ax,wy=cy-ay,wz=cz-az;
   const nx=uy*wz-uz*wy,ny=uz*wx-ux*wz,nz=ux*wy-uy*wx;
   const level=nz*nz>.57*(nx*nx+ny*ny);
   if(level?Math.abs(nz)<.003:h-l<.057||nx*nx+ny*ny<.00006)continue;
   const minx=Math.min(ax,bx,cx),miny=Math.min(ay,by,cy),maxx=Math.max(ax,bx,cx),maxy=Math.max(ay,by,cy);
   let dat;
   if(level)dat=[0,minx,miny,maxx,maxy,l,h,ax,ay,az,ux,uy,uz,wx,wy,wz,1/nz];
   else{
    let ab=ux*ux+uy*uy,ac=wx*wx+wy*wy,bc=(bx-cx)**2+(by-cy)**2;
    if(ac>ab&&ac>=bc){ux=wx;uy=wy;ab=ac}
    else if(bc>ab){ax=bx;ay=by;ux=cx-bx;uy=cy-by;ab=bc}
    if(ab<.0001)continue;
    dat=[1,minx,miny,maxx,maxy,l,h,ax,ay,ux,uy,1/ab];
   }
   for(let u=Math.floor((minx-.53)/2);u<=Math.floor((maxx+.53)/2);u++)for(let w=Math.floor((miny-.53)/2);w<=Math.floor((maxy+.53)/2);w++){
    const k=key2(u,w);if(!g.cells.has(k))g.cells.set(k,[]);g.cells.get(k).push(dat);
   }
  }
 }
}
function sample(px,py,bottom,top,r,mode){
 let high=MIN_FLOOR;
 const os=regions.get(key2(Math.floor(px/5),Math.floor(py/5)));if(!os)return mode?false:high;
 for(const o of os){
  if(Math.abs(px-o.cx)>o.dx+r||Math.abs(py-o.cy)>o.dy+r||o.cz-o.dz>top||o.cz+o.dz<bottom)continue;
  if(o.tree>=0&&mode===0)continue;
  const g=o.g;if(!g.cells)buildCollider(g,o);
  const ax=px-o.tx,ay=py-o.ty,det=o.m00*o.m11-o.m01*o.m10;
  const u=(o.m11*ax-o.m01*ay)/det,w=(-o.m10*ax+o.m00*ay)/det;
  const list=g.cells.get(key2(Math.floor(u/2),Math.floor(w/2)));if(!list)continue;
  const min=(bottom-o.z0)/o.sz,max=(top-o.z0)/o.sz,rad=r/Math.sqrt(Math.abs(det));
  for(const q of list){
   if(q[6]<min||q[5]>max||u+rad<q[1]||u-rad>q[3]||w+rad<q[2]||w-rad>q[4])continue;
   const s=u-q[7],t=w-q[8];
   if(q[0]){
    if(!mode)continue;
    const k=clamp((s*q[9]+t*q[10])*q[11],0,1);
    if((s-k*q[9])**2+(t-k*q[10])**2<rad*rad)return true;
   }else{
    const a=(s*q[14]-t*q[13])*q[16],b=(t*q[10]-s*q[11])*q[16];
    if(a<-.00001||b<-.00001||a+b>1.00001)continue;
    const height=q[9]+a*q[12]+b*q[15];if(height<min||height>max)continue;
    if(mode)return true;
    high=Math.max(high,height*o.sz+o.z0);
   }
  }
 }
 return mode?false:high;
}
function floorAt(px,py,level){return sample(px,py,-6,level,0,0)}
function blocked(u,w){return sample(u,w,z+.342,z+1.69,.192,1)}
let cameraDistance=3.9,boom=3.9,armMoving=false;
function followArm(f){
 let arm=cameraDistance;
 for(let t=.34;t<cameraDistance+.05;t+=.21){
  const u=x-f[0]*t,w=y-f[1]*t,h=viewZ+1.45-f[2]*t;
  if(sample(u,w,h-.12,h+.12,.12,1)){arm=Math.max(0,t-.25);break}
 }
 boom=Math.min(arm,boom+.16);if(boom<arm)armMoving=true;return boom;
}
function place(i){
 stopTour();photoCam=null;
 const p=places[i];x=p[1];y=p[2];z=p[3];yaw=p[4]*PI/180;pitch=p[5]*PI/180;
 third=p[6]==='第三人称';fly=p[6]==='飞行';
 if(!fly)z=floorAt(x,y,z+.58);
 viewZ=z;facing=yaw;grounded=!fly;vx=vy=vz=pace=0;boom=cameraDistance;
 if(typeof ui==='function')ui();if(typeof announce==='function')announce(p[0]);
}
function flight(){
 photoCam=null;
 fly=!fly;vx=vy=vz=0;grounded=false;
 if(!fly){
  let floor=floorAt(x,y,z+.36);
  if(floor<MIN_FLOOR+.05||sample(x,y,floor+.34,floor+1.71,.191,1)){
   let ok=false;
   for(let j=0;j<40&&!ok;j++){
    const u=x+cos(j*2.4)*(.28+.102*j),v=y+sin(j*2.4)*(.28+.102*j),h=floorAt(u,v,z+.4);
    if(!sample(u,v,h+.35,h+1.71,.192,1)&&h>=MIN_FLOOR+.05){x=u;y=v;floor=h;ok=true}
   }
   if(!ok){fly=true;announce('请移到开阔处再降落');return}
  }
  z=viewZ=floor;grounded=true;
 }
 ui();announce(fly?'自由飞行 · E 上升 / Q 下降':'已落地');
}
function jump(){if(grounded&&!fly){grounded=false;vz=5.58}}
let stickX=0,stickY=0,virtualUp=false,virtualDown=false;
function step(dt){
 const pressed=k=>down.has(k)?1:0;
 let sx=pressed('KeyD')-pressed('KeyA')+stickX,sy=pressed('KeyW')-pressed('KeyS')+stickY;
 const run=pressed('ShiftLeft')||pressed('ShiftRight'),speed=fly?(run?38:12.6):(run?7.45:3.68);
 const m=Math.max(1,hyp(sx,sy));sx/=m;sy/=m;
 yaw+=(pressed('ArrowRight')-pressed('ArrowLeft'))*dt*1.93;pitch=clamp(pitch+(pressed('ArrowUp')-pressed('ArrowDown'))*dt*1.42,-1.53,1.53);
 const dx=cos(yaw)*sx+sin(yaw)*sy*(fly?cos(pitch):1),dy=-sin(yaw)*sx+cos(yaw)*sy*(fly?cos(pitch):1);
 const factor=1-Math.exp(-dt*(sy||sx?16:23));
 vx+=(dx*speed-vx)*factor;vy+=(dy*speed-vy)*factor;
 if(fly){
  x+=vx*dt;y+=vy*dt;z+=dt*speed*(sin(pitch)*sy+Math.min(1,pressed('KeyE')+pressed('Space')+Number(virtualUp))-Math.min(1,pressed('KeyQ')+pressed('ControlLeft')+Number(virtualDown)));
  z=clamp(z,-1.62,360);viewZ=z;
 }else{
  if(hyp(vx,vy)>.035){
   const ox=x,oy=y;
   const tx=x+vx*dt,ty=y+vy*dt;
   if(!blocked(tx,ty)){x=tx;y=ty}
   else{if(!blocked(tx,y))x=tx;if(!blocked(x,ty))y=ty;}
   const len=hyp(x-ox,y-oy);
   if(len>.00001)facing+=Math.atan2(sin(Math.atan2(vx,vy)-facing),cos(Math.atan2(vx,vy)-facing))*(1-Math.exp(-17*dt));
   stride+=len*(run?2.13:2.97);
   pace+=(Math.min(1,len/(dt*3.1))-pace)*factor;
  }else pace*=1-factor;
  const floor=floorAt(x,y,z+.341);if(floor<=MIN_FLOOR+.01&&z<MIN_FLOOR+.03){fly=true;z=viewZ=3;vz=0;ui();announce("已切换飞行，可按 R 回校门");return;}
  if(vz>0&&sample(x,y,z+1.69,z+1.69+vz*dt,.07,1))vz=0;
  if(floor>=z-.335&&vz<=0&&grounded){z=floor;vz=0}
  else{vz=Math.max(-23,vz-16.3*dt);z+=vz*dt;grounded=false;if(z<=floor){z=floor;vz=0;grounded=true}}
  viewZ+=(z-viewZ)*(1-Math.exp(-dt*24));
 }
 x=clamp(x,fly?-197:-150,fly?215:180);y=clamp(y,fly?-208:-76,fly?390:340);
}
// [name,x,y,z,yaw°,pitch°,mode]
function atMarker(id,label,mode='第一人称'){
 const [n,a,b,c,yw,pt]=D.cams[id];return [label||n,a,b,c-1.62,yw*180/PI,pt*180/PI,mode];
}
const dataPlaces=[
 [2885,'图书馆前','校道'],[1,'校门','校道'],[2882,'二号门','校道'],[30,'圆池花园','校道'],[31,'兰蕙广场','校道'],[22,'办公楼','校道'],[15,'科技楼','校道'],[92,'两楼夹道','校道'],[2896,'四号门','校道'],
 [33,'励志楼','教学'],[2895,'第一多媒体教室','教学'],[43,'明德楼','教学'],[45,'三楼走廊','教学'],[26,'明德楼教室','教学'],[44,'笃行楼','教学'],[91,'睿学楼','教学'],
 [2878,'田径场','运动'],[2869,'孔子像桥洞','运动'],[2881,'操场边五级台阶','运动'],[67,'体育馆大楼梯','运动'],[2851,'风雨跑道','运动'],[2906,'体育馆琴房走廊','运动'],[2862,'礼堂排球场','运动'],[2858,'高层看台','运动'],[2860,'乒乓球室','运动'],
 [61,'男生一栋','生活'],[2898,'男生二栋角门','生活'],[87,'小卖部','生活'],[96,'学生餐厅','生活'],[95,'取餐窗口','生活'],[2902,'食堂小卖部入口','生活'],[2910,'食堂方正厅堂','生活'],[2901,'高三食堂大楼梯','生活'],[2903,'高二食堂','生活'],[2904,'高一食堂','生活'],[2912,'明德第一多媒体广场','教学'],[2914,'明德东路与石栏','教学'],[2915,'睿学后路与体育馆','运动'],[2905,'体育馆礼堂大门','运动'],[2908,'体育馆A梯上三楼','运动'],[2911,'体育馆B梯上三楼','运动'],[2919,'明德楼北端半圆台','航拍'],[2920,'四层教学楼中庭','航拍'],[2921,'三鹰楼六层与科技楼','航拍'],
 [6,'全校鸟瞰','航拍'],[8,'荷塘上空','航拍'],[19,'双亭与办公楼','航拍'],[35,'教学楼群','航拍']
];
const places=dataPlaces.map(([id,n,t])=>atMarker(id,n,t==='航拍'?'飞行':'第一人称'));
places[1]=['校门',12.2,-54.4,2.86,-10.6,7.5,'第一人称'];
let photoCam=null;
function stopTour(){down.clear();stickX=stickY=0;virtualUp=virtualDown=false}
function isClear(i){
 const p=places[i], [n,u,w,h]=p, z0=floorAt(u,w,h+.58);
 return [n,+z0.toFixed(2),sample(u,w,z0+.343,z0+1.66,.193,1),+(h-z0).toFixed(2)]
}
function settle(){
 // Find an open point around the authored eye if a camera sits on a tread or behind a desk.
 for(const p of places){
  if(p[6]==='飞行')continue;
  const [name,u,w,h]=p;let best=null;
  for(let j=0;j<320;j++){
   const a=j*2.39996,r=.132*Math.sqrt(j);
   const cx=u+cos(a)*r,cy=w+sin(a)*r,f=floorAt(cx,cy,h+.55);
   if(f<MIN_FLOOR+.05||Math.abs(f-h)>1.75||sample(cx,cy,f+.34,f+1.71,.211,1))continue;
   const cost=r+Math.abs(f-h)*1.75;
   if(!best||cost<best[0])best=[cost,cx,cy,f];
   if(cost<.18||r>best[0])break
  }
  if(best){p[1]=best[1];p[2]=best[2];p[3]=best[3]}
 }
}

