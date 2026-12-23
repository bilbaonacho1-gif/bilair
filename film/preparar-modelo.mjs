import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTTextureWebP, EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
import sharp from 'sharp';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder': MeshoptDecoder});
const d = await io.read('avion.glb');
for (const t of d.getRoot().listTextures()) { t.setImage(new Uint8Array(await sharp(t.getImage()).png().toBuffer())); t.setMimeType('image/png'); }
for (const e of d.getRoot().listExtensionsUsed()) if (['EXT_texture_webp','EXT_meshopt_compression'].includes(e.extensionName)) e.dispose();
await io.write('plane.glb', d);
