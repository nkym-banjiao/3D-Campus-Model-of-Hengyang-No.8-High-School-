(()=>{const {
	DataTextureLoader,
	DataUtils,
	FloatType,
	HalfFloatType,
	LinearFilter,
	LinearSRGBColorSpace
}=THREE;

// https://github.com/mrdoob/three.js/issues/5552
// http://en.wikipedia.org/wiki/RGBE_image_format

class RGBELoader extends DataTextureLoader {

	constructor( manager ) {

		super( manager );

		this.type = HalfFloatType;

	}

	// adapted from http://www.graphics.cornell.edu/~bjw/rgbe.html

	parse( buffer ) {

		const
			/* default error routine.  change this to change error handling */
			rgbe_read_error = 1,
			rgbe_write_error = 2,
			rgbe_format_error = 3,
			rgbe_memory_error = 4,
			rgbe_error = function ( rgbe_error_code, msg ) {

				switch ( rgbe_error_code ) {

					case rgbe_read_error: throw new Error( 'THREE.RGBELoader: Read Error: ' + ( msg || '' ) );
					case rgbe_write_error: throw new Error( 'THREE.RGBELoader: Write Error: ' + ( msg || '' ) );
					case rgbe_format_error: throw new Error( 'THREE.RGBELoader: Bad File Format: ' + ( msg || '' ) );
					default:
					case rgbe_memory_error: throw new Error( 'THREE.RGBELoader: Memory Error: ' + ( msg || '' ) );

				}

			},

			/* offsets to red, green, and blue components in a data (float) pixel */
			//RGBE_DATA_RED = 0,
			//RGBE_DATA_GREEN = 1,
			//RGBE_DATA_BLUE = 2,

			/* number of floats per pixel, use 4 since stored in rgba image format */
			//RGBE_DATA_SIZE = 4,

			/* flags indicating which fields in an rgbe_header_info are valid */
			RGBE_VALID_PROGRAMTYPE = 1,
			RGBE_VALID_FORMAT = 2,
			RGBE_VALID_DIMENSIONS = 4,

			NEWLINE = '\n',

			fgets = function ( buffer, lineLimit, consume ) {

				const chunkSize = 128;

				lineLimit = ! lineLimit ? 1024 : lineLimit;
				let p = buffer.pos,
					i = - 1, len = 0, s = '',
					chunk = String.fromCharCode.apply( null, new Uint16Array( buffer.subarray( p, p + chunkSize ) ) );

				while ( ( 0 > ( i = chunk.indexOf( NEWLINE ) ) ) && ( len < lineLimit ) && ( p < buffer.byteLength ) ) {

					s += chunk; len += chunk.length;
					p += chunkSize;
					chunk += String.fromCharCode.apply( null, new Uint16Array( buffer.subarray( p, p + chunkSize ) ) );

				}

				if ( - 1 < i ) {

					/*for (i=l-1; i>=0; i--) {
						byteCode = m.charCodeAt(i);
						if (byteCode > 0x7f && byteCode <= 0x7ff) byteLen++;
						else if (byteCode > 0x7ff && byteCode <= 0xffff) byteLen += 2;
						if (byteCode >= 0xDC00 && byteCode <= 0xDFFF) i--; //trail surrogate
					}*/
					if ( false !== consume ) buffer.pos += len + i + 1;
					return s + chunk.slice( 0, i );

				}

				return false;

			},

			/* minimal header reading.  modify if you want to parse more information */
			RGBE_ReadHeader = function ( buffer ) {


				// regexes to parse header info fields
				const magic_token_re = /^#\?(\S+)/,
					gamma_re = /^\s*GAMMA\s*=\s*(\d+(\.\d+)?)\s*$/,
					exposure_re = /^\s*EXPOSURE\s*=\s*(\d+(\.\d+)?)\s*$/,
					format_re = /^\s*FORMAT=(\S+)\s*$/,
					dimensions_re = /^\s*\-Y\s+(\d+)\s+\+X\s+(\d+)\s*$/,

					// RGBE format header struct
					header = {

						valid: 0, /* indicate which fields are valid */

						string: '', /* the actual header string */

						comments: '', /* comments found in header */

						programtype: 'RGBE', /* listed at beginning of file to identify it after "#?". defaults to "RGBE" */

						format: '', /* RGBE format, default 32-bit_rle_rgbe */

						gamma: 1.0, /* image has already been gamma corrected with given gamma. defaults to 1.0 (no correction) */

						exposure: 1.0, /* a value of 1.0 in an image corresponds to <exposure> watts/steradian/m^2. defaults to 1.0 */

						width: 0, height: 0 /* image dimensions, width/height */

					};

				let line, match;

				if ( buffer.pos >= buffer.byteLength || ! ( line = fgets( buffer ) ) ) {

					rgbe_error( rgbe_read_error, 'no header found' );

				}

				/* if you want to require the magic token then uncomment the next line */
				if ( ! ( match = line.match( magic_token_re ) ) ) {

					rgbe_error( rgbe_format_error, 'bad initial token' );

				}

				header.valid |= RGBE_VALID_PROGRAMTYPE;
				header.programtype = match[ 1 ];
				header.string += line + '\n';

				while ( true ) {

					line = fgets( buffer );
					if ( false === line ) break;
					header.string += line + '\n';

					if ( '#' === line.charAt( 0 ) ) {

						header.comments += line + '\n';
						continue; // comment line

					}

					if ( match = line.match( gamma_re ) ) {

						header.gamma = parseFloat( match[ 1 ] );

					}

					if ( match = line.match( exposure_re ) ) {

						header.exposure = parseFloat( match[ 1 ] );

					}

					if ( match = line.match( format_re ) ) {

						header.valid |= RGBE_VALID_FORMAT;
						header.format = match[ 1 ];//'32-bit_rle_rgbe';

					}

					if ( match = line.match( dimensions_re ) ) {

						header.valid |= RGBE_VALID_DIMENSIONS;
						header.height = parseInt( match[ 1 ], 10 );
						header.width = parseInt( match[ 2 ], 10 );

					}

					if ( ( header.valid & RGBE_VALID_FORMAT ) && ( header.valid & RGBE_VALID_DIMENSIONS ) ) break;

				}

				if ( ! ( header.valid & RGBE_VALID_FORMAT ) ) {

					rgbe_error( rgbe_format_error, 'missing format specifier' );

				}

				if ( ! ( header.valid & RGBE_VALID_DIMENSIONS ) ) {

					rgbe_error( rgbe_format_error, 'missing image size specifier' );

				}

				return header;

			},

			RGBE_ReadPixels_RLE = function ( buffer, w, h ) {

				const scanline_width = w;

				if (
					// run length encoding is not allowed so read flat
					( ( scanline_width < 8 ) || ( scanline_width > 0x7fff ) ) ||
					// this file is not run length encoded
					( ( 2 !== buffer[ 0 ] ) || ( 2 !== buffer[ 1 ] ) || ( buffer[ 2 ] & 0x80 ) )
				) {

					// return the flat buffer
					return new Uint8Array( buffer );

				}

				if ( scanline_width !== ( ( buffer[ 2 ] << 8 ) | buffer[ 3 ] ) ) {

					rgbe_error( rgbe_format_error, 'wrong scanline width' );

				}

				const data_rgba = new Uint8Array( 4 * w * h );

				if ( ! data_rgba.length ) {

					rgbe_error( rgbe_memory_error, 'unable to allocate buffer space' );

				}

				let offset = 0, pos = 0;

				const ptr_end = 4 * scanline_width;
				const rgbeStart = new Uint8Array( 4 );
				const scanline_buffer = new Uint8Array( ptr_end );
				let num_scanlines = h;

				// read in each successive scanline
				while ( ( num_scanlines > 0 ) && ( pos < buffer.byteLength ) ) {

					if ( pos + 4 > buffer.byteLength ) {

						rgbe_error( rgbe_read_error );

					}

					rgbeStart[ 0 ] = buffer[ pos ++ ];
					rgbeStart[ 1 ] = buffer[ pos ++ ];
					rgbeStart[ 2 ] = buffer[ pos ++ ];
					rgbeStart[ 3 ] = buffer[ pos ++ ];

					if ( ( 2 != rgbeStart[ 0 ] ) || ( 2 != rgbeStart[ 1 ] ) || ( ( ( rgbeStart[ 2 ] << 8 ) | rgbeStart[ 3 ] ) != scanline_width ) ) {

						rgbe_error( rgbe_format_error, 'bad rgbe scanline format' );

					}

					// read each of the four channels for the scanline into the buffer
					// first red, then green, then blue, then exponent
					let ptr = 0, count;

					while ( ( ptr < ptr_end ) && ( pos < buffer.byteLength ) ) {

						count = buffer[ pos ++ ];
						const isEncodedRun = count > 128;
						if ( isEncodedRun ) count -= 128;

						if ( ( 0 === count ) || ( ptr + count > ptr_end ) ) {

							rgbe_error( rgbe_format_error, 'bad scanline data' );

						}

						if ( isEncodedRun ) {

							// a (encoded) run of the same value
							const byteValue = buffer[ pos ++ ];
							for ( let i = 0; i < count; i ++ ) {

								scanline_buffer[ ptr ++ ] = byteValue;

							}
							//ptr += count;

						} else {

							// a literal-run
							scanline_buffer.set( buffer.subarray( pos, pos + count ), ptr );
							ptr += count; pos += count;

						}

					}


					// now convert data from buffer into rgba
					// first red, then green, then blue, then exponent (alpha)
					const l = scanline_width; //scanline_buffer.byteLength;
					for ( let i = 0; i < l; i ++ ) {

						let off = 0;
						data_rgba[ offset ] = scanline_buffer[ i + off ];
						off += scanline_width; //1;
						data_rgba[ offset + 1 ] = scanline_buffer[ i + off ];
						off += scanline_width; //1;
						data_rgba[ offset + 2 ] = scanline_buffer[ i + off ];
						off += scanline_width; //1;
						data_rgba[ offset + 3 ] = scanline_buffer[ i + off ];
						offset += 4;

					}

					num_scanlines --;

				}

				return data_rgba;

			};

		const RGBEByteToRGBFloat = function ( sourceArray, sourceOffset, destArray, destOffset ) {

			const e = sourceArray[ sourceOffset + 3 ];
			const scale = Math.pow( 2.0, e - 128.0 ) / 255.0;

			destArray[ destOffset + 0 ] = sourceArray[ sourceOffset + 0 ] * scale;
			destArray[ destOffset + 1 ] = sourceArray[ sourceOffset + 1 ] * scale;
			destArray[ destOffset + 2 ] = sourceArray[ sourceOffset + 2 ] * scale;
			destArray[ destOffset + 3 ] = 1;

		};

		const RGBEByteToRGBHalf = function ( sourceArray, sourceOffset, destArray, destOffset ) {

			const e = sourceArray[ sourceOffset + 3 ];
			const scale = Math.pow( 2.0, e - 128.0 ) / 255.0;

			// clamping to 65504, the maximum representable value in float16
			destArray[ destOffset + 0 ] = DataUtils.toHalfFloat( Math.min( sourceArray[ sourceOffset + 0 ] * scale, 65504 ) );
			destArray[ destOffset + 1 ] = DataUtils.toHalfFloat( Math.min( sourceArray[ sourceOffset + 1 ] * scale, 65504 ) );
			destArray[ destOffset + 2 ] = DataUtils.toHalfFloat( Math.min( sourceArray[ sourceOffset + 2 ] * scale, 65504 ) );
			destArray[ destOffset + 3 ] = DataUtils.toHalfFloat( 1 );

		};

		const byteArray = new Uint8Array( buffer );
		byteArray.pos = 0;
		const rgbe_header_info = RGBE_ReadHeader( byteArray );

		const w = rgbe_header_info.width,
			h = rgbe_header_info.height,
			image_rgba_data = RGBE_ReadPixels_RLE( byteArray.subarray( byteArray.pos ), w, h );


		let data, type;
		let numElements;

		switch ( this.type ) {

			case FloatType:

				numElements = image_rgba_data.length / 4;
				const floatArray = new Float32Array( numElements * 4 );

				for ( let j = 0; j < numElements; j ++ ) {

					RGBEByteToRGBFloat( image_rgba_data, j * 4, floatArray, j * 4 );

				}

				data = floatArray;
				type = FloatType;
				break;

			case HalfFloatType:

				numElements = image_rgba_data.length / 4;
				const halfArray = new Uint16Array( numElements * 4 );

				for ( let j = 0; j < numElements; j ++ ) {

					RGBEByteToRGBHalf( image_rgba_data, j * 4, halfArray, j * 4 );

				}

				data = halfArray;
				type = HalfFloatType;
				break;

			default:

				throw new Error( 'THREE.RGBELoader: Unsupported type: ' + this.type );
				break;

		}

		return {
			width: w, height: h,
			data: data,
			header: rgbe_header_info.string,
			gamma: rgbe_header_info.gamma,
			exposure: rgbe_header_info.exposure,
			type: type
		};

	}

	setDataType( value ) {

		this.type = value;
		return this;

	}

	load( url, onLoad, onProgress, onError ) {

		function onLoadCallback( texture, texData ) {

			switch ( texture.type ) {

				case FloatType:
				case HalfFloatType:

					texture.colorSpace = LinearSRGBColorSpace;
					texture.minFilter = LinearFilter;
					texture.magFilter = LinearFilter;
					texture.generateMipmaps = false;
					texture.flipY = true;

					break;

			}

			if ( onLoad ) onLoad( texture, texData );

		}

		return super.load( url, onLoadCallback, onProgress, onError );

	}

}

window.RGBELoader=RGBELoader;})();

