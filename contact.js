// Optional accessories for the calibrated group 5–8 and 12 clips. Construct with the
// model in its neutral pose. Call update after play() and dispose on unload.
import * as T from 'three';
const V=T.Vector3;
const ramp=(a,b,t)=>T.MathUtils.smoothstep(t,a,b);
export function attachments(scene,rig,clip) {
 const root=new T.Group(),tray=new T.Group(),food=new T.Group(),meal=clip.meal;
 root.add(tray,food);scene.add(root);
 let local,at,joint;
 function shape(parent,color,pos,r,angle=0,geo=new T.SphereGeometry(1,16,12)){
  const m=new T.Mesh(geo,new T.MeshStandardMaterial({color,roughness:.76}));
  m.position.set(...pos);m.scale.set(...r);m.rotation.z=angle;m.castShadow=true;m.receiveShadow=true;
  parent.add(m);return m;
 }
 function pod(col,x,y,z,a,b,c,angle=0){return shape(food,col,[x,y,z],[a,b,c],angle)}
 if(clip.animal==='sloth'){
  for(const s of [0]){
   const wood=shape(root,0x795334,[0,.807,0],[.041,1.92,.041],0,new T.CylinderGeometry(1,1,1,16));
   wood.rotation.x=Math.PI/2;
  }
 }
 if(meal){
  const {kind,size,point,location}=meal;
  joint=rig.bones[meal.bone].b;
  local=joint.worldToLocal(new V(...point));
  at=new V(...location);
  if(kind==='meat'){
   pod(0x994031,0,0,0,.95,.61,.8);
   pod(0xdf9370,-.05,.336,0,.82,.355,.727);
   pod(0xf7cf9d,-.33,.617,0,.22,.102,.52);
  }else if(kind==='fish'){
   pod(0x5cabb6,0,0,0,.41,.45,1.09);pod(0xb4e0d4,0,-.2,0,.332,.27,.91);
   for(const s of [-1,1]){
    pod(0x246481,0,s*.26,1.17,.11,.23,.561).rotation.x=-s*.54;
    pod(0x142d41,s*.313,.112,-.65,.064,.071,.071);
   }
   food.rotation.y=.55;
  }else if(kind==='flower'){
   for(let i=0;i<10;i++){
    const g=i*.62832;
    pod(i%2?0xf17971:0xff9b86,.61*Math.sin(g),-.126,.61*Math.cos(g),.274,.128,.602).rotation.y=g;
   }
   pod(0xffb72c,0,-.071,0,.457,.181,.457);
   pod(0x558043,0,-1.6,0,.067,1.48,.067);
   pod(0x84a94c,.509,-1.16,0,.708,.138,.249,.5);
  }else if(kind==='leaf'||kind==='grass'){
   for(let i=-1;i<=1;i++){
    const a=pod(i?0x619a39:0x94bb39,i*.29,.13,.36,.28,.094,.856);
    a.rotation.set(-.293,i*.62,0);
   }
   pod(0xd1de83,0,.215,.412,.021,.018,.618).rotation.x=-.293;
  }else if(kind==='shrimp'||kind==='krill'){
   const n=kind==='krill'?17:1;
   for(let j=0;j<n;j++){
    const scale=n===1?1:.235;
    for(let i=0;i<7;i++)pod(i%2?0xf58360:0xffb478,n===1?0:Math.cos(j*4),scale*.48*Math.sin(i*.59)+(n===1?0:Math.sin(j*3)*.91),scale*(i-3)*.237+(n===1?0:.55*Math.sin(j)),scale*.26,scale*.25,scale*.26);
   }
  }else if(kind==='moth'||kind==='beetle'){
   pod(0x65372a,0,0,0,.37,.42,.77);
   for(const s of [-1,1])pod(kind==='moth'?0xf2b865:0x985a33,s*.4,.17,0,.55,.12,.51,.55*s);
  }else if(kind==='seed'){
   for(let i=0;i<11;i++)pod(i%2?0xedb453:0xb77729,Math.sin(i*2.4)*i*.09,-.19,Math.cos(i*2.4)*i*.09,.203,.18,.271);
  }else if(kind==='clam'){
   for(const s of [-1,1])pod(s<0?0xc68568:0xffc394,0,s*.1,0,.81,.27,.783);
  }else pod(kind==='egg'?0xfff1db:0xd5513d,0,0,0,.75,.86,.713);
  if(['brachiosaurus','stegosaurus','triceratops','ankylosaurus'].includes(clip.animal)){
   const h=at.y;
   shape(tray,0x657444,[at.x,h*.5,at.z+.022],[.009,h,.009],0,new T.CylinderGeometry(1,1.33,1,10));
   for(let i=0;i<4;i++)shape(tray,i%2?0x497137:0x749144,[at.x+(i%2?.043:-.043),h*(.3+.125*i),at.z+.043],[.071,.009,.024],i%2?.29:-.29);
  }
  if(['trex','velociraptor','ostrich','meerkat','snake','tortoise'].includes(clip.animal)){
   const h=Math.max(.005,at.y-size*({seed:.36,egg:.854,beetle:.41,leaf:.061,meat:.59}[kind]||.5));
   const radius=kind==='egg'?.053:.095;
   shape(tray,0xa87742,[at.x,h*.5,at.z],[radius,h,radius],0,new T.CylinderGeometry(1,1.12,1,24));
   shape(tray,0xe5b46e,[at.x,h,at.z],[radius,.0022,radius]);
  }
 }
 return {
  root,
  update(t){
   if(!meal)return;
   const f=(t/clip.seconds)%1,flower=meal.kind==='flower',grip=meal.bone.startsWith('claw');
   const bite=meal.at,target=joint.localToWorld(local.clone());
   const shift=flower||f>.8?0:ramp(bite-.015,bite+.04,f);
   food.position.copy(at).lerp(target,shift);
   const approach=(1-ramp(.15,bite,f))+ramp(.8,.86,f);
   if(grip||clip.animal==='octopus'){
    food.position.z+=approach*(grip?.181:.312);
    food.position.y-=approach*(grip?.082:.057);
   }else if(['fish','krill','moth'].includes(meal.kind)){
    food.position.z+=approach*.079;
    food.position.y+=approach*.028*Math.sin(f*9);
   }
   if(grip)food.position.lerp(rig.bones.head?.b.getWorldPosition(new V())||new V(0,.153,.178),ramp(.5,.662,f)*.66);
   const scale=flower?1:1-ramp(bite+.04,grip?.69:.619,f)+ramp(.86,.99,f);
   if(f>.82&&!grip&&clip.animal!=='octopus'&&!['fish','krill','moth'].includes(meal.kind))food.position.copy(at);
   food.scale.setScalar(Math.max(.0001,meal.size*scale));
   food.visible=scale>.005;
  },
  dispose(){
   root.removeFromParent();
   root.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.dispose()}});
  }
 };
}
