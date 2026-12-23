// Test dymny przeglądarki (Playwright + Chromium bez okna).
// Uruchomienie z katalogu projektu:  node TESTS/viewer_smoke.cjs
// Uruchamia serve.py, ładuje GAME/index.html, sprawdza: ładowanie modelu, brak błędów konsoli, panel informacji,
// blokady demontażu, pełny demontaż/montaż wg zależności, kinematykę tłoka; zapisuje zrzuty ekranu.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const net = require('net');

const ROOT = path.resolve(__dirname, '..');
// oczekiwane liczby z manifestu modelu (nie wpisane na sztywno – zmieniają się przy rozbudowie modelu)
const MAN = JSON.parse(fs.readFileSync(path.join(ROOT, 'MODELS_3D', 'engine_l_series', 'manifest.json'), 'utf8'));
const N_INST = MAN.stats.instances, N_UNITS = MAN.stats.units, N_REMOVABLE = N_UNITS - 1;   // blok zostaje
const ART = path.join(ROOT, 'TESTS', 'artifacts');
const IMG = path.join(ROOT, 'DOCUMENTATION', 'img');

function freePort() {
  return new Promise((res) => { const s = net.createServer(); s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => res(p)); }); });
}
async function waitHttp(url, ms) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try { const r = await fetch(url); if (r.ok) return; } catch (e) { /* jeszcze nie działa */ }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error('serwer nie odpowiada: ' + url);
}

