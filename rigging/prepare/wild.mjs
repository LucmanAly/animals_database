// Optional rebuild of the imported Group 5–11 source meshes.
// Run from the repository root. Inputs stay in ANIMAL_SRC outside the repo.
// Use Node 24, @gltf-transform/core and @gltf-transform/functions 4.5.1,
// meshoptimizer 1.3.0 and sharp 0.35.6.
import path from 'node:path';
import {NodeIO} from '@gltf-transform/core';
import {simplify,weld,prune} from '@gltf-transform/functions';
import {MeshoptSimplifier} from 'meshoptimizer';
import sharp from 'sharp';
await MeshoptSimplifier.ready;
const folder=process.env.ANIMAL_SRC||'../src';
for (let id of process.argv.slice(2)){
 const io=new NodeIO(),d=await io.read(path.join(folder,id+'.glb')),root=d.getRoot(),p=root.listMeshes()[0].listPrimitives()[0];
 let m=p.getMaterial();m.setNormalTexture(null).setMetallicRoughnessTexture(null).setMetallicFactor(0).setRoughnessFactor(.85);
 if (!root.listNodes().some(node=>node.getExtras().license==='CC0-1.0')) throw Error('Missing expected CC0 metadata on '+id);
 let tex=m.getBaseColorTexture();tex.setImage(await sharp(tex.getImage()).resize(1024,1024).jpeg({quality:86}).toBuffer()).setMimeType('image/jpeg');
 p.setAttribute('TANGENT',null);
 await d.transform(prune(),weld(),simplify({simplifier:MeshoptSimplifier,ratio:20000/(p.getIndices().getCount()/3),error:.018}));
 console.log(id,p.getAttribute('POSITION').getCount(),p.getIndices().getCount()/3);
 await io.write(path.join(folder,id+'-s.glb'),d);
}
