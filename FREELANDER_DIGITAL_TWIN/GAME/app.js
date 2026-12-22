// Freelander I (1999) 2.0 L-Series – cyfrowy bliźniak: przeglądarka / symulator (three.js, offline).
// Dane: data/twin_bundle.json (generowany: DATABASE/tools/build_db.py), model: MODELS_3D/engine_l_series/*.glb
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';   // GLB skompresowany (EXT_meshopt_compression)

const DEG = Math.PI / 180;
const STATUS_HEX = { A: 0x1a9850, B: 0x66bd63, C: 0xe6c84a, D: 0xf46d43, E: 0xd73027 };
const FIT_PL = { yes: 'pasuje', needs_vin: 'wymaga VIN', needs_engine_no: 'wymaga nr silnika', option_unknown: 'opcja niepotwierdzona',
                 ambiguous_source: 'niejednoznaczne źródło' };
const KIND_PL = { genuine: 'oryginał LR', oem: 'OEM (Rimmer …P1)', aftermarket: 'zamiennik', exchange: 'wymiana/regeneracja',
                  unspecified: 'nieoznaczony' };
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const S = {                       // stan aplikacji
  bundle: null, catalog: null, kin: null,
  inst: new Map(),                // id instancji -> {def, node, unit, top}
  byNode: new Map(),              // nazwa węzła -> id instancji
  units: {}, removed: new Set(), anim: new Map(), removalOrder: [],
  selected: null, playing: false, crankDeg: 0, rpm: 120, explode: 0,
  colorMode: 'material', hiddenSystems: new Set(), measuring: false, measurePts: [],
  bomById: new Map(), bomByPn: new Map(), sysByCode: new Map(), busy: false,
};
window.__twin = { ready: false, S };

// ------------------------------------------------------------------ scena
const canvas = $('#c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.localClippingEnabled = true;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1b1f26);
const camera = new THREE.PerspectiveCamera(40, 1, 0.005, 200);
camera.position.set(0.95, 0.75, 1.05);
const controls = new OrbitControls(camera, canvas);
controls.target.set(0, 0.15, 0);
controls.enableDamping = true;
// Oświetlenie „studio”: mapa odbić z pudła z panelami świetlnymi (liczona w przeglądarce, bez plików HDR) – metale odbijają
// otoczenie zamiast czerni; mapowanie tonów ACES utrzymuje jasne odbicia w zakresie ekranu.
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.95;
function studioEnvironment() {
  const env = new THREE.Scene();
  const room = new THREE.Mesh(new THREE.BoxGeometry(12, 8, 12), new THREE.MeshBasicMaterial({ color: 0x23272d, side: THREE.BackSide }));
  room.position.y = 2; env.add(room);
  const panel = (w, h, pos, look, k) => {                                                     // k – jasność panelu (HDR > 1)
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(k, k, k), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(...look); env.add(m);
  };
  panel(5, 2.5, [0, 5.6, 0], [0, 0, 0], 7);                                                  // softbox nad silnikiem
  panel(1.6, 4, [-5.6, 2.5, 1.5], [0, 1, 0], 4);                                             // boczny lewy
  panel(1.6, 4, [5.6, 2.5, -1.5], [0, 1, 0], 4.5);                                           // boczny prawy
  panel(8, 0.8, [0, 3.2, 5.7], [0, 1, 0], 2.5);                                              // pas z przodu
  panel(8, 0.8, [0, 3.2, -5.7], [0, 1, 0], 2.5);                                             // pas z tyłu
  const gen = new THREE.PMREMGenerator(renderer);
  const tex = gen.fromScene(env, 0.02).texture;
  gen.dispose(); room.geometry.dispose();
  return tex;
}
scene.environment = studioEnvironment();
scene.environmentIntensity = 0.85;
scene.add(new THREE.HemisphereLight(0xdde6ff, 0x30343a, 0.25));
const sun = new THREE.DirectionalLight(0xffffff, 1.2); sun.position.set(2, 3, 1.5); scene.add(sun);
const fill = new THREE.DirectionalLight(0xffffff, 0.5); fill.position.set(-2, 1, -2); scene.add(fill);
const grid = new THREE.GridHelper(2, 20, 0x3a4250, 0x2a3038); grid.position.y = -0.24; scene.add(grid);
const engineGroup = new THREE.Group(); scene.add(engineGroup);
const vehicleGroup = new THREE.Group(); vehicleGroup.visible = false; scene.add(vehicleGroup);
const measureGroup = new THREE.Group(); scene.add(measureGroup);
const clipX = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 10);
const clipY = new THREE.Plane(new THREE.Vector3(0, 0, 1), 10);
const clipPlanes = [clipX, clipY];

