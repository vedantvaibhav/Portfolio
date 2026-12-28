// Vedant and his music: three mock-ups on one engine. A canvas draws him, the machine
// and whatever is in the air; words and buttons are ordinary page elements.
// Pictures come from tools/: headphones.py, walkman.py, turntable.py, sleeves.cjs, then pack_walkman.py.
{
  const CATS = [
    { id: 'product', name: 'Product', bg: '#a9c6ff', mid: '#7ba5fb', deep: '#2447d8', on: '#fff', bpm: 92, chords: [[57, 60, 64, 67], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 65]] },
    { id: 'motion', name: 'Motion', bg: '#ffa9b4', mid: '#ff8290', deep: '#d81f3c', on: '#fff', bpm: 112, chords: [[50, 57, 60, 65], [55, 59, 65, 69], [48, 55, 59, 64], [57, 60, 64, 67]] },
    { id: 'code', name: 'Code', bg: '#93e2c3', mid: '#63cda6', deep: '#0a6b50', on: '#fff', bpm: 100, chords: [[52, 59, 62, 67], [48, 55, 59, 64], [55, 59, 62, 66], [50, 57, 60, 66]] },
    { id: 'me', name: 'Me', bg: '#ffd257', mid: '#fbb92f', deep: '#ff7a1f', on: '#17171c', bpm: 82, chords: [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]] },
  ];
  // sample content, until the real projects are in
  const TRACKS = {
    product: ['First product', 'Second product', 'Third product'], motion: ['Launch film', 'Interface motion', 'Loops'],
    code: ['Web build', 'Tool', 'Experiment'], me: ['Who I am', 'Where I worked', 'Say hello'],
  };
  const VIEWS = ['poster', 'desk', 'record'], REST = 17;            // REST: at ease he looks a little towards the page

  const $ = (id) => document.getElementById(id), N = CATS.length;
  const stage = $('stage'), canvas = $('scene'), ctx = canvas.getContext('2d'), flood = $('flood'), rack = $('rack'), word = $('word'), machine = $('machine'), root = document.documentElement;
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t;
  const ease = (t) => t * t * (3 - 2 * t), span = (t, a, b) => clamp((t - a) / (b - a)), out = (t) => 1 - (1 - t) ** 3;
  const picture = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });

  let bust, P, R, art = {}, eyes = null, view = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'poster';
  const frames = [];
  let W = 0, H = 0, dpr = 1, wide = true, him, box, slots = [], crate = null, u1 = 1;

  // ---- state ----
  let now = 0, change = null, waiting = null, side = -1, playing = true, track = 0;
  const head = { a: REST, v: 0 }, thump = { y: 0, v: 0 }, sag = { x: 0, v: 0 }, gaze = { x: 0, y: 0 }, mouse = { x: 0, y: 0, at: -1e9 };
  const lift = CATS.map(() => 0), over = CATS.map(() => 0), deep = CATS.map((_, i) => i);
  let reel = 0, beat = 0, spin = 0, scratch = null, twist = 0;
  const isRecord = () => view === 'record';

  function tint(el, c) { for (const k of ['bg', 'mid', 'deep', 'on']) el.style.setProperty('--' + k, c[k]); }
  function words() {
    const t = CATS[now]; $('name').textContent = word.textContent = t.name;
    word.style.color = $('name').parentNode.style.color = ''; tint($('name').parentNode, t); word.style.setProperty('--deep', t.deep); fitWord();
    $('list').replaceChildren(...TRACKS[t.id].map((n, i) => {
      const [li, b, h, y, d] = ['li', 'button', 'b', 'span', 'em'].map((x) => document.createElement(x));
      h.textContent = n; y.textContent = t.id === 'me' ? '' : '20XX'; d.textContent = 'One line on what it was.';
      b.id = 'track-' + i; b.append(h, y, d); b.onclick = () => { track = i; click(1500, .03); thump.v -= 60; mark(); }; li.append(b); return li;
    })); mark();
  }
  const mark = () => $('list').querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-current', i === track));
  const shelve = () => [...rack.children].forEach((b, i) => {
    b.classList.toggle('away', change ? (i === change.to && !!change.gone) || (i === change.from && !change.back) : i === now); b.setAttribute('aria-pressed', i === (change ? change.to : now));
  });
  const order = (top) => { for (let i = 0; i < N; i++) deepTo[i] = (i - top + N) % N; };
  const deepTo = CATS.map((_, i) => i);

  // ---- changing the tape or the record ----
  function put(i) {
    i = (i + N) % N;
    if (change) { waiting = i; return; }
    if (i === now) return;
    wake(); side = -side;
    if (calm.matches || !R) { now = i; track = 0; order(now); settle(); return; }
    change = { from: now, to: i, t0: performance.now(), done: {} }; shelve(); click(900, .05); hiss(.02);
  }
  function settle() {
    if (change) now = change.to;
    change = null; tint(root, CATS[now]); flood.style.clipPath = 'circle(0 at 50% 50%)'; order(now); words(); shelve();
    if (waiting != null) { const w = waiting; waiting = null; put(w); }
  }
  const once = (k, f) => { if (!change.done[k]) { change.done[k] = 1; f(); } };
  function show(v) {
    view = v; waiting = null; if (change) settle(); stage.dataset.v = v; twist = 0;
    document.querySelectorAll('nav a').forEach((a) => a.hash === '#' + v ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
    machine.setAttribute('aria-label', v === 'record' ? 'Next record. Drag to scratch' : 'Next tape'); $('next').textContent = v === 'record' ? 'Next record' : 'Next tape';
    [...rack.children].forEach((b, i) => b.setAttribute('aria-label', CATS[i].name + (v === 'record' ? ' record' : ' tape'))); measure();
  }

  // ---- where everything goes ----
  let wordTop = 0, wordRoom = [0, 0];
  function fitWord() {
    if (view !== 'poster' || !W) return;
    ctx.save(); ctx.font = '400 100px "Caveat Brush"'; const w = ctx.measureText(word.textContent).width; ctx.restore();
    word.style.fontSize = Math.min(wordRoom[0] / w * 100, wordRoom[1] * 1.12) + 'px'; word.style.setProperty('--wt', wordTop + 'px');
  }
  function measure() {
    dpr = Math.min(devicePixelRatio || 1, 2); wide = innerWidth > 960;
    if (!bust) return;
    const ratio = P.size[0] / P.size[1], tr = P.tape[2] / P.tape[3], head0 = stage.querySelector('header');
    if (!wide) {
      const cell = (innerWidth - 32 - 24) / 4; root.style.setProperty('--row', Math.round(isRecord() ? cell + 14 : cell / tr + 14) + 'px');
      root.style.setProperty('--scene', Math.round(clamp(innerHeight * .54, 330, Math.min(innerWidth * 1.08, 620))) + 'px');
    }
    const r = stage.getBoundingClientRect(); W = r.width; H = r.height; canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    const L = parseFloat(getComputedStyle(head0).left) || 16, hb = head0.getBoundingClientRect().bottom - r.top; crate = null;
    if (wide && view === 'poster') {
      const h = H * 1.2; him = { h, x: W * .80, y: H * .012, cut: H };
      const w = Math.min(W * .27, H * .5); box = { w, x: W * .80 - h * .17 - w * .72, y: H - w / ratio * 1.03 };
      const end = box.x + w * .16 - 12; stage.style.setProperty('--tw', box.x + w * .13 - L + 'px'); const tw = Math.min((end - L) / 3.55, H * .27), y = H * .625; wordTop = hb + H * .01; wordRoom = [W * .70 - L, y - tw / tr * .42 - wordTop];
      slots = CATS.map((_, i) => ({ x: L + tw * .52 + i * (end - L - tw * 1.04) / 3, y: y + [6, -10, 8, -6][i] * H / 760, w: tw, rot: [-.13, .07, -.06, .12][i] }));
    } else if (wide && view === 'desk') {
      const T = H * .755, h = H * 1.13; stage.style.setProperty('--table', T + 'px'); him = { h, x: W * .81, y: H * .02, cut: T };
      const cw = clamp(W * .225, 230, 330), px = L + cw - W * .012, w = Math.min(W * .43, H * .80, W * .80 - px); stage.style.setProperty('--cw', cw + 'px'); stage.style.setProperty('--ct', Math.max(hb + 22, H * .30) + 'px');
      box = { w, x: px, y: T + H * .055 - w / ratio * .90 };
      const tw = Math.min(W * .16, H * .235); slots = CATS.map((_, i) => ({ x: lerp(L + tw * .5, W - L - tw * .5, i / 3), y: H - tw / tr * .57, w: tw, rot: [-.05, .03, -.03, .05][i] }));
    } else if (wide) {
      const h = H * 1.13; him = { h, x: W * .825, y: H * .02, cut: H }; stage.style.setProperty('--hx', W * .825 + 'px'); stage.style.setProperty('--hy', H * .40 + 'px'); stage.style.setProperty('--hd', H * 1.12 + 'px');
      const cw = Math.min(W * .26, H * .47), k = cw / 900, base = H - H * .035; crate = { x: L - cw * .02, y: base - 420 * k, k, w: cw };
      const s = cw * .845, room = base - hb - s - 22, peek = Math.min(s * .185, room / 3); slots = CATS.map(() => ({ x: crate.x + cw / 2, y: base - s / 2 - 420 * k * .15, w: s, rot: 0, peek }));
      const tx = crate.x + cw + W * .025, w = Math.min(W * .445, H * .80), rr = R.size[0] / R.size[1]; box = { w, x: tx - w * .02, y: H - w / rr * 1.0 };
      stage.style.setProperty('--tx', tx + 'px'); stage.style.setProperty('--tw', clamp(W * .27, 240, 380) + 'px');
    } else {
      const S = parseFloat(root.style.getPropertyValue('--scene')), top = hb + 6, floor = hb + S, cell = (W - 32 - 24) / 4, row = parseFloat(root.style.getPropertyValue('--row'));
      him = { h: (floor - top) * 1.2, x: W * (W < 560 ? .67 : .70), y: top, cut: floor };
      if (isRecord()) { const w = Math.min(W * .74, S * 1.02), rr = R.size[0] / R.size[1]; box = { w, x: W < 560 ? -w * .02 : W * .05, y: floor - w / rr * .93 }; }
      else { const w = Math.min(W * .56, S * .62); box = { w, x: W < 560 ? -w * .10 : W * .08, y: floor - w / ratio * .9 }; }
      stage.style.setProperty('--table', floor - S * .06 + 'px'); stage.style.setProperty('--hx', him.x + 'px'); stage.style.setProperty('--hy', top + him.h * .33 + 'px'); stage.style.setProperty('--hd', him.h * .98 + 'px');
      if (view === 'poster') { him.h = (floor - top) * 1.02; him.y = top + S * .17; } wordTop = top - S * .01; wordRoom = [W - 32, S * .40];
      slots = CATS.map((_, i) => ({ x: 16 + cell / 2 + i * (cell + 8), y: floor + row / 2 + 4, w: cell, rot: 0 }));
    }
    fitWord(); u1 = him.h;
    [...rack.children].forEach((b, i) => {                              // the pressable areas over the drawn tapes and sleeves
      const s = slots[i], h = isRecord() ? s.w : s.w / tr, d = crate ? deepTo[i] : 0, rr = rack.getBoundingClientRect(), hh = crate && d ? s.peek : h;
      Object.assign(b.style, { left: s.x - s.w / 2 - (rr.left - r.left) * (getComputedStyle(rack).position === 'static' ? 0 : 1) + 'px', top: s.y - h / 2 - (crate ? d * s.peek : 0) + 'px', width: s.w + 'px', height: Math.max(hh, crate ? 30 : 44) + 'px' });
    });
    const Q = isRecord() ? R : P, k = box.w / Q.size[0], b = isRecord() ? R.layers.deck : P.body;
    Object.assign(machine.style, { left: box.x + b[0] * k + 'px', top: box.y + b[1] * k + 'px', width: b[2] * k + 'px', height: b[3] * k + 'px' });
    const tip = $('tip'); Object.assign(tip.style, wide ? { left: stage.style.getPropertyValue('--tx'), top: box.y + b[1] * k - 14 + 'px' } : { left: '16px', top: Math.max(hb + 4, box.y + b[1] * k - 30) + 'px' }); tip.style.maxWidth = wide ? '9.5em' : W * .4 + 'px';
  }

  // ---- drawing him ----
  const nearest = (i) => { for (let d = 0; d < bust.count; d++) { if (frames[i - d]) return i - d; if (frames[i + d]) return i + d; } return -1; };
  function drawEyes(i) {
    const e = bust.eyes[i]; if (e?.length !== 2 || !eyes) return;
    let left = 1e9, right = 1e9, r = 1e9;
    for (const [, , cx, , er, [x0, x1]] of e) { r = Math.min(r, er); left = Math.min(left, cx - x0 - er * .5); right = Math.min(right, x1 - cx - er * .5); }
    const free = Math.min(clamp((i - bust.span[0]) / 5), clamp((bust.span[1] - i) / 5));
    const dx = gaze.x * Math.max(0, Math.min(.75 * r, gaze.x < 0 ? left : right)) * free, dy = gaze.y * r * (gaze.y < 0 ? .3 : .36) * free;
    for (const [w] of e) ctx.drawImage(eyes, w[0], w[1], w[2], w[3], w[4], w[5], w[2], w[3]);
    for (const [, p] of e) ctx.drawImage(eyes, p[0], p[1], p[2], p[3], p[4] + dx, p[5] + dy, p[2], p[3]);
  }
  function drawCord(i, s, X, Y) {
    const Q = isRecord() ? R : P, k = box.w / Q.size[0], [px, py] = bust.padsL[i], a = [X + px * s, Y + py * s], j = [box.x + Q.jack[0] * k, box.y + (Q.jack[1] + thump.y) * k], u = him.h, drop = Math.max(u * .10, (j[1] - a[1]) * .75);
    ctx.beginPath(); ctx.moveTo(...a); ctx.bezierCurveTo(a[0] - u * .035 + sag.x * .4, a[1] + drop, j[0] + u * .15 + sag.x, j[1] + (isRecord() ? -u * .03 : u * .05), ...j);
    ctx.lineCap = 'round'; ctx.lineWidth = Math.max(2.4, u * .0062); ctx.strokeStyle = '#1b1b20'; ctx.stroke(); ctx.lineWidth *= .3; ctx.strokeStyle = '#5a5a66'; ctx.stroke();
  }
  const layer = (Q, n, dy = 0) => { const p = Q.layers[n], im = art[n], k = box.w / Q.size[0]; if (im && p) ctx.drawImage(im, box.x + p[0] * k, box.y + (p[1] + dy) * k, p[2] * k, p[3] * k); };

  // ---- tapes ----
  function drawTape(i, u) {                                             // u: 0 in the player, 1 in its place on the page
    const k = box.w / P.size[0], b = P.tape, s = slots[i], sk = s.w / b[2], sx = box.x + (b[0] + b[2] / 2) * k, sy = box.y + (b[1] + b[3] / 2 + thump.y) * k;
    const e = ease(u), hop = Math.sin(Math.PI * Math.min(1, u * 1.02)), up = H * (wide ? .20 : .08), l = u === 1 ? lift[i] : 0;
    const x = lerp(sx, s.x, e), y = lerp(sy, s.y, e) - hop * up - l * s.w * .07, z = lerp(k, sk, e) * (1 + .2 * hop + .04 * l), a = lerp(0, s.rot * (1 - l * .7), e) + hop * (i % 2 ? .5 : -.42), sh = u > .02 && art.tape_shadow;
    if (sh) { ctx.save(); ctx.globalAlpha = .75; ctx.translate(x + s.w * .02, y + s.w * (.05 + .05 * l + .12 * hop)); ctx.rotate(a); ctx.scale(z, z); ctx.drawImage(sh, -b[2] / 2 - 60, -b[3] / 2 - 60); ctx.restore(); }
    ctx.save(); ctx.translate(x, y); ctx.rotate(a); ctx.scale(z, z); ctx.drawImage(art['tape_' + CATS[i].id], -b[2] / 2, -b[3] / 2, b[2], b[3]); ctx.restore();
  }

  // ---- records: the disc is one flat picture, laid on the platter or stood in its sleeve by its two axes ----
  const seatOf = () => { const k = box.w / R.size[0]; return [R.right[0] * k, R.right[1] * k, R.down[0] * k, R.down[1] * k, box.x + R.center[0] * k, box.y + (R.center[1] + thump.y) * k]; };
  const sleeveAt = (i) => { const s = slots[i], d = crate ? deep[i] : 0, hop = crate ? Math.sin(Math.PI * clamp(Math.abs(deepTo[i] - deep[i]) / 1.2)) : 0, z = 1 - d * .022; return { x: s.x, y: s.y - d * (s.peek || 0) - hop * s.w * .22 - lift[i] * s.w * (crate ? .07 : .06) + (1 - z) * s.w * .5, w: s.w * z, rot: crate ? [-.012, .016, -.02, .01][i] : 0 }; };
  function drawDisc(i, m, turn) {
    ctx.save(); ctx.transform(...m); ctx.drawImage(art.disc, -1, -1, 2, 2); ctx.rotate(turn);
    ctx.strokeStyle = 'rgba(255,255,255,.10)'; ctx.lineWidth = .006; for (const [r, a, b] of [[.62, 0, .5], [.80, 2.2, 2.7], [.88, 4, 4.3], [.48, 3.4, 4]]) { ctx.beginPath(); ctx.arc(0, 0, r, a, b); ctx.stroke(); }
    ctx.drawImage(art['label_' + CATS[i].id], -.335, -.335, .67, .67); ctx.restore();
  }
  function flight(i, u) {                                               // u: 0 on the platter, .55 above its sleeve, 1 inside it
    const a = seatOf(), s = sleeveAt(i), r = s.w * .475, above = [r, 0, 0, r, s.x, s.y - s.w * 1.02];
    if (u >= .55) { const v = ease((u - .55) / .45); return [r, 0, 0, r, s.x, lerp(above[5], s.y, v)]; }
    const v = ease(u / .55), m = a.map((q, j) => lerp(q, above[j], v)); m[5] -= Math.sin(Math.PI * v) * H * .10; return m;
  }
  function drawSleeve(i, disc) {
    const s = sleeveAt(i), im = art['sleeve_' + CATS[i].id]; if (disc) drawDisc(i, disc, 0); if (!im) return;
    ctx.save(); ctx.translate(s.x, s.y); ctx.rotate(s.rot); ctx.fillStyle = 'rgba(22,18,40,.20)'; ctx.fillRect(-s.w / 2 + s.w * .015, -s.w / 2 - s.w * .012, s.w, s.w); ctx.drawImage(im, -s.w / 2, -s.w / 2, s.w, s.w); ctx.restore();
  }

  // ---- every frame ----
  let last = 0;
  function tick(t) {
    requestAnimationFrame(tick);
    const rec = isRecord(), T = rec ? { flood: 1120, words: 1230, back: 1160, end: 1640 } : { flood: 930, words: 1080, back: 1010, end: 1440 };
    if (change && t - change.t0 > T.end) settle();
    const dt = Math.min(.04, (t - last) / 1000 || .016); last = t;
    const quiet = calm.matches, C = CATS[now], e = change ? t - change.t0 : 0;
    let aim = REST, old = 0, fresh = 0, door = 0, arm = 5;
    if (change) {
      if (e < T.back) aim = side > 0 ? 88 : -86;
      if (rec) {
        arm = e < 700 ? Math.round(5 * (1 - span(e, 0, 240))) : Math.round(5 * span(e, 1130, 1420)); old = span(e, 200, 760); fresh = 1 - span(e, 600, 1120);
        if (e > 480) once('off', () => { change.gone = true; order(change.to); shelve(); });
        if (e > 200) once('pop', () => { click(420, .06); thump.v += 120; });
      } else {
        door = e < 900 ? ease(span(e, 0, 230)) : 1 - span(e, 930, 1080); old = span(e, 170, 660); fresh = 1 - span(e, 470, 930);
        if (e > 170) once('pop', () => { click(520, .08); thump.v += 260; });
        if (e > 470) once('off', () => { change.gone = true; shelve(); });
      }
      if (old >= 1) once('home', () => { change.back = true; shelve(); });
      if (e > T.flood) {
        once('in', () => { click(260, .12); thump.v += rec ? 260 : 420; tint(flood, CATS[change.to]); });
        const cx = box.x + box.w * .45, cy = box.y + box.w * .35, far = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy)); flood.style.clipPath = `circle(${(far * ease(span(e, T.flood, T.flood + 480))).toFixed(0)}px at ${cx.toFixed(0)}px ${cy.toFixed(0)}px)`;
      }
      if (e > T.words) once('shut', () => { click(1300, .1); thump.v += 160; const keep = now; now = change.to; track = 0; words(); now = keep; });
    } else if (!quiet) aim = REST - mouse.x * 8;
    if (scratch || Math.abs(twist) > .5) aim = clamp(REST + twist, -88, 88);
    if (!scratch) twist *= Math.exp(-dt * 5);

    if (!quiet) for (let n = 0; n < 2; n++) {                            // springs: his head, the machine, the cord
      const h = dt / 2, k = change || scratch ? 190 : 120;
      head.v += ((aim - head.a) * k - head.v * (change || scratch ? 20 : 17)) * h; head.a += head.v * h;
      thump.v += (-thump.y * 900 - thump.v * 26) * h; thump.y += thump.v * h;
      sag.v += ((clamp(-head.v * .10, -70, 70) - sag.x) * 70 - sag.v * 6) * h; sag.x += sag.v * h;
    } else head.a = REST;
    for (let i = 0; i < N; i++) { lift[i] = lerp(lift[i], over[i] && !change && i !== now ? 1 : 0, .22); deep[i] = quiet ? deepTo[i] : Math.abs(deepTo[i] - deep[i]) < .004 ? deepTo[i] : lerp(deep[i], deepTo[i], 1 - Math.exp(-dt * 11)); }
    if (playing && !change && !quiet) { reel += dt * 11; beat += dt * C.bpm / 60; if (!scratch) spin += dt * 3.49; }

    let gx = 0, gy = 0;                                                  // eyes: the cursor, or where he is about to look
    if (!quiet && him) {
      if (t - mouse.at > 5000) [gx, gy] = [[-.5, .6], [0, 0], [-.8, .1], [0, 0], [.5, 0]][Math.floor(t / 1500) % 5];
      else { const dx = (mouse.x + 1) / 2 * W - him.x, dy = mouse.py - (him.y + him.h * .33), n = Math.hypot(dx, dy, him.h * .16); gx = dx / n; gy = dy / n; }
      if (change || scratch) { gx = clamp(-(aim - REST) / 20, -1, 1); gy = .1; }
    }
    gaze.x = lerp(gaze.x, gx, .3); gaze.y = lerp(gaze.y, gy, .3);

    if (!him || !frames.some(Boolean)) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const nod = quiet || !playing ? 0 : Math.abs(Math.sin(Math.PI * beat)) ** 1.6;
    const i = nearest(Math.round(clamp((head.a + 90) / 180) * (bust.count - 1))), s = him.h / bust.h, X = him.x - bust.head.cx * bust.w * s, Y = him.y + nod * him.h * .007, hidden = head.a > 5;
    if (hidden) drawCord(i, s, X, Y);
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, him.cut); ctx.clip(); ctx.translate(X, Y); ctx.scale(s, s); drawEyes(i); ctx.drawImage(frames[i], 0, 0, bust.w, bust.h); ctx.restore();
    if (!hidden) drawCord(i, s, X, Y);
    if (!art.body || !art.deck) return;
    if (!rec) {
      const laid = () => { for (let j = 0; j < N; j++) if (change ? (j !== change.from || old >= 1) && !(j === change.to && change.gone) : j !== now) drawTape(j, 1); };
      if (view !== 'desk') laid();
      layer(P, 'shadow'); layer(P, 'body', thump.y);
      if (!change) drawTape(now, 0); else { if (old < .02) drawTape(change.from, 0); if (fresh <= 0) drawTape(change.to, 0); }
      layer(P, 'reel_' + (Math.floor(reel) % 6), thump.y); layer(P, 'door_' + Math.round(door * 7), thump.y);
      if (view === 'desk') laid();
      if (change) { if (old >= .02 && old < 1) drawTape(change.from, old); if (fresh > 0 && change.gone) drawTape(change.to, fresh); }
      return;
    }
    const behind = {}, air = [];                                         // discs going in or out are drawn just behind their own sleeve
    layer(R, 'deck_shadow'); layer(R, 'deck', thump.y);
    if (!change) { drawDisc(now, seatOf(), spin); } else for (const [j, u] of [[change.from, old], [change.to, fresh]]) { if (u >= 1) continue; const m = flight(j, u); if (u <= 0) drawDisc(j, seatOf(), spin); else if (u >= .55) behind[j] = m; else air.push([j, m, u]); }
    layer(R, 'armsh_' + arm); layer(R, 'arm_' + arm, thump.y);
    const box9 = (n) => { const p = R.crate[n], c = crate; if (art[n]) ctx.drawImage(art[n], c.x + p[0] * c.k, c.y + p[1] * c.k, p[2] * c.k, p[3] * c.k); };
    if (crate) box9('crate_back');
    for (const j of [...deepTo.keys()].sort((a, b) => deepTo[b] - deepTo[a])) drawSleeve(j, behind[j]);
    if (crate) box9('crate_front');
    for (const [j, m, u] of air) drawDisc(j, m, spin + u);
  }

  // ---- sound, made here: clicks, scratches and a short groove for each category; off until asked for ----
  let ac = null, bus = null, on = false, step = 0, due = 0, rub = null;
  const wake = () => { if (on && ac?.state === 'suspended') ac.resume(); };
  const noise = () => { const b = ac.createBuffer(1, ac.sampleRate * .5, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b; };
  function burst(at, len, vol, type, freq) { const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = ac.hush ||= noise(); f.type = type; f.frequency.value = freq; g.gain.setValueAtTime(vol, at); g.gain.exponentialRampToValueAtTime(.0001, at + len); s.connect(f).connect(g).connect(bus); s.start(at); s.stop(at + len); }
  function tone(at, freq, len, vol, type = 'triangle', to = freq) { const o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(freq, at); o.frequency.exponentialRampToValueAtTime(to, at + Math.min(len, .12)); g.gain.setValueAtTime(.0001, at); g.gain.linearRampToValueAtTime(vol, at + .008); g.gain.exponentialRampToValueAtTime(.0001, at + len); o.connect(g).connect(bus); o.start(at); o.stop(at + len); }
  function click(freq, vol) { if (on) { burst(ac.currentTime, .06, vol * 4, 'bandpass', freq * 2); tone(ac.currentTime, freq, .05, vol, 'square', freq / 3); } }
  function hiss(vol) { if (on) burst(ac.currentTime, .28, vol, 'highpass', 5000); }
  function scrub(speed) {                                                // the sound of a hand on a record
    if (!on) return;
    if (!rub) { rub = { s: ac.createBufferSource(), f: ac.createBiquadFilter(), g: ac.createGain() }; rub.s.buffer = ac.hush ||= noise(); rub.s.loop = true; rub.f.type = 'bandpass'; rub.f.Q.value = 3; rub.g.gain.value = 0; rub.s.connect(rub.f).connect(rub.g).connect(bus); rub.s.start(); }
    rub.f.frequency.setTargetAtTime(300 + speed * 260, ac.currentTime, .01); rub.g.gain.setTargetAtTime(Math.min(.5, speed * .07), ac.currentTime, .01); rub.g.gain.setTargetAtTime(0, ac.currentTime + .06, .03);
  }
  const hz = (m) => 440 * 2 ** ((m - 69) / 12);
  setInterval(() => {
    if (!on || !playing || change || scratch || document.hidden) { due = 0; return; }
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
    const b = document.createElement('button'), s = document.createElement('span'); b.id = 'pick-' + t.id; s.textContent = t.name; b.append(s); b.onclick = () => put(i);
    b.onpointerenter = (e) => { over[i] = e.pointerType !== 'touch'; }; b.onpointerleave = () => { over[i] = false; }; b.onfocus = () => { over[i] = b.matches(':focus-visible'); }; b.onblur = () => { over[i] = false; }; return b;
  }));
  const head2 = () => waiting ?? change?.to ?? now;
  $('next').onclick = () => put(head2() + 1);
  let dragged = false; machine.onclick = () => { if (!dragged) put(head2() + 1); dragged = false; };
  const angle = (e) => {                                                 // where on the record the finger is, with the tilt taken out
    const r = stage.getBoundingClientRect(), [a, b, c, d, x, y] = seatOf(), px = e.clientX - r.left - x, py = e.clientY - r.top - y, q = a * d - b * c, u = (px * d - py * c) / q, v = (py * a - px * b) / q; return { a: Math.atan2(v, u), r: Math.hypot(u, v) };
  };
  machine.onpointerdown = (e) => { dragged = false; if (!isRecord() || change || !R || !him) return; const p = angle(e); if (p.r > 1.05) return; scratch = { a: p.a, sum: 0, t: performance.now() }; machine.setPointerCapture(e.pointerId); };
  machine.onpointermove = (e) => {
    if (!scratch) return; const p = angle(e), t = performance.now(); let d = p.a - scratch.a; d = Math.atan2(Math.sin(d), Math.cos(d)); scratch.a = p.a; scratch.sum += Math.abs(d); spin += d;
    twist = clamp(twist - d * 57.3 * .85, -105, 71); if (scratch.sum > .06) dragged = true; scrub(Math.abs(d) / Math.max(.008, (t - scratch.t) / 1000)); scratch.t = t;
  };
  machine.onpointerup = machine.onpointercancel = () => { scratch = null; };
  $('play').onclick = (e) => { playing = !playing; wake(); click(700, .06); thump.v += 140; e.target.textContent = playing ? 'Pause' : 'Play'; e.target.setAttribute('aria-pressed', playing); };
  $('sound').onclick = (e) => {
    if (!ac) try { ac = new (window.AudioContext || window.webkitAudioContext)(); bus = ac.createDynamicsCompressor(); const g = ac.createGain(); g.gain.value = .5; bus.connect(g).connect(ac.destination); } catch { return; }
    on = !on; if (on) { ac.resume(); click(900, .06); } else ac.suspend(); e.target.textContent = on ? 'Sound on' : 'Sound off'; e.target.setAttribute('aria-pressed', on);
  };
  addEventListener('keydown', (e) => { if (e.metaKey || e.ctrlKey || e.altKey) return; if (e.key === 'ArrowRight') put(head2() + 1); else if (e.key === 'ArrowLeft') put(head2() - 1); });
  addEventListener('hashchange', () => { const v = location.hash.slice(1); if (VIEWS.includes(v)) show(v); });
  addEventListener('pointermove', (e) => { if (e.pointerType === 'touch') return; mouse.x = e.clientX / innerWidth * 2 - 1; mouse.py = e.clientY - stage.getBoundingClientRect().top; mouse.at = performance.now(); }, { passive: true });

  // ---- start ----
  tint(root, CATS[now]); tint(flood, CATS[now]); words(); shelve(); show(view);
  (async () => {
    const man = await (await fetch('assets/scene.json')).json(), b = man.bust;
    const load = async (i) => { const im = await picture(`assets/bust/${String(i).padStart(3, '0')}.webp`); if (im) { await im.decode?.().catch(() => {}); frames[i] = im; } };
    const get = async (n) => { art[n] ||= await picture(`assets/${n}.webp`); };
    const has = b.eyes.map((e, i) => e.length === 2 ? i : -1).filter((i) => i >= 0); b.span = [has[0], has.at(-1)];
    const first = Math.round((REST + 90) / 180 * (b.count - 1)), tapes = [...Object.keys(man.player.layers).filter((n) => !/^(reel|door)_[1-9]/.test(n)), 'tape_shadow'], recs = ['deck', 'deck_shadow', 'arm_5', 'armsh_5', 'disc', 'crate_back', 'crate_front', ...CATS.flatMap((c) => ['sleeve_' + c.id, 'label_' + c.id])];
    [eyes] = await Promise.all([picture('assets/eyes.webp'), load(first), ...[...tapes, ...recs].map(get)]);
    bust = b; P = man.player; R = man.record; measure(); requestAnimationFrame(tick);
    [...Object.keys(P.layers), ...Object.keys(R.layers)].forEach(get);
    // a few frames right across the turn first, then the ones between, so an early change already works
    const todo = [...new Set([8, 4, 2, 1].flatMap((g) => Array.from({ length: Math.ceil(b.count / g) }, (_, i) => i * g)))].filter((i) => i !== first);
    await Promise.all(Array.from({ length: 6 }, async () => { while (todo.length) await load(todo.shift()); })); root.dataset.ready = '';
  })();
  new ResizeObserver(measure).observe(stage); addEventListener('resize', measure); document.fonts?.ready.then(measure);
}