window.startCampus=async function(dataSet,mode,report){
const $=s=>document.querySelector(s),cv=$('#view');
const PI=Math.PI,sin=Math.sin,cos=Math.cos,clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),hyp=Math.hypot,sqrt=Math.sqrt;
const D=dataSet;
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
 const bytes=D.geoPacked;D.geoPacked=null;
 let raw;
 if(typeof DecompressionStream!=='undefined'){raw=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
 else throw Error('浏览器不支持离线解压，请改用新版 Edge 或 Chrome。');
 const data=new Uint8Array(raw);
 buildGeometries(data);
 buildObjects();
 buildInstances();
 
 ready3=true;
}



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


const icons={
 x:'M6 6l12 12M18 6L6 18',pin:'M12 22S4.5 15 4.5 9.5a7.5 7.5 0 1 1 15 0C19.5 15 12 22 12 22M15 9.5a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 map:'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16',
 camera:'M3 6h4l2-3h6l2 3h4v14H3zM16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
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
function setStatus(s,v){report(s,.79+.21*v)}
function ui(){
 for(const n of ['walk','fly'])act(n).classList.toggle('active',n==='fly'?fly:!fly);
 $('#sink').hidden=!fly;$('#dock').hidden=touring;$('#route').hidden=!touring;$('#pad').hidden=touring;$('#lift').hidden=touring;
 all('[data-qual]').forEach(b=>b.classList.toggle('active',+b.dataset.qual===quality));
 dirty=true;recast=true;locate()
}
const radar=$('#radar').getContext('2d'),mapImg=$('#mapImg');
mapImg.src=D.plan;mapImg.onload=()=>locate();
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
 case 'atlas':case 'prefs':panel(n);break;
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
addEventListener('resize',()=>{resize();dirty=true});cv.addEventListener('webglcontextlost',e=>{e.preventDefault();window.campusFailure('显卡连接中断，请重新加载。')});

  setStatus('准备三维校园',.06);await nextFrame();await initAll();grid();setStatus('定位校道和楼层',.86);await nextFrame();settle();go(0);
  setStatus('计算第一束日光',.96);await nextFrame();render(performance.now());locate();
  window.started=true;muted=false;$('#hud').removeAttribute('inert');
  if(mode==='run')command('run');
  setStatus('漫游已就绪',1);await nextFrame();
  $('#load').style.opacity=0;setTimeout(()=>$('#load').hidden=true,650);setTimeout(()=>$('#hint').style.opacity=0,12000);requestAnimationFrame(tick)

};