(async () => {
  fs.mkdirSync(ART, { recursive: true }); fs.mkdirSync(IMG, { recursive: true });
  const port = await freePort();
  const py = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
  const srv = spawn(py, ['serve.py', '--no-browser', '--port', String(port)], { cwd: ROOT, stdio: 'ignore' });
  const results = []; let failed = 0;
  const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); if (!ok) failed++; };
  let browser;
  try {
    const url = `http://127.0.0.1:${port}/GAME/index.html`;
    await waitHttp(url, 15000);
    browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
    const errors = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
    await page.goto(url);
    await page.waitForFunction(() => window.__twin && window.__twin.ready, null, { timeout: 90000 });
    await page.waitForTimeout(800);

    const base = await page.evaluate(() => ({
      inst: window.__twin.S.inst.size, units: Object.keys(window.__twin.S.units).length,
      missing: window.__twin.missingNodes.length, catalog: !!window.__twin.S.catalog,
    }));
    check(`model: ${N_INST} instancji powiązanych z węzłami GLB`, base.inst === N_INST && base.missing === 0, JSON.stringify(base));
    check(`${N_UNITS} jednostek demontażowych`, base.units === N_UNITS, String(base.units));
    await page.screenshot({ path: path.join(ART, 'viewer_default.png') });

    // panel informacji
    await page.evaluate(() => window.__twin.select('ENG.PISTON.1'));
    const info = await page.locator('#info').innerText();
    check('panel: tłok 1 pokazuje numer LFL104750L', info.includes('LFL104750L'), info.slice(0, 120).replace(/\n/g, ' | '));
    check('panel: funkcja części', /funkcja/i.test(info) && info.includes('korbowód'));
    check('panel: status QA D i źródło BOM (str. katalogu)', /Status QA\s*D/.test(info) && info.includes('SRC-RIMMER-CAT-2017'));

    // wtryskiwacz 1 – numer z przewodem (nadpisanie instancji)
    await page.evaluate(() => window.__twin.select('FUEL.INJECTOR.1'));
    const inj = await page.locator('#info').innerText();
    check('panel: wtryskiwacz 1 = MSC100610', inj.includes('MSC100610'));

    // blokada: głowica przed śrubami
    const blocked = await page.evaluate(() => window.__twin.removeUnit('U-HEAD'));
    check('blokada demontażu głowicy przy wkręconych śrubach', blocked.ok === false && blocked.blockers.includes('U-HEADBOLT-01'), blocked.reason);

    // kinematyka tłoka (układ silnika, mm)
    const kin = await page.evaluate(async () => {
      const t = window.__twin; const S = t.S; const out = {};
      const frame = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      S.playing = false;
      for (const a of [0, 90, 180]) { S.crankDeg = a; await frame(); out[a] = S.inst.get('ENG.PISTON.1').node.position.z; }
      return out;
    });
    check('tłok 1: GMP z = R + L = 189,45 mm', Math.abs(kin[0] - 189.45) < 1e-6, JSON.stringify(kin));
    check('tłok 1: DMP z = L − R = 100,55 mm (skok 88,9)', Math.abs(kin[180] - 100.55) < 1e-6 && Math.abs(kin[0] - kin[180] - 88.9) < 1e-6);

    // widok rozstrzelony + kolory statusu (zrzut do dokumentacji)
    await page.evaluate(() => { window.__twin.S.explode = 0.7; document.querySelector('#explode').value = 0.7;
      const sel = document.querySelector('#colorMode'); sel.value = 'status'; sel.dispatchEvent(new Event('change')); });
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(ART, 'viewer_exploded_status.png') });
    fs.copyFileSync(path.join(ART, 'viewer_exploded_status.png'), path.join(IMG, 'viewer_exploded_status.png'));
    await page.evaluate(() => { window.__twin.S.explode = 0; const sel = document.querySelector('#colorMode'); sel.value = 'material'; sel.dispatchEvent(new Event('change')); });

    // pełny demontaż i montaż
    const dis = await page.evaluate(async () => {
      const t = window.__twin; const seq = await t.fullDisassembly(0);
      const pos = new Map(seq.map((u, i) => [u, i]));
      const violations = seq.filter((u) => t.S.units[u].requires_removed.some((r) => !(pos.has(r) && pos.get(r) < pos.get(u))));
      return { n: seq.length, removed: t.S.removed.size, violations };
    });
    check(`pełny demontaż: ${N_REMOVABLE} zespołów (bez bloku)`, dis.n === N_REMOVABLE && dis.removed === N_REMOVABLE, JSON.stringify(dis));
    check('kolejność demontażu zgodna z zależnościami', dis.violations.length === 0, dis.violations.join(','));
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(ART, 'viewer_disassembled.png') });
    const asm = await page.evaluate(async () => { const t = window.__twin; const seq = await t.fullAssembly(0); return { n: seq.length, removed: t.S.removed.size }; });
    check(`pełny montaż: ${N_REMOVABLE} zespołów, nic nie zostało zdemontowane`, asm.n === N_REMOVABLE && asm.removed === 0, JSON.stringify(asm));

    // kontekst pojazdu
    await page.evaluate(() => window.__twin.setVehicle(true));
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(ART, 'viewer_vehicle_context.png') });
    await page.evaluate(() => window.__twin.setVehicle(false));
    await page.close();          // renderowanie programowe (bez GPU): dwie strony rysujące naraz wydłużały klatkę do kilku sekund

    // zrzuty do dokumentacji: osobna strona w rozdzielczości 2×, sam obszar widoku 3D, JPEG
    const ctx2 = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2 });
    const doc = await ctx2.newPage();
    doc.on('console', (m) => { if (m.type() === 'error') errors.push('(doc) ' + m.text()); });
    doc.on('pageerror', (e) => errors.push('(doc) pageerror: ' + e.message));
    await doc.goto(url);
    await doc.waitForFunction(() => window.__twin && window.__twin.ready, null, { timeout: 90000 });
    await doc.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));   // pierwsze klatki
    await doc.click('#ghost', { noWaitAfter: true });           // przezroczystość bloku i głowicy: wyłączona (bez nawigacji)
    await doc.waitForTimeout(600);
    const shot = async (name) => doc.screenshot({ path: path.join(IMG, name), type: 'jpeg', quality: 85, clip: await doc.locator('#c').boundingBox() });
    await shot('viewer_engine_solid.jpg');
    // góra silnika z góry i z przodu – ujęcie jak na zdjęciu komory silnika właściciela
    await doc.evaluate(() => { const t = window.__twin; t.camera.position.set(0.03, 1.30, 0.62); t.controls.target.set(0.03, 0.40, 0.02); t.controls.update(); });
    await doc.waitForTimeout(600);
    await shot('viewer_engine_top.jpg');
    const off = await doc.evaluate(async () => {
      const t = window.__twin; const res = [];
      for (const u of ['U-ENGINECOVER-SCREWS', 'U-ENGINECOVER', 'U-INTAKEHOSE', 'U-DUCT-SCREWS', 'U-DUCT', 'U-BREATHER', 'U-FILLERCAP', 'U-CAMCOVER-BOLTS', 'U-CAMCOVER']) res.push((await t.removeUnit(u, 0)).ok);
      t.camera.position.set(0.06, 0.66, 0.24); t.controls.target.set(-0.09, 0.37, 0.0); t.controls.update();
      return res;
    });
    check('dokumentacja: pokrywa wałka zdjęta zgodnie z zależnościami', off.every(Boolean), JSON.stringify(off));
    await doc.waitForTimeout(800);
    await shot('viewer_head_detail.jpg');
    await ctx2.close();

    check('brak błędów konsoli', errors.length === 0, errors.join(' || ').slice(0, 500));
  } catch (e) {
    check('wyjątek testu', false, String(e && e.stack || e));
  } finally {
    if (browser) await browser.close();
    srv.kill();
  }
  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.detail ? '  [' + r.detail + ']' : ''}`);
  console.log(`\n${results.length - failed}/${results.length} sprawdzeń zaliczonych`);
  fs.writeFileSync(path.join(ART, 'viewer_smoke_result.json'), JSON.stringify(results, null, 1));
  process.exit(failed ? 1 : 0);
})();
