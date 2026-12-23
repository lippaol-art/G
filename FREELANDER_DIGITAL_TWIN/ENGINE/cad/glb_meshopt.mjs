// Kompresja GLB modelu silnika: EXT_meshopt_compression + KHR_mesh_quantization (oba obsługiwane przez GLTFLoader three.js).
//   pozycje  – zostają float32; filtr wykładniczy (POS_BITS bitów mantysy, wspólny wykładnik wektora) – błąd ≤ 2^(e − POS_BITS) mm,
//              gdzie 2^e ≥ największa współrzędna wierzchołka; przy |x| ≤ 512 mm i 18 bitach: ≤ 0,002 mm, czyli 10× mniej
//              niż najmniejsza tolerancja tessellacji (0,02 mm) – kompresja nie zmienia dokładności widocznej geometrii;
//   normalne – oktaedryczne int16 (filtr OCTAHEDRAL, NRM_BITS bitów) – wpływają tylko na cieniowanie (przy 8 bitach błąd kierunku
//              ok. 1° widać na dużych gładkich osłonach jako plamy, przy 12 bitach jest poniżej 0,1°);
//   indeksy  – kodek TRIANGLES (bezstratny) po optymalizacji kolejności wierzchołków (meshopt reorderMesh).
// triangles_encoded liczy trójkąty w zakodowanych buforach (siatki o identycznych buforach – raz).
// Wynik jest dekodowany dekoderem przeglądarki (GAME/vendor/three/.../meshopt_decoder.module.js) i porównywany z danymi
// wejściowymi: indeksy muszą się zgadzać co do trójkąta, błąd pozycji ≤ 2^(10 − POS_BITS) mm (współrzędne < 1024 mm).
// Użycie: node ENGINE/cad/glb_meshopt.mjs wejście.glb wyjście.glb   → na stdout JSON z rozmiarami i zmierzonym błędem.
//         node ENGINE/cad/glb_meshopt.mjs --decode skompresowany.glb zwykły.glb   → GLB bez rozszerzeń (float32), np. dla
//         narzędzi bez obsługi EXT_meshopt_compression (testy w Pythonie/trimesh).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { MeshoptEncoder } from './vendor/meshopt_encoder.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DECODER = path.join(HERE, '..', '..', 'GAME', 'vendor', 'three', 'examples', 'jsm', 'libs', 'meshopt_decoder.module.js');
const { MeshoptDecoder } = await import(pathToFileURL(DECODER).href);

const POS_BITS = 18, NRM_BITS = Number(process.env.GLB_NRM_BITS || 12);
const NRM_STRIDE = NRM_BITS > 8 ? 8 : 4, NRM_TYPE = NRM_BITS > 8 ? 5122 : 5120, NRM_MAX = NRM_BITS > 8 ? 32767 : 127;   // int16 / int8
const NrmArray = NRM_BITS > 8 ? Int16Array : Int8Array;
const EXT = 'EXT_meshopt_compression', QUANT = 'KHR_mesh_quantization';
const align4 = (n) => (n + 3) & ~3;

function readGlb(buf) {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  if (dv.getUint32(0, true) !== 0x46546c67 || dv.getUint32(4, true) !== 2) throw new Error('to nie jest plik GLB 2.0');
  let off = 12, json = null, bin = null;
  while (off < buf.byteLength) {
    const len = dv.getUint32(off, true), type = dv.getUint32(off + 4, true);
    const data = buf.subarray(off + 8, off + 8 + len);
    if (type === 0x4e4f534a) json = JSON.parse(new TextDecoder().decode(data));
    else if (type === 0x004e4942) bin = data;
    off += 8 + len;
  }
  if (!json || !bin) throw new Error('brak części JSON lub BIN');
  return { json, bin };
}

function writeGlb(json, bin) {
  const jb = Buffer.from(JSON.stringify(json), 'utf8');
  const jl = align4(jb.length), bl = align4(bin.length);
  const out = Buffer.alloc(12 + 8 + jl + 8 + bl, 0);
  out.writeUInt32LE(0x46546c67, 0); out.writeUInt32LE(2, 4); out.writeUInt32LE(out.length, 8);
  out.writeUInt32LE(jl, 12); out.writeUInt32LE(0x4e4f534a, 16); jb.copy(out, 20); out.fill(0x20, 20 + jb.length, 20 + jl);
  out.writeUInt32LE(bl, 20 + jl); out.writeUInt32LE(0x004e4942, 24 + jl); Buffer.from(bin.buffer, bin.byteOffset, bin.length).copy(out, 28 + jl);
  return out;
}

