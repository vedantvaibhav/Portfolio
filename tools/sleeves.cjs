// Photographs tools/sleeves.html. usage: node tools/sleeves.cjs OUTDIR (run from the repository root)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), out = process.argv[2], root = process.cwd();
const map = (u) => u === '/' ? 'tools/sleeves.html' : u.startsWith('/video-turn/') ? 'previews' + u : u.startsWith('/stickers/') ? 'stickers/chosen/' + path.basename(u) : null;
const s = http.createServer((q, r) => { const f = map(q.url); if (!f || !fs.existsSync(path.join(root, f))) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': f.endsWith('html') ? 'text/html' : f.endsWith('webp') ? 'image/webp' : 'image/png' }); r.end(fs.readFileSync(path.join(root, f))); }).listen(0, async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 900, height: 900 } }); await p.goto(`http://localhost:${s.address().port}/`, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
  for (const id of await p.$$eval('[id]', (e) => e.map((x) => x.id))) { await p.evaluate((i) => { document.body.style.background = 'transparent'; for (const e of document.querySelectorAll('.s,.l')) e.style.display = e.id === i ? '' : 'none'; }, id); await p.locator('#' + id).screenshot({ path: `${out}/${id}.png`, omitBackground: true }); }
  await b.close(); s.close();
});
