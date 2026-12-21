// Offline logic and bundle test. Uses Three.js for scene assembly. Skips the GPU, rasterizer and DOM layout.
const path=require('path'),fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('node:assert/strict');
const html=fs.readFileSync(path.resolve(__dirname,'../../衡阳八中_V8_2_校园漫游.html'),'utf8');
let [lib,meta,src]=html.split('<script>').slice(1).map(s=>s.split('</script>')[0]);
const D=JSON.parse(meta.slice(16).trim().replace(/;$/,''));
const file=path.resolve(__dirname,'../04_网站');
if(fs.existsSync(file+'/data.gz'))assert(Buffer.from(D.geoB64,'base64').equals(fs.readFileSync(file+'/data.gz')));
const raw=zlib.gunzipSync(Buffer.from(D.geoB64,'base64'));
assert(raw.length>100000000);
for(const [n,str] of Object.entries(D.img)){
 const data=Buffer.from(str.split(',')[1],'base64');
 assert(data.length>30&&[137,255].includes(data[0]),n);
}
console.log('bundle',raw.length,Object.keys(D.img).length,D.route.length);
const prefix=html.split('<script>')[0],tags=new Map(), listeners={};
function el(s){if(!tags.has(s))tags.set(s,{style:{setProperty(){}},dataset:{},addEventListener(){},setAttribute(){},removeAttribute(){},appendChild(){},getContext:()=>new Proxy({},{get:()=>()=>{}}),value:'',classList:{toggle(){},add(){},remove(){}},blur(){},showModal(){this.open=true},close(){this.open=false}});return tags.get(s)}
const document={documentElement:el('root'),querySelectorAll:()=>[],querySelector(s){if(s=='dialog[open]')return null;
 if(!s.includes(' ')&&s.startsWith('#'))assert(prefix.includes('id="'+s.slice(1)+'"'),s);if(s.startsWith('[data-act='))assert(prefix.includes(s.slice(1,-1)),s);return el(s)},addEventListener:(k,fn)=>listeners[k]=fn};
let E={console,assert,performance,TextDecoder,TextEncoder,atob,Uint8Array,Blob,Response,DecompressionStream,ArrayBuffer,DataView,innerWidth:1280,innerHeight:720,navigator:{hardwareConcurrency:10},matchMedia:()=>({matches:false}),setTimeout:()=>0,clearTimeout(){},addEventListener:(k,fn)=>listeners[k]=fn,requestAnimationFrame:fn=>{if(fn.name!=='tick')queueMicrotask(fn)},location:{search:''},document,__META__:D};
E.window=E;vm.createContext(E);vm.runInContext(lib,E);
const T=E.THREE;
T.WebGLRenderer=class{capabilities={maxTextureSize:8192,getMaxAnisotropy:()=>8};shadowMap={};info={render:{}};setPixelRatio(){}setSize(){}render(){}};
T.TextureLoader.prototype.loadAsync=async url=>{assert(url);return new T.Texture()};
T.PMREMGenerator=class{fromEquirectangular(){return {texture:new T.Texture()}}dispose(){}};
(async()=>{await vm.runInContext(src,E);assert(E.started,'init did not complete');vm.runInContext(`
console.log('initialized',objs.length,geo.length,cache.size,places.length);
assert(places.length===34);assert(dataPlaces.length===34);
for(const [id,m]of cache){if(m.map){let h={uniforms:{},vertexShader:THREE.ShaderLib.standard.vertexShader,fragmentShader:THREE.ShaderLib.standard.fragmentShader};m.onBeforeCompile(h);assert(!h.vertexShader.includes('undefined'));}}
for(let i=0;i<34;i++){go(i);render(0);assert(Number.isFinite(z)&&z>-4);if(!fly)assert(!blocked(x,y),places[i][0])}
go(0);filter();assert($('#list').innerHTML.includes('明德楼'));$('#q').value='乒乓';filter();assert($('#list').innerHTML.includes('乒乓球室'));
command('fly');assert(fly);command('walk');assert(!fly);
command('run');assert(touring);for(let t=0;t<114;t+=.25){sceneTime=t;follow();assert(Number.isFinite(yaw+x+y+pitch+z))}pause(true);leave();assert(!touring);
console.log('PASS geometry, authored locations, search, walking, flight, route, takeover');
`,E)})().catch(e=>{console.error(e.message,e.stack.slice(-680));process.exitCode=1})


