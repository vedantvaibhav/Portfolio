// Vedant in a jacket with a tape player clipped to the zip, his work beside him. The words are in content.js.
// His head is the turning head from the video; the jacket is one front picture that sways. Built by tools/jacket_rig.py and tools/clip_player.py.
{
  const CATS = [
    { id: 'product', name: 'Product', bg: '#a9c6ff', mid: '#7ba5fb', deep: '#2447d8', bpm: 92, chords: [[57, 60, 64, 67], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 65]] },
    { id: 'motion', name: 'Motion', bg: '#ffa9b4', mid: '#ff8290', deep: '#d81f3c', bpm: 112, chords: [[50, 57, 60, 65], [55, 59, 65, 69], [48, 55, 59, 64], [57, 60, 64, 67]] },
    { id: 'code', name: 'Code', bg: '#93e2c3', mid: '#63cda6', deep: '#0a6b50', bpm: 100, chords: [[52, 59, 62, 67], [48, 55, 59, 64], [55, 59, 62, 66], [50, 57, 60, 66]] },
    { id: 'me', name: 'Me', bg: '#ffd257', mid: '#fbb92f', deep: '#ff7a1f', bpm: 82, chords: [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]] },
  ];
  const REST = 17, SPAN = 82;                                              // how he sits, and how far his head goes
  const CLIP = { x: 658, y: 1212, size: .733, depth: 284 };              // the player on the jacket, in his picture's pixels

  const $ = (id) => document.getElementById(id), N = CATS.length, root = document.documentElement, body = document.body;
  const stage = $('stage'), canvas = $('scene'), ctx = canvas.getContext('2d'), flood = $('flood'), rack = $('rack'), machine = $('machine'), grab = $('grab');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, ease = (t) => t * t * (3 - 2 * t), span = (t, a, b) => clamp((t - a) / (b - a));
  const picture = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });

  let bust, P, rig, art = {}, eyes = null, grip = null;
  const frames = [], poses = [];
  let W = 0, H = 0, dpr = 1, wide = true, him, slots = [];
  let now = 0, change = null, waiting = null, side = 1, playing = true, held = 0;
  const head = { a: REST, v: 0 }, swing = { a: 0, v: 0 }, thump = { y: 0, v: 0 }, sag = { x: 0, v: 0 }, gaze = { x: 0, y: 0 }, mouse = { x: 0, y: 0, at: -1e9 }, lift = CATS.map(() => 0), over = CATS.map(() => 0);
  let reel = 0, beat = 0, along = 0, rush = 0, lastY = 0, open = null, spot = 0, show = null;                 // open: the project being read; show: a sticker to turn to

  // ---- the projects ----
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`), out = (u) => (/^(https?:|mailto:)/.test(u) ? esc(u) : '#');
  const card = (c, p) => `<li><a class="card" id="${c.id}-${esc(p.slug)}" href="#${c.id}/${esc(p.slug)}"><span class="pic">${COVERS[c.id][p.cover] ?? `<img src="${esc(p.cover)}" alt="" loading="lazy">`}</span><span class="t">${esc(p.name)} <i>${esc(p.year)}</i></span><span class="d">${esc(p.line)}</span></a></li>`;
  const M = SITE.me, me = () => `<div class="about">${M.about.map((s) => `<p>${esc(s)}</p>`).join('')}</div>
    <h3>${esc(M.face)}</h3><div class="stickers">${M.stickers.map((s, i) => `<button id="sticker-${i}" data-turn="${+s.turn}">${esc(s.name)}</button>`).join('')}</div>
    <h3>Where I have worked</h3><dl>${M.jobs.map(([w, n, x]) => `<div><dt>${esc(n)}</dt><dd>${esc(x)}</dd><dd>${esc(w)}</dd></div>`).join('')}</dl>
    <h3>${esc(M.hello)}</h3><div class="links">${SITE.links.map((l) => `<a href="${out(l.url)}">${esc(l.name)}</a>`).join('')}</div>`;
  $('name').textContent = SITE.name; $('line').textContent = SITE.line; $('sample').textContent = SITE.sample;
  $('work').innerHTML = CATS.map((c) => `<section id="${c.id}-work"><h2>${c.name}</h2>${c.id === 'me' ? me() : `<ul>${SITE.work[c.id].map((p) => card(c, p)).join('')}</ul>`}</section>`).join('');
  const sections = [...document.querySelectorAll('section')], page = $('project'), list = $('list');
  for (const b of document.querySelectorAll('.stickers button')) {                       // point at a sticker and he turns to show it
    let off = 0; const on = () => { clearTimeout(off); show = +b.dataset.turn; }, away = (ms) => { clearTimeout(off); off = setTimeout(() => { show = null; }, ms); };
    b.onclick = () => { on(); click(1500, .03); away(2600); }; b.onpointerenter = (e) => { if (e.pointerType !== 'touch') on(); }; b.onpointerleave = (e) => { if (e.pointerType !== 'touch') away(120); }; b.onfocus = () => { if (b.matches(':focus-visible')) on(); }; b.onblur = () => away(120);
  }
  // one project, in place of the list; its address is #category/slug
  const jump = (y) => { held = performance.now() + 250; scrollTo({ top: y, behavior: 'instant' }); lastY = scrollY; rush = 0; };
  function read(i, p) {
    if (!open) spot = scrollY; const c = CATS[i], all = CATS.flatMap((k) => (SITE.work[k.id] || []).map((q) => [k, q])), [nc, n] = all[(all.findIndex(([, q]) => q === p) + 1) % all.length];
    open = p; put(i); page.innerHTML = `<a class="back" id="back" href="#${c.id}">Back to ${c.name.toLowerCase()}</a><h2 id="project-name" tabindex="-1">${esc(p.name)}</h2><div class="pic">${COVERS[c.id][p.cover] ?? `<img src="${esc(p.cover)}" alt="">`}</div>
      <dl class="facts">${[['Role', p.role], ['With', p.with], ['Year', p.year]].filter((f) => f[1]).map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>
      ${p.story.map(([h, s]) => `<h3>${esc(h)}</h3><p>${esc(s)}</p>`).join('')}${p.link ? `<div class="links"><a href="${out(p.link)}">See it live</a></div>` : ''}
      <a class="next" id="next" href="#${nc.id}/${esc(n.slug)}"><span class="pic">${COVERS[nc.id][n.cover] ?? `<img src="${esc(n.cover)}" alt="">`}</span><span>Next<b>${esc(n.name)}</b></span></a>`;
    list.hidden = true; page.hidden = false; document.title = `${p.name}, ${SITE.name}`; jump(0); along = 0; $('project-name').focus({ preventScroll: true }); thump.v -= 90; swing.v += 200; click(1500, .03);
  }
  function shut() { if (!open) return; open = null; page.hidden = true; list.hidden = false; document.title = SITE.name; }
  function route(first) {
    const [id, slug] = decodeURIComponent(location.hash.slice(1)).split('/'), i = CATS.findIndex((c) => c.id === id), p = i >= 0 && slug && SITE.work[id]?.find((q) => q.slug === slug);
    if (p) { read(i, p); return; }
    const was = open; shut(); if (was) { const c = CATS.findIndex((k) => SITE.work[k.id]?.includes(was)), a = $(`${CATS[c].id}-${was.slug}`); jump(spot); if (where() !== c) a.scrollIntoView({ block: 'center', behavior: 'instant' }); put(c); held = performance.now() + 600; a.focus({ preventScroll: true }); }
    else if (i >= 0) { if (first) { sections[i].scrollIntoView({ behavior: 'instant' }); put(i); } else go(i); }
  }
  addEventListener('hashchange', () => route());
  const reach = () => (wide ? innerHeight * .42 : H + (innerHeight - H) * .35);
  function where() {                                                      // which category is being read, and how far through it
    if (open) { along = clamp(scrollY / Math.max(1, root.scrollHeight - innerHeight)); return now; } const y = reach(); let k = 0; sections.forEach((s, i) => { if (s.getBoundingClientRect().top <= y) k = i; });
    const r = sections[k].getBoundingClientRect(); along = clamp((y - r.top) / r.height); return k;
  }
  addEventListener('scroll', () => { rush += clamp(scrollY - lastY, -80, 80); lastY = scrollY; const k = where(); if (open) return; if (performance.now() > held) put(k); else held = Math.max(held, performance.now() + 160); }, { passive: true });
  function go(i) {
    i = (i + N) % N; if (open) { shut(); history.pushState(null, '', '#' + CATS[i].id); } put(i); held = performance.now() + 900;
    const top = i === 0 ? 0 : sections[i].getBoundingClientRect().top + scrollY - (wide ? 0 : H); scrollTo({ top, behavior: calm.matches ? 'instant' : 'smooth' });
  }

  // ---- changing the tape ----
  const tint = (el, c) => { for (const k of ['bg', 'mid', 'deep']) el.style.setProperty('--' + k, c[k]); };
  const shelve = () => [...rack.children].forEach((b, i) => { b.classList.toggle('away', change ? (i === change.to && !!change.gone) || (i === change.from && !change.back) : i === now); b.setAttribute('aria-pressed', i === (change ? change.to : now)); });
  function put(i) {
    if (change) { waiting = i; return; }
    if (i === now) return;
    wake(); side = -side;
    if (calm.matches || !P) { now = i; settle(); return; }
    change = { from: now, to: i, t0: performance.now(), done: {} }; shelve(); click(900, .05); hiss(.02);
  }
  function settle() {
    if (change) now = change.to; change = null; tint(root, CATS[now]); flood.style.clipPath = 'circle(0 at 50% 50%)'; shelve();
    if (waiting != null) { const w = waiting; waiting = null; put(w); }
  }
  const once = (k, f) => { if (!change.done[k]) { change.done[k] = 1; f(); } };
  // ---- where everything goes ----
  function measure() {
    wide = innerWidth > 960; dpr = Math.min(devicePixelRatio || 1, 2);
    if (!wide) root.style.setProperty('--sh', Math.round(clamp(innerHeight * .52, 330, 520)) + 'px');
    W = stage.clientWidth; H = stage.clientHeight; canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    if (!P) return;
    const tr = P.tape[2] / P.tape[3], L = clamp(W * .034, 20, 60);
    if (wide) {
      const tw = clamp(Math.min(W * .098, H * .17), 84, 168), fig = clamp(W * .45, 420, W * .55); root.style.setProperty('--rail', tw + 34 + 'px'); root.style.setProperty('--fig', fig + 'px');
      const h = Math.min(H * 1.03, fig * 1.7), step = Math.min(tw / tr + 26, (H - 60) / 4); him = { h, x: W - fig * .47, y: H - h * .955 };
      slots = CATS.map((_, i) => ({ x: L + tw / 2, y: H / 2 + (i - 1.5) * step, w: tw, rot: [-.05, .04, -.03, .06][i] }));
    } else {
      const cell = Math.min((W - 32 - 24) / 4, 130), row = cell / tr + 10, floor = H - row - 4, left = (W - cell * 4 - 24) / 2; him = { h: floor * 1.02, x: W / 2, y: floor * .012, cut: floor };
      slots = CATS.map((_, i) => ({ x: left + cell / 2 + i * (cell + 8), y: floor + row / 2, w: cell, rot: 0 }));
    }
    [...rack.children].forEach((b, i) => { const s = slots[i], h = s.w / tr; Object.assign(b.style, { left: s.x - s.w / 2 + 'px', top: s.y - h / 2 + 'px', width: s.w + 'px', height: Math.max(h, 44) + 'px' }); });
    const s = him.h / bust.h, X = him.x - bust.head.cx * bust.w * s, c = Math.max(52, 200 * s);
    Object.assign(machine.style, { left: X + CLIP.x * s - c / 2 + 'px', top: him.y + CLIP.y * s - c / 2 + 'px', width: c + 'px', height: c + 'px' });
    Object.assign(grab.style, { left: him.x - 330 * s + 'px', top: him.y + 'px', width: 660 * s + 'px', height: 1100 * s + 'px' });
  }

  // ---- drawing ----
  const nearest = (i) => { for (let d = 0; d < bust.count; d++) { if (frames[i - d]) return i - d; if (frames[i + d]) return i + d; } return -1; };
  function drawEyes(i) {
    const e = bust.eyes[i]; if (e?.length !== 2 || !eyes) return;
    let left = 1e9, right = 1e9, r = 1e9;
    for (const [, , cx, , er, [x0, x1]] of e) { r = Math.min(r, er); left = Math.min(left, cx - x0 - er * .5); right = Math.min(right, x1 - cx - er * .5); }
    const free = Math.min(clamp((i - bust.span[0]) / 5), clamp((bust.span[1] - i) / 5)), dx = gaze.x * Math.max(0, Math.min(.75 * r, gaze.x < 0 ? left : right)) * free, dy = gaze.y * r * (gaze.y < 0 ? .3 : .36) * free;
    for (const [w] of e) ctx.drawImage(eyes, w[0], w[1], w[2], w[3], w[4], w[5], w[2], w[3]);
    for (const [, p] of e) ctx.drawImage(eyes, p[0], p[1], p[2], p[3], p[4] + dx, p[5] + dy, p[2], p[3]);
  }
  // the white wire: from the ear cup over the collar, a loop past the player and up into its plug
  function wire(from, X, Y, s, dx, plug) {
    const at = (x, y) => [X + (x + dx) * s + sag.x, Y + y * s]; ctx.beginPath(); ctx.moveTo(...from);
    ctx.bezierCurveTo(from[0] + 13 * s + sag.x * .3, from[1] + 176 * s, ...at(787, 1000), ...at(795, 1169)); ctx.bezierCurveTo(...at(802, 1331), plug[0] + sag.x * .3, plug[1] + 185 * s, ...plug);
    ctx.lineCap = ctx.lineJoin = 'round'; ctx.save(); ctx.translate(4 * s, 9 * s); ctx.lineWidth = 11 * s; ctx.strokeStyle = '#0c0c0838'; ctx.stroke(); ctx.restore();
    ctx.lineWidth = Math.max(2.2, 7 * s); ctx.strokeStyle = '#bcbab4'; ctx.stroke(); ctx.lineWidth *= .6; ctx.strokeStyle = '#f8f7f3'; ctx.stroke();
  }
  function drawTape(i, u, from) {
    const b = P.tape, q = slots[i], [sx, sy, k] = from, e = ease(u), hop = Math.sin(Math.PI * Math.min(1, u * 1.02)), l = u === 1 ? lift[i] : 0, up = H * (wide ? .24 : .16);
    const x = lerp(sx, q.x, e), y = lerp(sy, q.y, e) - hop * up - l * q.w * .07, z = lerp(k, q.w / b[2], e) * (1 + .45 * hop + .05 * l), a = q.rot * (1 - l * .7) * e + hop * (i % 2 ? .5 : -.42);
    if (u > .2 && art.tape_shadow) { ctx.save(); ctx.globalAlpha = .7; ctx.translate(x + q.w * .02, y + q.w * (.05 + .05 * l + .1 * hop)); ctx.rotate(a); ctx.scale(z, z); ctx.drawImage(art.tape_shadow, -b[2] / 2 - 60, -b[3] / 2 - 60); ctx.restore(); }
    ctx.save(); ctx.translate(x, y); ctx.rotate(a); ctx.scale(z, z); ctx.drawImage(art['tape_' + CATS[i].id], -b[2] / 2, -b[3] / 2, b[2], b[3]); ctx.restore();
  }

  let last = 0;
  function tick(t) {
    requestAnimationFrame(tick);
    if (change && t - change.t0 > 1440) settle();
    const dt = Math.min(.04, (t - last) / 1000 || .016); last = t; const quiet = calm.matches, e = change ? t - change.t0 : 0, d = 1;
    rush *= Math.exp(-dt * 6);
    let aim = REST, old = 0, fresh = 0;
    if (change) {
      if (e < 1010) aim = side > 0 ? SPAN : -SPAN;
      old = span(e, 170, 660); fresh = 1 - span(e, 470, 930);
      if (e > 170) once('pop', () => { click(520, .08); thump.v += 260; swing.v += 420; }); if (e > 470) once('off', () => { change.gone = true; shelve(); }); if (old >= 1) once('home', () => { change.back = true; shelve(); });
      if (e > 930) {
        once('in', () => { click(260, .12); thump.v += 420; swing.v -= 520; tint(flood, CATS[change.to]); });
        const cx = him.x - bust.head.cx * bust.w * him.h / bust.h + CLIP.x * him.h / bust.h, cy = him.y + CLIP.y * him.h / bust.h, far = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy)); flood.style.clipPath = `circle(${(far * ease(span(e, 930, 1400))).toFixed(0)}px at ${cx.toFixed(0)}px ${cy.toFixed(0)}px)`;
      }
      if (e > 1080) once('shut', () => { click(1300, .1); thump.v += 160; });
    } else if (!quiet) aim = grip ? clamp(grip.a, -SPAN, SPAN) : show ?? (open ? 38 - along * 40 : REST + along * 30 - 12) - mouse.x * 5 - clamp(rush * .12, -16, 16);   // reading on turns him, bit by bit
    if (!quiet) for (let n = 0; n < 2; n++) {
      const h = dt / 2; head.v += ((aim - head.a) * (grip ? 260 : change ? 190 : 90) - head.v * (grip ? 28 : change ? 20 : 13)) * h; head.a += head.v * h;
      thump.v += (-thump.y * 900 - thump.v * 26) * h; thump.y += thump.v * h; sag.v += ((clamp(-head.v * .10, -70, 70) - sag.x) * 70 - sag.v * 6) * h; sag.x += sag.v * h; swing.v += (-swing.a * 190 - swing.v * 7 - head.v * .25) * h; swing.a += swing.v * h;
    } else head.a = grip ? clamp(grip.a, -SPAN, SPAN) : show ?? REST;
    for (let i = 0; i < N; i++) lift[i] = lerp(lift[i], over[i] && !change && i !== now ? 1 : 0, .22);
    if (playing && !change && !quiet) { reel += dt * 11; beat += dt * CATS[now].bpm / 60; }
    if (!him || !frames.some(Boolean)) return;
    let gx = 0, gy = 0;
    if (!quiet) {
      if (Math.abs(rush) > 14) { gx = -.7 * d; gy = clamp(rush / 60, -1, 1); }                                     // following the page as it moves
      else if (grip) { gx = clamp(-(grip.a - head.a) / 14, -1, 1); }
      else if (t - mouse.at > 4000) [gx, gy] = [[-.8 * d, .3], [0, 0], [-.6 * d, .7], [0, 0], [.5 * d, 0]][Math.floor(t / 1500) % 5];
      else { const dx = (mouse.x + 1) / 2 * W - him.x, dy = mouse.py - (him.y + him.h * .33), n = Math.hypot(dx, dy, him.h * .16); gx = dx / n; gy = dy / n; }
      if (change) { gx = clamp(-(aim - REST) / 20, -1, 1); gy = .1; }
    }
    gaze.x = lerp(gaze.x, gx, .3); gaze.y = lerp(gaze.y, gy, .3);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const nod = quiet || !playing ? 0 : Math.abs(Math.sin(Math.PI * beat)) ** 1.6, i = nearest(Math.round(clamp((head.a + 90) / 180) * (bust.count - 1))), s = him.h / bust.h, X = him.x - bust.head.cx * bust.w * s, Y = him.y, dip = nod * him.h * .008;
    // his shoulders follow the head a little
    const { poses: n, sway, box: [bx, by, bw, bh] } = rig.body, rad = Math.PI / 180, turn = clamp((head.a - REST * .3) * .2, -sway, sway), p = Math.round((turn + sway) / (2 * sway) * (n - 1)), at = -sway + 2 * sway * p / (n - 1), extra = -(Math.sin(turn * rad) - Math.sin(at * rad)) * 200, move = (depth) => -Math.sin(at * rad) * depth + extra;
    const cloth = (im, dx) => im && ctx.drawImage(im, X + (bx + dx) * s, Y + by * s + dip * .35, bw * s, bh * s);
    const c = CLIP.size, px = X + (CLIP.x + move(CLIP.depth)) * s, py = Y + CLIP.y * s + dip * .35 + thump.y * .3 * s, sa = quiet ? 0 : clamp(swing.a, -16, 16) * rad, cos = Math.cos(sa), sin = Math.sin(sa), hx = -118 * c * s, hy = -90 * c * s;   // it swings from its clip
    const spot = (x, y) => { const u = x * c * s - hx, v = y * c * s - hy; return [px + hx + u * cos - v * sin, py + hy + u * sin + v * cos]; }, plug = spot(50, 152), seat = [...spot(0, -10), 205 * c * s / P.tape[2]];
    const pad = [X + bust.pads[i][0] * s, Y + bust.pads[i][1] * s + dip], far = head.a < -6, line = () => wire(pad, X, Y, s, move(250), plug);
    ctx.save(); if (him.cut) { ctx.beginPath(); ctx.rect(0, 0, W, him.cut); ctx.clip(); }
    cloth(art.back, move(54)); if (far) line();
    ctx.save(); ctx.translate(X, Y + dip); ctx.scale(s, s); drawEyes(i); ctx.drawImage(frames[i], 0, 0, bust.w, bust.h); ctx.restore();
    cloth(poses[p] || poses[(n - 1) / 2], extra);
    if (far) { ctx.save(); ctx.beginPath(); ctx.rect(X + (606 + move(54)) * s, Y + 850 * s, W, H); ctx.clip(); line(); ctx.restore(); } else line();
    if (change && old > 0 && old < .16) drawTape(change.from, old, seat); if (change?.gone && fresh > 0 && fresh < .16) drawTape(change.to, fresh, seat);     // still behind the player
    const sheet = art['clip_' + (change ? (e < 170 ? CATS[change.from].id : e > 930 ? CATS[change.to].id : 'off') : CATS[now].id)], m = rig.clip;
    if (sheet) {
      const q = Math.round((at + sway) / (2 * sway) * (m.count - 1)), [w, h] = m.cell; ctx.save(); ctx.translate(px + hx, py + hy); ctx.rotate(sa); ctx.shadowColor = '#0c0c08a0'; ctx.shadowBlur = 16 * s * dpr; ctx.shadowOffsetX = 6 * s * dpr; ctx.shadowOffsetY = 13 * s * dpr;
      ctx.drawImage(sheet, q % m.cols * w, Math.floor(q / m.cols) * h, w, h, -hx - m.mid[0] * c * s, -hy - m.mid[1] * c * s, w * c * s, h * c * s); ctx.restore();
    }
    ctx.restore();
    for (let j = 0; j < N; j++) if (change ? (j !== change.from || old >= 1) && !(j === change.to && change.gone) : j !== now) drawTape(j, 1, seat);
    if (change && old >= .16 && old < 1) drawTape(change.from, old, seat); if (change?.gone && fresh >= .16) drawTape(change.to, fresh, seat);
  }

  // ---- sound, made here; off until asked for ----
  let ac = null, bus = null, on = false, step = 0, due = 0;
  const wake = () => { if (on && ac?.state === 'suspended') ac.resume(); };
  const noise = () => { const b = ac.createBuffer(1, ac.sampleRate * .3, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b; };
  function burst(at, len, vol, type, freq) { const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = ac.hush ||= noise(); f.type = type; f.frequency.value = freq; g.gain.setValueAtTime(vol, at); g.gain.exponentialRampToValueAtTime(.0001, at + len); s.connect(f).connect(g).connect(bus); s.start(at); s.stop(at + len); }
  function tone(at, freq, len, vol, type = 'triangle', to = freq) { const o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(freq, at); o.frequency.exponentialRampToValueAtTime(to, at + Math.min(len, .12)); g.gain.setValueAtTime(.0001, at); g.gain.linearRampToValueAtTime(vol, at + .008); g.gain.exponentialRampToValueAtTime(.0001, at + len); o.connect(g).connect(bus); o.start(at); o.stop(at + len); }
  function click(freq, vol) { if (on) { burst(ac.currentTime, .06, vol * 4, 'bandpass', freq * 2); tone(ac.currentTime, freq, .05, vol, 'square', freq / 3); } }
  function hiss(vol) { if (on) burst(ac.currentTime, .28, vol, 'highpass', 5000); }
  const hz = (m) => 440 * 2 ** ((m - 69) / 12);
  setInterval(() => {
    if (!on || !playing || change || document.hidden) { due = 0; return; }
    const T = CATS[now], q = 60 / T.bpm / 2; if (!due) { due = ac.currentTime + .06; step = 0; beat = Math.ceil(beat); }
    while (due < ac.currentTime + .18) {
      const n = step % 8, c = T.chords[Math.floor(step / 8) % 4], at = due + (n % 2 ? q * .16 : 0);
      if (n === 0 || n === 5) tone(at, 130, .22, .5, 'sine', 45);
      if (n === 2 || n === 6) burst(at, .13, .22, 'bandpass', 1900);
      burst(at, .035, n % 2 ? .05 : .09, 'highpass', 7500);
      if (n === 0 || n === 3) c.forEach((m, j) => tone(at + j * .012, hz(m + 12), q * 2.6, .055));
      if (n === 0 || n === 5) tone(at, hz(c[0] - 12), q * 1.7, .22, 'sine');
      due += q; step++;
    }
  }, 60);

  // ---- hands on ----
  rack.append(...CATS.map((t, i) => {
    const b = document.createElement('button'), s = document.createElement('span'); b.id = 'pick-' + t.id; b.setAttribute('aria-label', t.name + ' tape'); s.textContent = t.name; b.append(s); b.onclick = () => go(i);
    b.onpointerenter = (e) => { over[i] = e.pointerType !== 'touch'; }; b.onpointerleave = () => { over[i] = false; }; b.onfocus = () => { over[i] = b.matches(':focus-visible'); }; b.onblur = () => { over[i] = false; }; return b;
  }));
  machine.onclick = () => go((waiting ?? change?.to ?? now) + 1);
  $('play').onclick = (e) => { playing = !playing; wake(); click(700, .06); thump.v += 140; e.target.textContent = playing ? 'Pause' : 'Play'; e.target.setAttribute('aria-pressed', playing); };
  $('sound').onclick = (e) => {
    if (!ac) try { ac = new (window.AudioContext || window.webkitAudioContext)(); bus = ac.createDynamicsCompressor(); const g = ac.createGain(); g.gain.value = .5; bus.connect(g).connect(ac.destination); } catch { return; }
    on = !on; if (on) { ac.resume(); click(900, .06); } else ac.suspend(); e.target.textContent = on ? 'Sound on' : 'Sound off'; e.target.setAttribute('aria-pressed', on);
  };
  // take his head and turn it; let go and it springs back
  grab.onpointerdown = (e) => { if (change) return; grab.setPointerCapture(e.pointerId); grip = { x: e.clientX, from: head.a, a: head.a }; grab.classList.add('held'); wake(); };
  grab.onpointermove = (e) => { if (grip) { grip.a = grip.from - (e.clientX - grip.x) / (him.h * .30) * 90; swing.v += e.movementX * .8; } };
  grab.onpointerup = grab.onpointercancel = () => { grip = null; grab.classList.remove('held'); };
  machine.onpointerenter = () => { swing.v += 120; };
  addEventListener('keydown', (e) => { if (e.altKey || e.ctrlKey || e.metaKey) return; if (e.key === 'Escape' && open) { $('back').click(); return; } const k = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (k) { e.preventDefault(); go((waiting ?? change?.to ?? now) + k); } });
  addEventListener('pointermove', (e) => { if (e.pointerType === 'touch') return; mouse.x = e.clientX / innerWidth * 2 - 1; mouse.py = e.clientY; mouse.at = performance.now(); }, { passive: true });

  // ---- start ----
  const kit = innerWidth <= 960 && innerHeight * dpr < 2000 ? 'site/assets/small' : 'site/assets';                  // phones get lighter pictures
  history.scrollRestoration = 'manual'; tint(root, CATS[0]); tint(flood, CATS[0]); shelve(); measure(); route(true);
  (async () => {
    const [man, r] = await Promise.all(['scene', 'rig'].map(async (n) => (await fetch(`site/assets/${n}.json`)).json())), b = man.bust, pad = (n, k) => String(n).padStart(k, '0'), get = async (n) => { art[n] ||= await picture(`site/assets/${n}.webp`); };
    const load = async (i) => { const im = await picture(`${kit}/head/${pad(i, 3)}.webp`); if (im) { await im.decode?.().catch(() => {}); frames[i] = im; } }, sway = async (i) => { const im = await picture(`${kit}/body/${pad(i, 2)}.webp`); if (im) { await im.decode?.().catch(() => {}); poses[i] = im; } };
    const has = b.eyes.map((e, i) => e.length === 2 ? i : -1).filter((i) => i >= 0); b.span = [has[0], has.at(-1)]; const first = Math.round((REST + 90) / 180 * (b.count - 1)), mid = (r.body.poses - 1) / 2;
    [eyes] = await Promise.all([picture('site/assets/eyes.webp'), load(first), sway(mid), ...['back', 'clip_product', 'tape_shadow', ...CATS.map((c) => 'tape_' + c.id)].map(get)]);
    bust = b; rig = r; P = man.player; measure(); lastY = scrollY; if (!open) put(where()); root.dataset.seen = ''; requestAnimationFrame(tick); const rest = ['clip_off', ...CATS.map((c) => 'clip_' + c.id)].map(get);
    const todo = [...new Set([8, 4, 2, 1].flatMap((g) => Array.from({ length: Math.ceil(b.count / g) }, (_, i) => i * g)))].filter((i) => i !== first).map((i) => () => load(i)); todo.splice(12, 0, ...Array.from({ length: r.body.poses }, (_, i) => () => i !== mid && sway(i)));
    await Promise.all([...rest, ...Array.from({ length: 6 }, async () => { while (todo.length) await todo.shift()(); })]); root.dataset.ready = '';
  })();
  addEventListener('resize', measure);
}
