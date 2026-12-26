import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {weld,simplify,textureCompress,dequantize,prune,dedup} from '@gltf-transform/functions';import {MeshoptSimplifier,MeshoptDecoder} from 'meshoptimizer';import sharp from 'sharp';
await MeshoptSimplifier.ready;await MeshoptDecoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder});
const [,,a,b,n]=process.argv;const d=await io.read(a);console.log(d.getRoot().listExtensionsUsed().map(e=>e.extensionName));
let t=0;for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives())t+=(p.getIndices()?.getCount()??p.getAttribute('POSITION').getCount())/3;
await d.transform(dequantize(),weld(),simplify({simplifier:MeshoptSimplifier,ratio:+n/t,error:.02}),textureCompress({encoder:sharp,targetFormat:'jpeg',resize:[2048,2048],quality:88}),prune(),dedup());
for(const e of d.getRoot().listExtensionsUsed())if(/quant|meshopt/i.test(e.extensionName))e.dispose();
await io.write(b,d);t=0;for(const m of d.getRoot().listMeshes())for(const p of m.listPrimitives())t+=p.getIndices().getCount()/3;console.log(b,t);
