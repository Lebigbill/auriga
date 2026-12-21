const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 400, height: 300 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('http://127.0.0.1:8765/index.html'); await p.waitForFunction(() => window.__dbg, null, { timeout: 120000 });
  const r = await p.evaluate(() => {
    const H = __dbg.HORSE, g = H.geometry(false), a = n => g.attributes[n] ? { size: g.attributes[n].itemSize, data: Array.from(g.attributes[n].array) } : null;
    return { J: H.J, defs: H.SK.defs.map(d => [d.name, d.parent]), HU: H.HU, HV: H.HV, POLL: H.POLL, attrs: Object.keys(g.attributes),
      pos: a('position'), nor: a('normal'), si: a('skinIndex'), sw: a('skinWeight'), col: a('color'), aux: a('aux'), tan: a('tangent'), ao: a('ao'), index: Array.from(g.index.array), groups: g.groups };
  });
  fs.writeFileSync('horse_proc.json', JSON.stringify(r)); console.log(r.attrs, r.pos.data.length / 3, r.index.length / 3, r.groups);
  await b.close();
})();