function accessorArray(json, bin, idx) {
  const a = json.accessors[idx], bv = json.bufferViews[a.bufferView];
  if (bv.byteStride || bv.extensions) throw new Error(`akcesor ${idx}: nieobsługiwany układ danych (byteStride/rozszerzenie)`);
  const comps = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type];
  const T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array, 5121: Uint8Array }[a.componentType];
  const start = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const bytes = new Uint8Array(bin.subarray(start, start + a.count * comps * T.BYTES_PER_ELEMENT));   // kopia (wyrównanie)
  return new T(bytes.buffer, 0, a.count * comps);
}

async function decode(src, dst) {
  await MeshoptDecoder.ready;
  const input = fs.readFileSync(src);
  const { json, bin } = readGlb(new Uint8Array(input.buffer, input.byteOffset, input.byteLength));
  const parts = [], views = [];
  let len = 0;
  json.accessors = json.accessors.map((a) => {
    const bv = json.bufferViews[a.bufferView], ext = bv.extensions && bv.extensions[EXT];
    let data;
    if (ext) {
      data = new Uint8Array(ext.count * ext.byteStride);
      MeshoptDecoder.decodeGltfBuffer(data, ext.count, ext.byteStride, bin.subarray(ext.byteOffset, ext.byteOffset + ext.byteLength),
                                      ext.mode, ext.filter || 'NONE');
    } else {
      data = new Uint8Array(bin.subarray(bv.byteOffset || 0, (bv.byteOffset || 0) + bv.byteLength));
    }
    const b = { ...a };
    if ((a.componentType === 5120 || a.componentType === 5122) && a.normalized && a.type === 'VEC3') {      // normalne int8/int16 (4 składowe) → float32
      const I = a.componentType === 5122 ? Int16Array : Int8Array, mx = a.componentType === 5122 ? 32767 : 127;
      const s8 = new I(data.buffer, data.byteOffset, data.byteLength / I.BYTES_PER_ELEMENT), f = new Float32Array(a.count * 3);
      for (let i = 0; i < a.count; i++) {
        const x = s8[4 * i] / mx, y = s8[4 * i + 1] / mx, z = s8[4 * i + 2] / mx, l = Math.hypot(x, y, z) || 1;
        f[3 * i] = x / l; f[3 * i + 1] = y / l; f[3 * i + 2] = z / l;
      }
      data = new Uint8Array(f.buffer); b.componentType = 5126; delete b.normalized;
    }
    const off = len; parts.push([off, data]); len = align4(len + data.byteLength);
    const v = { buffer: 0, byteOffset: off, byteLength: data.byteLength };
    if (bv.target) v.target = bv.target;
    views.push(v); b.bufferView = views.length - 1; delete b.byteOffset;
    return b;
  });
  const out = new Uint8Array(len);
  for (const [off, d] of parts) out.set(d, off);
  json.bufferViews = views; json.buffers = [{ byteLength: len }];
  for (const k of ['extensionsUsed', 'extensionsRequired']) {
    if (json[k]) { json[k] = json[k].filter((e) => e !== EXT && e !== QUANT); if (!json[k].length) delete json[k]; }
  }
  fs.writeFileSync(dst, writeGlb(json, out));
}

