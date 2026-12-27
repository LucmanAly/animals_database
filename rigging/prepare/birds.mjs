// Run from the project root. Place Grab3D originals in src/ and install @gltf-transform/core, @gltf-transform/functions, meshoptimizer and sharp.
import {NodeIO} from '@gltf-transform/core';
import {simplify,weld,prune} from '@gltf-transform/functions';
import {MeshoptSimplifier} from 'meshoptimizer';
import sharp from 'sharp';
await MeshoptSimplifier.ready;
for (let id of ['chicken','eagle','owl','parrot','penguin']){
 const io=new NodeIO(),d=await io.read('src/'+id+'.glb'),root=d.getRoot(),p=root.listMeshes()[0].listPrimitives()[0];
 let m=p.getMaterial();m.setNormalTexture(null).setMetallicRoughnessTexture(null).setMetallicFactor(0).setRoughnessFactor(.85);
 let tex=m.getBaseColorTexture();tex.setImage(await sharp(tex.getImage()).resize(1536,1536).jpeg({quality:86}).toBuffer()).setMimeType('image/jpeg');
 p.setAttribute('TANGENT',null);
 await d.transform(prune(),weld(),simplify({simplifier:MeshoptSimplifier,ratio:32000/(p.getIndices().getCount()/3),error:.0025}));
 console.log(id,p.getAttribute('POSITION').getCount(),p.getIndices().getCount()/3);
 await io.write('src/'+id+'-s.glb',d);
}
