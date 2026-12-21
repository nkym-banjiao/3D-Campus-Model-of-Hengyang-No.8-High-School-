const fs=require('fs'),path=require('path'),vm=require('vm'),zlib=require('zlib');
const w=path.resolve(__dirname,'../04_网站');
const load=n=>fs.readFileSync(path.resolve(w,n),'utf8');
const env={THREE:require(path.join(w,'lib/three.min.js')),window:{__META__:JSON.parse(load('meta_core.json'))},location:{search:''},document:{querySelector(){return null}},console,geoIn:zlib.gunzipSync(fs.readFileSync(path.join(w,'data.gz')))};
vm.runInNewContext(load('render.js')+'\n'+load('walk.js')+`
function ui(){}function announce(){}getMaterial=()=>null;
buildGeometries(geoIn);buildObjects();grid();settle();
console.log('points',places.map((p,i)=>isClear(i)));
const move=(a,b,h,az,n)=>{x=a;y=b;z=viewZ=h;fly=false;grounded=true;vx=vy=vz=0;yaw=az;down.add('KeyW');for(let i=0;i<n;i++)step(1/60);down.clear();return [x,y,z,fly]};
console.log('gate, steps A both ways, library incline, back steps, bridge', [move(-31.56,15.47,.024,-.4512,205),move(-32,231.583,.031,-PI/2,112),move(-38,231.583,-.75,PI/2,104),move(-34,42,.24,0,254),move(-44.81,221.3,.005,0,82),move(11.56,138.2,.194,0,160)]);
for(let j of [2,12,13,16,19,21,24,28])console.log(places[j]);
for(let i=0;i<places.length;i++){place(i);if(z<-4||!isFinite(z))console.log('invalid',i)}
console.log('doors',objs.filter(o=>o.fl&4&&Math.abs(o.z0-8.3)<1.9&&o.cx>-29&&o.cx<-16&&o.cy>178&&o.cy<198).map(o=>[o.tx,o.ty,o.z0,o.m00,o.m01]))
for(let w=182;w<193;w+=.2){let result=move(-28.45,w,8.35,PI/2,76);if(result[0]>-24.65){console.log('entry through classroom',w,result);break}}
console.log('mats',D.palette.length,Object.keys(D.surfaces).length,'unique',D.geo.reduce((n,g)=>n+g.counts[3],0),'all',objs.reduce((n,o)=>n+o.g.counts[3],0));
`,env);