async function main() {
  if (process.argv[2] === '--decode') return decode(process.argv[3], process.argv[4]);
  const [src, dst] = process.argv.slice(2);
  if (!src || !dst) throw new Error('użycie: node glb_meshopt.mjs wejście.glb wyjście.glb');
  await MeshoptEncoder.ready; await MeshoptDecoder.ready;
  const input = fs.readFileSync(src);
  const { json, bin } = readGlb(new Uint8Array(input.buffer, input.byteOffset, input.byteLength));
  if ((json.extensionsUsed || []).includes(EXT)) throw new Error('plik jest już skompresowany');
  if (json.images || json.textures || json.animations || json.skins) throw new Error('nieobsługiwane: obrazy/animacje/skóry');

  const prims = json.meshes.flatMap((m) => m.primitives);
  for (const p of prims) {
    const names = Object.keys(p.attributes).sort().join(',');
    if (names !== 'NORMAL,POSITION' || p.indices === undefined || (p.mode ?? 4) !== 4 || p.targets) {
      throw new Error(`nieobsługiwany prymityw (atrybuty ${names}, tryb ${p.mode})`);
    }
  }
  const key = (p) => `${p.indices}|${p.attributes.POSITION}|${p.attributes.NORMAL}`;
  const users = new Map();             // akcesor wierzchołków → zbiór grup, które go używają
  for (const p of prims) for (const a of [p.attributes.POSITION, p.attributes.NORMAL]) {
    if (!users.has(a)) users.set(a, new Set()); users.get(a).add(key(p));
  }

  const accessors = [], bufferViews = [], chunks = [];
  let binLen = 0, fbLen = 0;
  const addView = (raw, comp, stride, mode, filter, count, target) => {
    const fbOff = fbLen; fbLen = align4(fbLen + raw);
    const cOff = binLen; chunks.push([cOff, comp]); binLen = align4(binLen + comp.length);
    const ext = { buffer: 0, byteOffset: cOff, byteLength: comp.length, byteStride: stride, mode, count };
    if (filter !== 'NONE') ext.filter = filter;
    const bv = { buffer: 1, byteOffset: fbOff, byteLength: raw, target, extensions: { [EXT]: ext } };
    if (mode === 'ATTRIBUTES') bv.byteStride = stride;
    bufferViews.push(bv);
    return bufferViews.length - 1;
  };

  const done = new Map();              // grupa → {indices, POSITION, NORMAL} (nowe akcesory)
  let maxPosErr = 0, maxNrmDeg = 0, tris = 0;
  for (const p of prims) {
    const k = key(p);
    if (done.has(k)) { const d = done.get(k); p.indices = d.indices; p.attributes.POSITION = d.POSITION; p.attributes.NORMAL = d.NORMAL; continue; }
    const iA = json.accessors[p.indices];
    let idx = accessorArray(json, bin, p.indices);
    idx = idx instanceof Uint32Array ? idx : Uint32Array.from(idx);
    const pos = accessorArray(json, bin, p.attributes.POSITION), nrm = accessorArray(json, bin, p.attributes.NORMAL);
    const n = pos.length / 3;
    const exclusive = users.get(p.attributes.POSITION).size === 1 && users.get(p.attributes.NORMAL).size === 1;
    let pos2 = pos, nrm4 = new Float32Array(n * 4), m = n;
    if (exclusive) {                   // kolejność wierzchołków pod kodek (indeksy zmieniane w miejscu)
      const [remap, unique] = MeshoptEncoder.reorderMesh(idx, true, true);
      m = unique; pos2 = new Float32Array(m * 3); nrm4 = new Float32Array(m * 4);
      for (let i = 0; i < n; i++) {
        const r = remap[i]; if (r === 0xffffffff) continue;
        pos2.set(pos.subarray(3 * i, 3 * i + 3), 3 * r); nrm4.set(nrm.subarray(3 * i, 3 * i + 3), 4 * r);
      }
    } else {
      for (let i = 0; i < n; i++) nrm4.set(nrm.subarray(3 * i, 3 * i + 3), 4 * i);
    }
    // --- kodowanie
    const posF = MeshoptEncoder.encodeFilterExp(pos2, m, 12, POS_BITS, 'SharedVector');
    const posC = MeshoptEncoder.encodeGltfBuffer(posF, m, 12, 'ATTRIBUTES', 0);
    const nrmF = MeshoptEncoder.encodeFilterOct(nrm4, m, NRM_STRIDE, NRM_BITS);
    const nrmC = MeshoptEncoder.encodeGltfBuffer(nrmF, m, NRM_STRIDE, 'ATTRIBUTES', 0);
    const isz = m <= 65535 ? 2 : 4;
    const idxBytes = isz === 2 ? new Uint8Array(Uint16Array.from(idx).buffer) : new Uint8Array(idx.buffer.slice(0));
    const idxC = MeshoptEncoder.encodeGltfBuffer(idxBytes, idx.length, isz, 'TRIANGLES', 0);
    // --- kontrola: dekoder przeglądarki
    const posD = new Uint8Array(m * 12); MeshoptDecoder.decodeGltfBuffer(posD, m, 12, posC, 'ATTRIBUTES', 'EXPONENTIAL');
    const pf = new Float32Array(posD.buffer);
    const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < m * 3; i++) {
      maxPosErr = Math.max(maxPosErr, Math.abs(pf[i] - pos2[i]));
      mn[i % 3] = Math.min(mn[i % 3], pf[i]); mx[i % 3] = Math.max(mx[i % 3], pf[i]);
    }
    const nD = new NrmArray(m * 4); MeshoptDecoder.decodeGltfBuffer(new Uint8Array(nD.buffer), m, NRM_STRIDE, nrmC, 'ATTRIBUTES', 'OCTAHEDRAL');
    for (let i = 0; i < m; i++) {
      const a = [nD[4 * i] / NRM_MAX, nD[4 * i + 1] / NRM_MAX, nD[4 * i + 2] / NRM_MAX], b = nrm4.subarray(4 * i, 4 * i + 3);
      const la = Math.hypot(...a), lb = Math.hypot(b[0], b[1], b[2]);
      if (la > 0 && lb > 0.5) maxNrmDeg = Math.max(maxNrmDeg, Math.acos(Math.min(1, (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / (la * lb))) * 180 / Math.PI);
    }
    const iD = new Uint8Array(idx.length * isz); MeshoptDecoder.decodeGltfBuffer(iD, idx.length, isz, idxC, 'TRIANGLES');
    const ia = isz === 2 ? new Uint16Array(iD.buffer) : new Uint32Array(iD.buffer);
    // kodek TRIANGLES może obrócić wierzchołki w trójkącie (a,b,c → b,c,a) – porównanie trójkątów z zachowaniem orientacji
    const canon = (x, y, z) => (x <= y && x <= z ? `${x},${y},${z}` : y <= z ? `${y},${z},${x}` : `${z},${x},${y}`);
    for (let t = 0; t < idx.length; t += 3) {
      if (canon(ia[t], ia[t + 1], ia[t + 2]) !== canon(idx[t], idx[t + 1], idx[t + 2])) throw new Error(`indeksy po dekodowaniu różne (akcesor ${p.indices}, trójkąt ${t / 3})`);
    }
    tris += idx.length / 3;
    // --- nowe widoki i akcesory
    const vI = addView(idx.length * isz, idxC, isz, 'TRIANGLES', 'NONE', idx.length, 34963);
    const vP = addView(m * 12, posC, 12, 'ATTRIBUTES', 'EXPONENTIAL', m, 34962);
    const vN = addView(m * NRM_STRIDE, nrmC, NRM_STRIDE, 'ATTRIBUTES', 'OCTAHEDRAL', m, 34962);
    let imax = 0; for (let i = 0; i < idx.length; i++) imax = Math.max(imax, idx[i]);
    accessors.push({ bufferView: vI, componentType: isz === 2 ? 5123 : 5125, count: idx.length, type: 'SCALAR', min: [0], max: [imax] });
    accessors.push({ bufferView: vP, componentType: 5126, count: m, type: 'VEC3', min: mn, max: mx });
    accessors.push({ bufferView: vN, componentType: NRM_TYPE, normalized: true, count: m, type: 'VEC3' });
    const d = { indices: accessors.length - 3, POSITION: accessors.length - 2, NORMAL: accessors.length - 1 };
    done.set(k, d); p.indices = d.indices; p.attributes.POSITION = d.POSITION; p.attributes.NORMAL = d.NORMAL;
    if (iA.count % 3) throw new Error('liczba indeksów nie jest wielokrotnością 3');
  }

  const posTol = 2 ** (10 - POS_BITS);
  if (!(maxPosErr <= posTol)) throw new Error(`błąd pozycji ${maxPosErr} mm > ${posTol} mm`);
  const out = new Uint8Array(binLen);
  for (const [off, c] of chunks) out.set(c, off);
  json.accessors = accessors; json.bufferViews = bufferViews;
  json.buffers = [{ byteLength: binLen }, { byteLength: fbLen, extensions: { [EXT]: { fallback: true } } }];
  json.extensionsUsed = [...new Set([...(json.extensionsUsed || []), EXT, QUANT])];
  json.extensionsRequired = [...new Set([...(json.extensionsRequired || []), EXT, QUANT])];
  const glb = writeGlb(json, out);
  fs.writeFileSync(dst, glb);
  process.stdout.write(JSON.stringify({
    encoding: `${EXT} + ${QUANT}`, position_bits: POS_BITS, normal_bits: NRM_BITS, in_bytes: input.length, out_bytes: glb.length,
    meshes: json.meshes.length, triangles_encoded: tris, max_position_error_mm: maxPosErr, max_normal_error_deg: Math.round(maxNrmDeg * 100) / 100,
  }) + '\n');
}

main().catch((e) => { process.stderr.write(String(e && e.stack || e) + '\n'); process.exit(1); });
