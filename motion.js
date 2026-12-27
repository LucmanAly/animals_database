import * as T from 'three';
import {GLTFLoader} from './lib/three/addons/loaders/GLTFLoader.js';
import {play,bind} from './play.js';
import {attachments} from './contact.js';
const $=k=>document.getElementById(k);
const V=T.Vector3;
const canvas=$('view'),stage=$('stage'),pick=$('animal'),actions=$('actions');
const modelLoader=new GLTFLoader(),renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true});
const scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,.03,40);
scene.add(new T.HemisphereLight(0xfffcf4,0xb8b7a8,2.04));
const key=new T.DirectionalLight(0xfff3de,2.12);key.position.set(-3,5,3);scene.add(key);
const rim=new T.DirectionalLight(0xf2fbff,1.15);rim.position.set(3,3,-4);scene.add(rim);
const marks=new T.Group();scene.add(marks);
const geom=new T.CircleGeometry(.012,12),mat=new T.MeshBasicMaterial({color:0x285347,transparent:true,opacity:.26});
for(let j=-4;j<=4;j++)for(let i=-8;i<=8;i++){
 const marker=new T.Mesh(geom,mat);marker.rotation.x=-Math.PI/2;
 marker.position.set(j*.183,-.002,i*.183);marks.add(marker);
}
const shadowCanvas=document.createElement('canvas');shadowCanvas.width=shadowCanvas.height=128;
const cx=shadowCanvas.getContext('2d'),rad=cx.createRadialGradient(64,64,0,64,64,64);
rad.addColorStop(0,'#21332370');rad.addColorStop(1,'#21332300');cx.fillStyle=rad;cx.fillRect(0,0,128,128);
const shadow=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({transparent:true,map:new T.CanvasTexture(shadowCanvas),depthWrite:false}));shadow.rotation.x=-Math.PI/2;scene.add(shadow);
let rows,index=0,clip,rig,model,props,theta,phi,span,focus,ct=0,last=0,running=true,request=0,act='walk',drag,loaded,manager;
function resize(){
 const w=canvas.clientWidth,h=canvas.clientHeight;
 renderer.setPixelRatio(Math.min(2,devicePixelRatio));renderer.setSize(w,h,false);
 const aspect=w/h;cam.top=.5*Math.max(1,1/aspect);cam.bottom=-cam.top;cam.right=cam.top*aspect;cam.left=-cam.right;cam.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(canvas);resize();
function draw(){
 if(!clip)return;
 play(rig,clip,ct);props.update(ct);
 const side=clip.travelAxis==='x',dist=-(ct*rig.high*(clip.stride||0)/clip.seconds)%.183;
 marks.position.set(side?dist:0,0,side?0:dist);
 cam.zoom=1/span;cam.updateProjectionMatrix();
 cam.position.copy(focus).add(new V().setFromSphericalCoords(4,Math.PI/2-phi,theta));cam.lookAt(focus);
 renderer.render(scene,cam);$('seek').value=ct/clip.seconds*1000;
}
const effect=new Audio(),listen=new Audio();
let selected;
function silence(){listen.pause();selected?.classList.remove('active');selected=null}
listen.onended=silence;
function soundMenu(row){
 silence();$('audio').replaceChildren();
 for(const [k,label] of Object.entries({voice:'Guide',call:'Call',baby:'Young',move:'Motion',eat:'Bite'})){
  const entry=k==='voice'?row.voice:row.sounds?.[k];if(!entry?.file)continue;
  const b=document.createElement('button');b.textContent='▷ '+label;b.title=entry.what;
  b.onclick=async()=>{
   const stop=selected===b;silence();effect.pause();if(stop)return;
   selected=b;b.classList.add('active');listen.src=entry.file;
   try{await listen.play()}catch(e){if(selected===b){silence();$('info').textContent='Could not play this sound.'}}
  };
  $('audio').append(b);
 }
}
$('hear').onclick=async()=>{
 if(!clip||act!=='eat')return;
 silence();effect.src=rows[index].feeding||rows[index].sounds.eat.file;
 ct=0;$('speed').value='1';paused(false);
 try{await effect.play()}catch{$('info').textContent='Audio playback is unavailable in this browser.'}
};
$('speed').onchange=()=>effect.pause();
function paused(value){if(value)effect.pause();running=!value;$('play').textContent=running?'Pause':'Play'}
function frame(stamp){
 const dt=Math.min(.1,(stamp-last)/1000);last=stamp;
 if(clip&&running){ct=!effect.paused?effect.currentTime:(ct+dt*Number($('speed').value))%clip.seconds;draw()}
 requestAnimationFrame(frame)
}
const catalog=async path=>(await fetch(path)).json();
const swim=['seal','sealion','walrus','dolphin','turtle','shark','octopus','whale'];
const fly=['bee','butterfly','bat'];
async function show(i,a){
 const token=++request;
 effect.pause();$('hear').hidden=a!=='eat';
 index=(i+rows.length)%rows.length;pick.value=index;
 const row=rows[index],id=row.id,sea=swim.includes(id),air=fly.includes(id);
 soundMenu(row);act=a;clip=null;ct=0;$('msg').textContent='Loading…';$('count').textContent=String(index+1).padStart(2,'0')+' / '+rows.length;
 stage.className=sea?'sea':air?'sky':'';
 props?.dispose();
 if(model){
  model.removeFromParent();
  model.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.map?.dispose();o.material.dispose();o.skeleton?.dispose()}});
  model=null;
 }
 actions.replaceChildren();
 const gait=sea?['Swim','Burst']:air?['Fly','Fast flight']:id==='sloth'?['Climb','Reach']:id==='snake'?['Slither','Faster']:['Walk','Run'];
 const labels={walk:gait[0],run:gait[1],eat:'Feed',idle:'Idle',sleep:'Rest',special:row.group===12?row.motions.special.what:'Special'};
 for(const k in labels){
  const el=document.createElement('button');el.textContent=labels[k];el.className=a===k?'active':'';el.setAttribute('aria-pressed',String(a===k));el.onclick=()=>show(index,k);actions.append(el)
 }
 const [asset,map,c]=await Promise.all([
   row.glb?modelLoader.parseAsync(Uint8Array.from(atob(row.glb),v=>v.charCodeAt(0)).buffer,''):modelLoader.loadAsync(row.model),
   row.map||catalog(row.model_credit.map),row.clips?.[a]||catalog(row.motions[a].file)
 ]);
 if(token!==request)return;
 model=asset.scene;model.traverse(o=>o.frustumCulled=false);scene.add(model);rig=bind(T,model,map);clip=c;
 const box=new T.Box3().setFromObject(model);
 if(c.meal)box.expandByPoint(new V(...c.meal.location));
 focus=box.getCenter(new V());const size=box.getSize(new V());
 span=Math.max(...size.toArray())*1.28;
 if(row.group===12)span*=.915;
 if(sea&&a==='special')span*=1.17;
 if(a==='eat'&&['ostrich','flamingo','pelican'].includes(id))focus.z+=.065;
 if(id==='sloth')span*=1.06;
 theta=['redcrab','hermit','bat','butterfly'].includes(id)?-.46:-1.24;
 phi=['snake','turtle','octopus','butterfly'].includes(id)?.91:air?.43:['redcrab','hermit'].includes(id)?.45:.14;
 if(a==='eat'&&id==='octopus')phi=-.62;
 if(a==='eat'&&id==='butterfly'){theta=-1.11;phi=.43}
 if(a==='eat'&&id==='hermit'){theta=-.87;phi=.24}
 props=attachments(scene,rig,c);
 marks.visible=!air&&!sea&&id!=='sloth'&&!!clip.stance;
 shadow.visible=!air&&!sea&&id!=='sloth';shadow.scale.set(size.x*1.18,size.z*1.48,1);
 $('info').textContent=(a==='eat'?'Feeding · '+row.food:a==='special'?row.motions.special.what:labels[a])+'   /   '+clip.seconds+' s per cycle'+(clip.stance?'   /   '+Math.round(100*clip.stance)+'% contact per limb':'');
 $('credit').textContent=row.name+' — '+row.model_credit.by+' · '+row.model_credit.license;
 $('msg').textContent='';draw();canvas.dataset.ready=id+'-'+a;
}
canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY,theta,phi];canvas.setPointerCapture(e.pointerId)};
canvas.onpointermove=e=>{if(drag){theta=drag[2]-(e.clientX-drag[0])*.009;phi=Math.max(-1.45,Math.min(1.45,drag[3]+(e.clientY-drag[1])*.009));draw()}};
canvas.onlostpointercapture=()=>drag=null;
$('seek').oninput=e=>{if(!clip)return;paused(true);ct=Number(e.target.value)*clip.seconds/1000;draw()};
$('play').onclick=()=>paused(running);$('next').onclick=()=>show(index+1,act);$('prev').onclick=()=>show(index-1,act);
pick.onchange=()=>show(Number(pick.value),act);
window.study={show,zoom:z=>{span/=z;draw()},seek:f=>{paused(true);ct=f*clip.seconds;draw()},angle:(t,p)=>{theta=t;phi=p;draw()},duration:()=>clip?.seconds};
async function init(){
 rows=window.packed|| (await catalog('catalog.json')).animals.filter(a=>(a.group>=5&&a.group<=8)||a.group===12);
 rows.forEach((r,i)=>pick.add(new Option(r.name,i)));
 $('lic').textContent=window.licenseText||'Three.js · MIT';
 await show(Math.max(0,rows.findIndex(r=>r.id==='tortoise')),'walk');requestAnimationFrame(frame)
}
init().catch(e=>{$('msg').textContent='Could not load this model. '+e.message;console.error(e)});