function resize() {
  const r = canvas.parentElement.getBoundingClientRect();
  renderer.setSize(r.width, r.height, false);
  camera.aspect = r.width / Math.max(r.height, 1);
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

function toast(msg, err = false, ms = 3500) {
  const t = $('#toast'); t.textContent = msg; t.className = err ? 'err' : ''; t.style.display = 'block';
  clearTimeout(toast._t); toast._t = setTimeout(() => { t.style.display = 'none'; }, ms);
}

// ------------------------------------------------------------------ dane
async function loadJSON(url, optional = false) {
  const r = await fetch(url);
  if (!r.ok) { if (optional) return null; throw new Error(`${url}: HTTP ${r.status}`); }
  return r.json();
}

function partOf(id) { const it = S.inst.get(id); return it ? S.bundle.engine.parts[it.def.part] : null; }
function systemOfPart(p) { return (p && p.system) || 'ENG'; }
function sysName(code) { const s = S.sysByCode.get(code); return s ? `${s.no}. ${s.name_pl} (${code})` : code; }
function badge(st) { return `<span class="badge ${st}">${st}</span>`; }
function sysColor(code) {
  const s = S.sysByCode.get(code); const n = s ? s.no : 0;
  return new THREE.Color().setHSL((n * 0.137) % 1, 0.55, 0.55);
}

// ------------------------------------------------------------------ kinematyka (układ silnika, mm)
function cylPhase(c) { return S.kin.crank_pin_phase_deg[c - 1]; }
function tdcDeg(c) { return 180 * S.kin.firing_order.indexOf(c); }
// wznios zaworu z geometrii krzywki (popychacz płaski): funkcja podparcia profilu − promień bazowy
function valveLift(def, crankDeg) {
  const k = S.kin; const peak = def.valve_kind === 'inlet' ? k.inlet_peak_deg : k.exhaust_peak_deg;
  let d = (((crankDeg - (tdcDeg(def.cyl) + peak)) % 720) + 720) % 720; if (d > 360) d -= 720;
  const phi = (d / 2) * DEG, rb = k.cam_base_r_mm, rn = k.cam_nose_r_mm;
  return Math.max(0, (rb + k.valve_lift_mm - rn) * Math.cos(phi) - (rb - rn));
}
function strokeName(c, crankDeg) {
  const a = (((crankDeg - tdcDeg(c)) % 720) + 720) % 720;
  return a < 180 ? 'praca' : a < 360 ? 'wydech' : a < 540 ? 'dolot' : 'sprężanie';
}
function pistonZ(c, crankDeg) {
  const R = S.kin.crank_radius_mm, L = S.kin.conrod_length_mm, t = (crankDeg + cylPhase(c)) * DEG;
  return R * Math.cos(t) + Math.sqrt(L * L - (R * Math.sin(t)) ** 2);
}

function unitRemovalProgress(uid) {
  const a = S.anim.get(uid);
  if (a) return a.p;
  return S.removed.has(uid) ? 1 : 0;
}

// wektor w układzie silnika → układ rodzica węzła (rodzic może się obracać, np. wał korbowy)
const _q = new THREE.Quaternion(), _v = new THREE.Vector3();
function toParentFrame(node, x, y, z) {
  _v.set(x, y, z); _q.identity();
  const chain = []; for (let n = node.parent; n && n !== S.root; n = n.parent) chain.push(n);
  for (let k = chain.length - 1; k >= 0; k--) _q.multiply(chain[k].quaternion);
  return _v.applyQuaternion(_q.invert());
}

function updateTransforms() {
  const th = S.crankDeg * DEG, R = S.kin.crank_radius_mm, L = S.kin.conrod_length_mm;
  for (const [id, it] of S.inst) {           // kolejność manifestu: rodzic przed dzieckiem
    const d = it.def; let [x, y, z] = d.pos_mm; let rx = d.rot_deg[0] * DEG; const ry = d.rot_deg[1] * DEG, rz = d.rot_deg[2] * DEG;
    let sz = 1;
    switch (d.role) {
      case 'crank': rx += th; break;
      case 'cam': rx += th / 2; break;
      case 'spin': rx += th * d.spin_ratio; break;      // rolki, koło pompy wtryskowej, wirnik zewnętrzny pompy oleju
      case 'piston': z = pistonZ(d.cyl, S.crankDeg); break;
      case 'conrod': { const t = th + cylPhase(d.cyl) * DEG; y = -R * Math.sin(t); z = R * Math.cos(t); rx = -Math.asin(R * Math.sin(t) / L); break; }
      case 'valve': case 'tappet': z -= valveLift(d, S.crankDeg); break;
      case 'valve_spring': sz = (S.kin.spring_installed_l_mm - valveLift(d, S.crankDeg)) / S.kin.spring_installed_l_mm; break;
      default: break;                             // 'child' – ruch rodzica (hierarchia węzłów), 'static'
    }
    // przesunięcia rozstrzelenia/demontażu: tylko węzły nadrzędne zespołu (dzieci tego samego zespołu jadą z rodzicem)
    const u = S.units[d.unit]; const ev = u.explode_mm;
    let ox = 0, oy = 0, oz = 0;
    if (it.own && S.explode > 0) { ox += ev[0] * S.explode; oy += ev[1] * S.explode; oz += ev[2] * S.explode; }
    const p = unitRemovalProgress(d.unit);
    if (it.own && p > 0) {
      const v = (Math.abs(ev[0]) + Math.abs(ev[1]) + Math.abs(ev[2]) > 0) ? ev : [0, 0, 300];
      ox += v[0] * 1.8 * p; oy += v[1] * 1.8 * p; oz += v[2] * 1.8 * p;
    }
    if (ox || oy || oz) {
      if (d.parent) { const o = toParentFrame(it.node, ox, oy, oz); x += o.x; y += o.y; z += o.z; } else { x += ox; y += oy; z += oz; }
    }
    it.node.position.set(x, y, z);
    it.node.rotation.set(rx, ry, rz, 'ZYX');
    it.node.scale.set(1, 1, sz);
    it.node.visible = !(S.removed.has(d.unit) && !S.anim.has(d.unit));
    // ukrycie systemu / izolacja zespołu przez warstwy (nie ucina dzieci z innych zespołów)
    const hide = S.hiddenSystems.has(it.system) || (S.isolated && d.unit !== S.isolated);
    for (const m of it.meshes) m.layers.set(hide ? 1 : 0);
  }
}

// ------------------------------------------------------------------ materiały / kolory / zaznaczenie
const overrideCache = new Map();
function overrideMat(hex) {
  if (!overrideCache.has(hex)) overrideCache.set(hex, new THREE.MeshStandardMaterial({ color: hex, metalness: 0.2, roughness: 0.6, clippingPlanes: clipPlanes }));
  return overrideCache.get(hex);
}
const selMat = new THREE.MeshStandardMaterial({ color: 0x4fa3ff, emissive: 0x1d4f8f, metalness: 0.2, roughness: 0.4, clippingPlanes: clipPlanes });

const ghostCache = new Map();
function ghostOf(mat) {          // półprzezroczysta wersja materiału (blok, głowica)
  if (!ghostCache.has(mat.uuid)) {
    const g = mat.clone(); g.transparent = true; g.opacity = 0.33; g.depthWrite = false; g.clippingPlanes = clipPlanes; g.side = THREE.DoubleSide;
    ghostCache.set(mat.uuid, g);
  }
  return ghostCache.get(mat.uuid);
}
function applyColors() {
  for (const [id, it] of S.inst) {
    for (const m of it.meshes) {
      let mat = m.userData.origMat;
      if (S.colorMode === 'status') mat = overrideMat(STATUS_HEX[partOf(id).qa_status]);
      else if (S.colorMode === 'system') mat = overrideMat(sysColor(it.system).getHex());
      if (S.selected === id) mat = selMat;
      else if (S.ghost && it.ghostable) mat = ghostOf(mat);
      m.material = mat;
    }
  }
}

// ------------------------------------------------------------------ demontaż / montaż
function blockersForRemoval(uid) { return S.units[uid].requires_removed.filter((r) => !S.removed.has(r)); }
function blockersForInstall(uid) {
  return Object.values(S.units).filter((u) => u.requires_removed.includes(uid) && S.removed.has(u.id)).map((u) => u.id);
}
function animateUnit(uid, dir, ms) {
  return new Promise((resolve) => {
    const a = { p: dir === 'out' ? 0 : 1, dir, t0: performance.now(), ms, resolve };
    S.anim.set(uid, a);
  });
}
function stepAnims(now) {
  for (const [uid, a] of S.anim) {
    const f = Math.min(1, (now - a.t0) / Math.max(a.ms, 1));
    a.p = a.dir === 'out' ? f : 1 - f;
    if (f >= 1) { S.anim.delete(uid); a.resolve(); }
  }
}
async function removeUnit(uid, ms = 600) {
  const u = S.units[uid];
  if (!u) return { ok: false, reason: 'nieznana jednostka' };
  if (uid === 'U-BLOCK') return { ok: false, reason: 'Blok cylindrów jest bazą montażową' };
  if (S.removed.has(uid)) return { ok: false, reason: 'już zdemontowano' };
  const b = blockersForRemoval(uid);
  if (b.length) return { ok: false, reason: 'Najpierw zdemontuj: ' + b.map((x) => S.units[x].name_pl).join(', '), blockers: b };
  S.removed.add(uid); S.removalOrder.push(uid);
  await animateUnit(uid, 'out', ms);
  return { ok: true };
}
async function installUnit(uid, ms = 600) {
  if (!S.removed.has(uid)) return { ok: false, reason: 'zespół jest zamontowany' };
  const b = blockersForInstall(uid);
  if (b.length) return { ok: false, reason: 'Najpierw zamontuj: ' + b.map((x) => S.units[x].name_pl).join(', '), blockers: b };
  S.removed.delete(uid); S.removalOrder = S.removalOrder.filter((x) => x !== uid);
  await animateUnit(uid, 'in', ms);
  return { ok: true };
}
async function fullDisassembly(ms = 350) {
  if (S.busy) return []; S.busy = true; const seq = [];
  try {
    for (;;) {
      const ready = Object.keys(S.units).filter((u) => u !== 'U-BLOCK' && !S.removed.has(u) && blockersForRemoval(u).length === 0);
      if (!ready.length) break;
      for (const u of ready) { const r = await removeUnit(u, ms); if (r.ok) seq.push(u); }
    }
  } finally { S.busy = false; }
  return seq;
}
async function fullAssembly(ms = 350) {
  if (S.busy) return []; S.busy = true; const seq = [];
  try {
    for (;;) {
      const ready = [...S.removed].filter((u) => blockersForInstall(u).length === 0);
      if (!ready.length) break;
      for (const u of ready) { const r = await installUnit(u, ms); if (r.ok) seq.push(u); }
    }
  } finally { S.busy = false; }
  return seq;
}

// ------------------------------------------------------------------ panel informacji
function paramRows(names) {
  return names.map((n) => {
    const p = S.bundle.params[n]; if (!p) return '';
    const val = Array.isArray(p.value) ? p.value.join(', ') : p.value;
    return `<tr><td>${esc(n)}</td><td>${esc(val)} ${badge(p.status)}<br><span class="muted">${esc(p.source)}</span></td></tr>`;
  }).join('');
}
function bomBlock(b) {
  if (!b) return '<p class="muted">Brak powiązanej pozycji BOM (część bez osobnego numeru w katalogu).</p>';
  const pns = b.part_numbers.map((p) => `${esc(p.no)} <span class="muted">(${esc(KIND_PL[p.kind] || p.kind)}${p.variant ? ', ' + esc(p.variant) : ''}${p.brand ? ', ' + esc(p.brand) : ''})</span>`).join('<br>');
  const shared = b.pn_shared_with ? `<tr><td>ten sam numer także w</td><td>${b.pn_shared_with.map(esc).join(', ')}</td></tr>` : '';
  return `<table>
    <tr><td>ID pozycji BOM</td><td>${esc(b.id)}</td></tr>
    <tr><td>Opis (katalog)</td><td>${esc(b.name_en)}</td></tr>
    <tr><td>Numer(y) części</td><td>${pns}</td></tr>
    <tr><td>Ilość w pojeździe</td><td>${esc(b.qty || '—')}</td></tr>
    <tr><td>System / funkcja</td><td>${esc(sysName(b.system))}${b.host_system !== b.system ? '<br><span class="muted">w systemie: ' + esc(sysName(b.host_system)) + '</span>' : ''}</td></tr>
    <tr><td>Dopasowanie</td><td>${esc(FIT_PL[b.fit] || b.fit)}${b.fit_reasons && b.fit_reasons.length ? '<br><span class="muted">' + b.fit_reasons.map(esc).join('; ') + '</span>' : ''}${b.override_reason ? '<br><span class="blocked">' + esc(b.override_reason) + '</span>' : ''}</td></tr>
    <tr><td>Źródło</td><td>${esc(b.source.id)}, str. ${esc(b.source.page_printed)} (kol. ${esc(b.source.column)})</td></tr>
    ${b.note ? `<tr><td>Uwagi</td><td>${esc(b.note)}</td></tr>` : ''}${shared}
  </table>`;
}
function showInstance(id) {
  const it = S.inst.get(id); if (!it) return;
  const d = it.def; const p = partOf(id); const u = S.units[d.unit];
  const b = (d.part_no_override && S.bomByPn.get(d.part_no_override))
    || (d.bom_instance ? S.bomById.get(d.bom_instance.split('#')[0]) : null)
    || (p.bom_id ? S.bomById.get(p.bom_id) : null);
  const mat = S.bundle.materials.classes[p.material_class] || { name_pl: p.material_class };
  const removed = S.removed.has(d.unit);
  const blockR = blockersForRemoval(d.unit), blockI = blockersForInstall(d.unit);
  const pn = d.part_no_override || p.part_no;
  $('#info').innerHTML = `
    <h2>${esc(p.name_pl)}</h2><div class="muted">${esc(p.name_en)}</div>
    <h3>Funkcja</h3><p>${esc(p.function_pl || 'brak opisu')} ${badge(p.function_status || 'E')}</p>
    <h3>Identyfikacja</h3><table>
      <tr><td>Instancja</td><td>${esc(d.id)}${d.bom_instance ? '<br><span class="muted">' + esc(d.bom_instance) + '</span>' : ''}</td></tr>
      <tr><td>Typ części (CAD)</td><td>${esc(p.key)} · <span class="muted">${esc(p.step)}</span></td></tr>
      <tr><td>Numer części</td><td>${esc(pn || '— (brak w katalogu)')}</td></tr>
      <tr><td>Status QA</td><td>${badge(p.qa_status)} ${esc(p.qa_reason)}</td></tr>
      ${p.bom_note ? `<tr><td>Uwaga (katalog)</td><td class="muted">${esc(p.bom_note)}</td></tr>` : ''}
      ${d.mates && d.mates.length ? `<tr><td>Łączy / współpracuje z</td><td>${d.mates.map((m) => `<a href="#" data-inst="${esc(m)}">${esc(m.replace(/^ENG\./, ''))}</a>`).join(', ')}</td></tr>` : ''}
      <tr><td>Ruch</td><td class="muted">${esc((S.kin.roles && S.kin.roles[d.role]) || d.role)}${d.role === 'spin' ? ` (spin_ratio ${(+d.spin_ratio).toFixed(4)})` : ''}</td></tr>
    </table>
    <h3>Pozycja BOM</h3>${bomBlock(b)}
    <h3>Geometria (model)</h3><table>
      <tr><td>Gabaryt X×Y×Z</td><td>${p.bbox_mm.map((v) => v.toFixed(1)).join(' × ')} mm</td></tr>
      <tr><td>Objętość bryły</td><td>${(p.volume_mm3 / 1000).toFixed(1)} cm³</td></tr>
      <tr><td>Masa</td><td class="muted">brak danych – wymaga potwierdzonego gatunku materiału (E)</td></tr>
      ${paramRows(p.params)}
    </table>
    <h3>Materiał</h3><table>
      <tr><td>Klasa</td><td>${esc(mat.name_pl)} ${badge(p.material_status)}<br><span class="muted">${esc(p.material_source)}</span></td></tr>
      <tr><td>Właściwości</td><td class="muted">brak danych (E) – patrz DATABASE/data/materials.json</td></tr>
    </table>
    <h3>Montaż</h3><table>
      <tr><td>Zespół demontażowy</td><td>${esc(u.name_pl)} <span class="muted">(${esc(u.id)})</span></td></tr>
      <tr><td>Stan</td><td>${removed ? 'zdemontowany' : 'zamontowany'}</td></tr>
      <tr><td>Wymaga wcześniejszego demontażu</td><td>${u.requires_removed.length ? u.requires_removed.map((r) => `<a href="#" data-unit="${esc(r)}">${esc(S.units[r].name_pl)}</a>${S.removed.has(r) ? ' ✓' : ''}`).join(', ') : '—'}</td></tr>
      <tr><td>Procedura</td><td>${badge(u.procedure_status)} <span class="muted">${esc(u.procedure_note)}</span></td></tr>
    </table>
    <div class="actions">
      <button id="actRemove" ${removed ? 'disabled' : ''}>Zdemontuj zespół</button>
      <button id="actInstall" ${removed ? '' : 'disabled'}>Zamontuj zespół</button>
      <button id="actIsolate">Pokaż tylko ten zespół</button>
    </div>
    <p class="${(removed ? blockI : blockR).length ? 'blocked' : 'muted'}">${removed
      ? (blockI.length ? 'Montaż zablokowany – najpierw zamontuj: ' + blockI.map((x) => esc(S.units[x].name_pl)).join(', ') : 'Można zamontować.')
      : (blockR.length ? 'Demontaż zablokowany – najpierw zdemontuj: ' + blockR.map((x) => esc(S.units[x].name_pl)).join(', ') : 'Można zdemontować.')}</p>`;
  $('#actRemove').onclick = async () => { const r = await removeUnit(d.unit); if (!r.ok) toast(r.reason, true); showInstance(id); };
  $('#actInstall').onclick = async () => { const r = await installUnit(d.unit); if (!r.ok) toast(r.reason, true); showInstance(id); };
  $('#actIsolate').onclick = () => isolateUnit(d.unit);
  $('#info').querySelectorAll('a[data-inst]').forEach((a) => a.onclick = (e) => { e.preventDefault(); if (S.inst.has(a.dataset.inst)) select(a.dataset.inst); });
  $('#info').querySelectorAll('a[data-unit]').forEach((a) => a.onclick = (e) => {
    e.preventDefault(); const first = [...S.inst.values()].find((x) => x.def.unit === a.dataset.unit); if (first) select(first.def.id);
  });
}
function showBom(b) {
  const cad = b.cad_parts && b.cad_parts.length;
  $('#info').innerHTML = `<h2>${esc(b.name_en)}</h2><div class="muted">${esc(b.section || '')}</div>
    <h3>Pozycja BOM</h3>${bomBlock(b)}
    <h3>Status QA</h3><p>${badge(b.qa_status || 'E')} ${esc(b.qa_reason || '')}</p>
    ${cad ? '<div class="actions"><button id="actShow3d">Pokaż w 3D</button></div>' : '<p class="muted">Brak modelu 3D tej pozycji (status E).</p>'}`;
  if (cad) $('#actShow3d').onclick = () => {
    const first = [...S.inst.values()].find((x) => b.cad_parts.includes(x.def.part)); if (first) select(first.def.id);
  };
}
function isolateUnit(uid) {
  S.isolated = uid; toast('Widok zespołu: ' + S.units[uid].name_pl + ' (przycisk „Widok” przywraca całość)');
}

function select(id, fromList = false) {
  S.selected = id; applyColors(); showInstance(id);
  document.querySelectorAll('#partTree .item').forEach((el) => el.classList.toggle('sel', el.dataset.id === id));
  if (!fromList) { const el = document.querySelector(`#partTree .item[data-id="${CSS.escape(id)}"]`); if (el) el.scrollIntoView({ block: 'nearest' }); }
}

// ------------------------------------------------------------------ listy (lewy panel)
function buildPartTree() {
  const q = $('#partSearch').value.trim().toLowerCase();
  const byUnit = new Map();
  for (const [id, it] of S.inst) {
    const p = partOf(id);
    const d0 = S.inst.get(id).def;
    const hay = `${id} ${p.name_pl} ${p.name_en} ${d0.part_no_override || p.part_no || ''} ${p.bom_id || ''}`.toLowerCase();
    if (q && !hay.includes(q)) continue;
    if (!byUnit.has(it.def.unit)) byUnit.set(it.def.unit, []);
    byUnit.get(it.def.unit).push(id);
  }
  const html = [];
  for (const [uid, ids] of byUnit) {
    html.push(`<div class="group">${esc(S.units[uid].name_pl)}</div>`);
    for (const id of ids) {
      const p = partOf(id); const d = S.inst.get(id).def;
      html.push(`<div class="item" data-id="${esc(id)}">${badge(p.qa_status)} <span>${esc(p.name_pl)}<br><span class="muted">${esc(id.replace(/^ENG\./, ''))}</span></span><span class="id">${esc(d.part_no_override || p.part_no || '—')}</span></div>`);
    }
  }
  $('#partTree').innerHTML = html.join('') || '<p class="muted">Brak wyników.</p>';
  $('#partTree').querySelectorAll('.item').forEach((el) => el.onclick = () => select(el.dataset.id, true));
}
function buildSystems() {
  const inst = new Map(), bom = new Map();
  for (const [, it] of S.inst) inst.set(it.system, (inst.get(it.system) || 0) + 1);
  const all = S.catalog ? S.catalog.items : S.bundle.engine_bom;
  for (const b of all) bom.set(b.system, (bom.get(b.system) || 0) + 1);
  $('#systemList').innerHTML = S.bundle.systems.map((s) => `<label class="sysrow"><input type="checkbox" data-sys="${s.code}" ${S.hiddenSystems.has(s.code) ? '' : 'checked'} ${inst.get(s.code) ? '' : 'disabled'}>
      <span class="swatch" style="background:#${sysColor(s.code).getHexString()}"></span>${s.no}. ${esc(s.name_pl)}
      <span class="n">3D: ${inst.get(s.code) || 0} · BOM: ${bom.get(s.code) || 0}</span></label>`).join('');
  $('#systemList').querySelectorAll('input').forEach((cb) => cb.onchange = () => {
    if (cb.checked) S.hiddenSystems.delete(cb.dataset.sys); else S.hiddenSystems.add(cb.dataset.sys);
  });
  $('#bomSystem').innerHTML = '<option value="">Wszystkie systemy</option>' + S.bundle.systems.map((s) => `<option value="${s.code}">${s.no}. ${esc(s.name_pl)}</option>`).join('');
}
function buildBom() {
  const all = S.catalog ? S.catalog.items : S.bundle.engine_bom;
  const sys = $('#bomSystem').value, fit = $('#bomFit').value, q = $('#bomSearch').value.trim().toLowerCase();
  const rows = all.filter((b) => (!sys || b.system === sys) && (!fit || b.fit === fit) &&
    (!q || `${b.id} ${b.name_en} ${b.section} ${b.part_numbers.map((p) => p.no).join(' ')}`.toLowerCase().includes(q)));
  $('#bomInfo').textContent = `${S.catalog ? 'Pełna lista pojazdu (lokalna, z katalogu Rimmer)' : 'Lista silnika L-Series (pełna lista pojazdu: uruchom DATABASE/tools/build_all.py)'} – ${rows.length} / ${all.length} pozycji`;
  $('#bomList').innerHTML = rows.slice(0, 600).map((b) => `<div class="item" data-bom="${esc(b.id)}">${badge(b.qa_status || 'E')} ${esc(b.name_en)}<span class="id">${esc(b.part_numbers[0] ? b.part_numbers[0].no : '')}</span></div>`).join('')
    + (rows.length > 600 ? `<p class="muted">… pokazano 600 z ${rows.length}; zawęź wyszukiwanie.</p>` : '');
  $('#bomList').querySelectorAll('.item').forEach((el) => el.onclick = () => showBom(all.find((b) => b.id === el.dataset.bom)));
}
function buildSpecs() {
  const pend = (S.bundle.engine.pending_systems || []).map((p) => `<div class="item" style="display:block">${badge('E')} <b>Model 3D – w opracowaniu (${esc(p.system)})</b>
      <div class="muted">${esc(p.note)}</div></div>`).join('');
  const intf = S.bundle.engine.interference;
  const intfHtml = intf ? `<div class="item" style="display:block"><b>Kontrola kolizji modelu</b>: ${esc(intf.status)}${intf.passed !== undefined
      ? ` – ${intf.passed ? 'brak kolizji' : 'WYKRYTO KOLIZJE'} (statyczne ${intf.static_collisions}, rdzenie śrub ${intf.probe_failures}, w ruchu ${intf.moving_collisions})` : ''}
      <div class="muted">Spójność geometrii modelu rekonstrukcyjnego – nie dowód zgodności z rysunkami producenta.</div></div>` : '';
  $('#specList').innerHTML = intfHtml + pend + S.bundle.specs.map((s) => {
    const v = Array.isArray(s.value) ? s.value.join(', ') : (s.value === null ? 'brak danych' : s.value);
    return `<div class="item" style="display:block">${badge(s.confidence)} <b>${esc(s.label || s.id)}</b>: ${esc(v)} ${esc(s.unit || '')}
      <div class="muted">${esc((s.sources || []).join(', '))}${s.note ? ' — ' + esc(s.note) : ''}</div></div>`;
  }).join('');
  $('#sourceList').innerHTML = S.bundle.sources.map((s) => `<div class="item" style="display:block"><b>${esc(s.id)}</b> – ${esc(s.name)}
      <div class="muted">${esc(s.license || '')} · ${s.downloaded ? 'pobrane' : 'niepobrane'}${s.committed ? ' · w repo' : ''} · ${esc(s.status || '')}</div>
      ${s.url && /^https?:/.test(s.url) ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.url)}</a>` : `<span class="muted">${esc(s.url || '')}</span>`}</div>`).join('');
}

// ------------------------------------------------------------------ kontekst pojazdu (obrys – nie geometria nadwozia)
function buildVehicle() {
  const spec = (id) => (S.bundle.specs.find((s) => s.id === id) || {}).value;
  const Lv = spec('veh.length') / 1000, Wv = spec('veh.width') / 1000, Hv = spec('veh.height') / 1000;
  const wb = spec('veh.wheelbase') / 1000, tf = spec('veh.track_front') / 1000, tr = spec('veh.track_rear') / 1000;
  const tyre = (spec('wheel.tyre_od_nominal') || 693) / 1000;
  // obrys = gabaryty całkowite (długość × szerokość bez lusterek × wysokość od podłoża) – nie jest to geometria nadwozia
  const body = new THREE.Mesh(new THREE.BoxGeometry(Lv, Hv, Wv),
    new THREE.MeshStandardMaterial({ color: 0x8a9099, transparent: true, opacity: 0.10, depthWrite: false }));
  body.position.set(0, Hv / 2, 0);
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(body.geometry), new THREE.LineBasicMaterial({ color: 0x9fb0c8 }));
  edges.position.copy(body.position);
  vehicleGroup.add(body, edges);
  const wheelGeo = new THREE.CylinderGeometry(tyre / 2, tyre / 2, 0.195, 40); wheelGeo.rotateX(Math.PI / 2);
  const wheelMat = new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.9 });
  for (const [x, t] of [[wb / 2, tf], [-wb / 2, tr]]) for (const s of [1, -1]) {
    const w = new THREE.Mesh(wheelGeo, wheelMat); w.position.set(x, tyre / 2, s * t / 2); vehicleGroup.add(w);
  }
  vehicleGroup.userData.engineSlot = { x: wb / 2 + 0.12, y: 0.62 };   // położenie silnika: ZAŁOŻENIE (D)
}
function setVehicle(on) {
  vehicleGroup.visible = on; grid.visible = !on;
  const slot = vehicleGroup.userData.engineSlot;
  if (on) { engineGroup.position.set(slot.x, slot.y, 0); engineGroup.rotation.set(0, Math.PI / 2, 0); camera.position.set(4.2, 2.6, 4.4); controls.target.set(0.4, 0.6, 0); }
  else { engineGroup.position.set(0, 0, 0); engineGroup.rotation.set(0, 0, 0); camera.position.set(0.95, 0.75, 1.05); controls.target.set(0, 0.15, 0); }
  $('#vehicle').classList.toggle('on', on);
  if (on) toast('Obrys pojazdu = gabaryty całkowite (C); koła wg rozstawu osi i kół (C) oraz średnicy opony 195/80 R15 (D, obliczona). '
    + 'Silnik poprzecznie (B, specs: eng.layout); jego dokładne położenie – założenie (D). To nie jest model nadwozia.', false, 9000);
}

// ------------------------------------------------------------------ przekroje, pomiar, HUD
function updateClip() {
  const root = S.root; root.updateWorldMatrix(true, false);
  const m = root.matrixWorld;
  const ax = new THREE.Vector3(1, 0, 0).transformDirection(m), ay = new THREE.Vector3(0, 1, 0).transformDirection(m);
  const xv = +$('#clipX').value, yv = +$('#clipY').value;
  clipX.setFromNormalAndCoplanarPoint(ax.clone().negate(), new THREE.Vector3(xv, 0, 0).applyMatrix4(m));
  clipY.setFromNormalAndCoplanarPoint(ay.clone().negate(), new THREE.Vector3(0, yv, 0).applyMatrix4(m));
  if (xv >= 400) clipX.constant = 1e3; if (yv >= 300) clipY.constant = 1e3;
}
function addMeasurePoint(pt) {
  S.measurePts.push(pt.clone());
  const dot = new THREE.Mesh(new THREE.SphereGeometry(0.003, 12, 8), new THREE.MeshBasicMaterial({ color: 0xffd400, depthTest: false }));
  dot.position.copy(pt); measureGroup.add(dot);
  if (S.measurePts.length === 2) {
    const [a, b] = S.measurePts;
    measureGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([a, b]), new THREE.LineBasicMaterial({ color: 0xffd400, depthTest: false })));
    const scale = new THREE.Vector3(); S.root.matrixWorld.decompose(new THREE.Vector3(), new THREE.Quaternion(), scale);
    const mm = a.distanceTo(b) / scale.x;
    toast(`Odległość (w modelu): ${mm.toFixed(1)} mm – dokładność ograniczona statusem wymiarów (głównie D)`, false, 7000);
    S.measurePts = [];
    setTimeout(() => { measureGroup.clear(); }, 7000);
  }
}
function updateHud() {
  const lines = [`OWK ${S.crankDeg.toFixed(0).padStart(3)}° (cykl 720°)   ${S.playing ? S.rpm + ' obr./min (animacja)' : 'pauza'}`];
  for (let c = 1; c <= 4; c++) lines.push(`cyl ${c}: ${strokeName(c, S.crankDeg).padEnd(10)} tłok ${(pistonZ(c, S.crankDeg) - (S.kin.crank_radius_mm + S.kin.conrod_length_mm)).toFixed(1).padStart(6)} mm od GMP`);
  lines.push(`zdemontowano zespołów: ${S.removed.size}/${Object.keys(S.units).length - 1}`);
  $('#hud').textContent = lines.join('\n');
}

// ------------------------------------------------------------------ zdarzenia
const ray = new THREE.Raycaster(); const ndc = new THREE.Vector2(); let downAt = null;
canvas.addEventListener('pointerdown', (e) => { downAt = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', (e) => {
  if (!downAt || Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) > 4) return;
  const r = canvas.getBoundingClientRect();
  ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const targets = []; S.root.traverseVisible((o) => { if (o.isMesh) targets.push(o); });
  const hits = ray.intersectObjects(targets, false).filter((h) => isHitVisibleUnderClip(h.point));
  if (!hits.length) return;
  if (S.measuring) { addMeasurePoint(hits[0].point); return; }
  let o = hits[0].object; while (o && !S.byNode.has(o.name)) o = o.parent;
  if (o) select(S.byNode.get(o.name));
});
function isHitVisibleUnderClip(p) { return clipPlanes.every((pl) => pl.distanceToPoint(p) >= -1e-6); }

document.querySelectorAll('.tabs button').forEach((b) => b.onclick = () => {
  document.querySelectorAll('.tabs button').forEach((x) => x.classList.toggle('active', x === b));
  document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t.id === 'tab-' + b.dataset.tab));
});
$('#partSearch').oninput = buildPartTree;
$('#bomSystem').onchange = buildBom; $('#bomFit').onchange = buildBom; $('#bomSearch').oninput = buildBom;
$('#sysAll').onclick = () => { S.hiddenSystems.clear(); buildSystems(); };
$('#sysNone').onclick = () => { S.bundle.systems.forEach((s) => S.hiddenSystems.add(s.code)); buildSystems(); };
$('#play').onclick = () => { S.playing = !S.playing; $('#play').textContent = S.playing ? '⏸ Pauza' : '▶ Animacja'; $('#play').classList.toggle('on', S.playing); };
$('#rpm').oninput = (e) => { S.rpm = +e.target.value; $('#rpmVal').textContent = S.rpm; };
$('#crank').oninput = (e) => { S.crankDeg = +e.target.value; };
$('#explode').oninput = (e) => { S.explode = +e.target.value; };
$('#colorMode').onchange = (e) => { S.colorMode = e.target.value; applyColors(); };
$('#clipX').oninput = updateClip; $('#clipY').oninput = updateClip;
$('#disassembleAll').onclick = async () => { const s = await fullDisassembly(); toast(`Zdemontowano ${s.length} zespołów (kolejność wg zależności – do weryfikacji z LRL0157ENG).`); };
$('#assembleAll').onclick = async () => { const s = await fullAssembly(); toast(`Zamontowano ${s.length} zespołów.`); };
$('#measure').onclick = () => { S.measuring = !S.measuring; S.measurePts = []; $('#measure').classList.toggle('on', S.measuring); toast(S.measuring ? 'Pomiar: kliknij dwa punkty na modelu.' : 'Pomiar wyłączony.'); };
$('#vehicle').onclick = () => setVehicle(!vehicleGroup.visible);
$('#resetView').onclick = () => { S.isolated = null; setVehicle(vehicleGroup.visible); };
$('#ghost').onclick = () => { S.ghost = !S.ghost; $('#ghost').classList.toggle('on', S.ghost); applyColors(); };

// ------------------------------------------------------------------ pętla
let last = performance.now();
function frame(now) {
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  if (S.playing) { S.crankDeg = (S.crankDeg + S.rpm * 6 * dt) % 720; $('#crank').value = Math.floor(S.crankDeg); }
  $('#crankVal').textContent = `${Math.floor(S.crankDeg)}°`;
  stepAnims(now);
  updateTransforms();
  updateClip();
  updateHud();
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(frame);
}

// ------------------------------------------------------------------ start
async function init() {
  resize();
  S.bundle = await loadJSON('data/twin_bundle.json');
  S.catalog = await loadJSON('data/catalog_bundle.json', true).catch(() => null);
  S.kin = S.bundle.engine.kinematics; S.units = S.bundle.engine.units;
  S.bundle.systems.forEach((s) => S.sysByCode.set(s.code, s));
  for (const b of S.bundle.engine_bom) {
    S.bomById.set(b.id, b);
    for (const pn of b.part_numbers) if (!S.bomByPn.has(pn.no)) S.bomByPn.set(pn.no, b);
  }
  if (S.catalog) for (const b of S.catalog.items) if (!S.bomById.has(b.id)) S.bomById.set(b.id, b);
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('../MODELS_3D/engine_l_series/' + S.bundle.engine.glb);
  engineGroup.add(gltf.scene);
  S.root = gltf.scene.getObjectByName(S.bundle.engine.glb_root_node);
  const missing = [];
  for (const d of S.bundle.engine.instances) {
    const node = gltf.scene.getObjectByName(d.node);
    if (!node) { missing.push(d.node); continue; }
    const p = S.bundle.engine.parts[d.part];
    S.inst.set(d.id, { def: d, node, unit: d.unit, top: !d.parent, system: systemOfPart(p), meshes: [],
                       ghostable: d.part === 'cyl_block' || d.part === 'cyl_head' });
    S.byNode.set(d.node, d.id);
  }
  if (missing.length) console.error('Brak węzłów w GLB:', missing);
  for (const [, it] of S.inst) {
    const d = it.def;
    it.own = it.top || S.inst.get(d.parent).unit !== d.unit;
    if (it.node.isMesh) it.meshes.push(it.node);
    else it.node.children.forEach((c) => { if (c.isMesh && !S.byNode.has(c.name)) it.meshes.push(c); });
  }
  gltf.scene.traverse((o) => {
    if (o.isMesh) { o.userData.origMat = o.material; o.material.clippingPlanes = clipPlanes; o.material.side = THREE.DoubleSide; }
  });
  selMat.side = THREE.DoubleSide;
  S.ghost = true; $('#ghost').classList.add('on'); applyColors();
  buildVehicle(); buildPartTree(); buildSystems(); buildBom(); buildSpecs(); updateClip();
  window.__twin = { ready: true, S, select, removeUnit, installUnit, fullDisassembly, fullAssembly, setVehicle,
                    blockersForRemoval, blockersForInstall, missingNodes: missing, valveLift, pistonZ, camera, controls };
  requestAnimationFrame(frame);
}
init().catch((e) => { console.error(e); toast('Błąd ładowania: ' + e.message + ' – uruchom przez START_WINDOWS.bat (serwer lokalny).', true, 60000); });
