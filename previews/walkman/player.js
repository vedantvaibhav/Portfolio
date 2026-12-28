// Vedant and his tape player. One canvas draws him, the cord, the player and any
// tape in the air; the words, the shelf and the keys are ordinary page elements.
// Pictures come from tools/headphones.py, tools/walkman.py and tools/pack_walkman.py.
{
  const TAPES = [
    { id: 'product', name: 'Product', bg: '#a9c6ff', bpm: 92, chords: [[57, 60, 64, 67], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 65]] },
    { id: 'motion', name: 'Motion', bg: '#ffa9b4', bpm: 112, chords: [[50, 57, 60, 65], [55, 59, 65, 69], [48, 55, 59, 64], [57, 60, 64, 67]] },
    { id: 'code', name: 'Code', bg: '#93e2c3', bpm: 100, chords: [[52, 59, 62, 67], [48, 55, 59, 64], [55, 59, 62, 66], [50, 57, 60, 66]] },
    { id: 'me', name: 'Me', bg: '#ffd257', bpm: 82, chords: [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]] },
  ];
  // sample content, until the real projects are in
  const TRACKS = {
    product: ['First product', 'Second product', 'Third product'], motion: ['Launch film', 'Interface motion', 'Loops'],
    code: ['Web build', 'Tool', 'Experiment'], me: ['Who I am', 'Where I have worked', 'Say hello'],
  };

  const $ = (id) => document.getElementById(id);
  const stage = $('stage'), canvas = $('scene'), ctx = canvas.getContext('2d'), flood = $('flood'), shelf = $('shelf'), root = document.documentElement;
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t;
  const ease = (t) => t * t * (3 - 2 * t), span = (t, a, b) => clamp((t - a) / (b - a));
  const picture = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });

  let man, bust, P, art = {}, eyes = null;
  const frames = [];
  let W = 0, H = 0, dpr = 1, wide = true, him, box, slots = [];

  // ---- state ----
  let now = Math.max(0, TAPES.findIndex((t) => '#' + t.id === location.hash));   // the tape in the player
  let change = null, waiting = null, side = -1, playing = true, track = 0;
  const head = { a: -3, v: 0 }, thump = { y: 0, v: 0 }, sag = { x: 0, v: 0 }, gaze = { x: 0, y: 0 }, mouse = { x: 0, y: 0, at: -1e9 };
  let reel = 0, beat = 0;

  function words() {
    const t = TAPES[now];
    $('name').textContent = t.name;
    $('list').replaceChildren(...TRACKS[t.id].map((n, i) => {
      const li = document.createElement('li'), b = document.createElement('button'), h = document.createElement('b'), y = document.createElement('span'), d = document.createElement('em');
      h.textContent = n; y.textContent = t.id === 'me' ? '' : '20XX'; d.textContent = 'One line on what it was and what I did.';
      b.id = 'track-' + i; b.append(h, y, d); b.setAttribute('aria-current', i === track); b.onclick = () => { track = i; click(1500, .03); thump.v -= 60; mark(); };
      li.append(b); return li;
    }));
  }
  const mark = () => $('list').querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-current', i === track));
  const shelve = () => [...shelf.children].forEach((b, i) => {
    const out = change ? (i === change.to && change.gone) || (i === change.from && !change.back) : i === now;
    b.classList.toggle('away', out); b.setAttribute('aria-pressed', i === (change ? change.to : now));
  });

  // ---- changing the tape ----
  function put(i) {
    i = (i + TAPES.length) % TAPES.length;
    if (change) { waiting = i; return; }
    if (i === now) return;
    wake(); side = -side;
    if (calm.matches || !P) { now = i; track = 0; settle(); return; }
    change = { from: now, to: i, t0: performance.now(), done: {} };
    shelve(); click(900, .05); hiss(.02);
  }
  function settle() {
    change = null; stage.style.setProperty('--bg', TAPES[now].bg); document.body.style.setProperty('--bg', TAPES[now].bg); flood.style.clipPath = 'circle(0 at 50% 50%)';
    words(); shelve(); try { history.replaceState(null, '', '#' + TAPES[now].id); } catch {}
    if (waiting != null) { const w = waiting; waiting = null; put(w); }
  }
  const once = (k, f) => { if (!change.done[k]) { change.done[k] = 1; f(); } };

  // ---- sizes ----
  function measure() {
    dpr = Math.min(devicePixelRatio || 1, 2); wide = innerWidth > 960;
    const vh = innerHeight;
    if (!wide) root.style.setProperty('--scene', Math.round(clamp(vh * .56, 340, Math.min(innerWidth * 1.12, 640))) + 'px');
    const r = stage.getBoundingClientRect(); W = r.width; H = r.height;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    const s0 = shelf.getBoundingClientRect(), hd = stage.querySelector('header').getBoundingClientRect();
    if (!bust) return;
    const ratio = P.size[0] / P.size[1];
    if (wide) {
      const h = H * 1.13; him = { h, x: W * .485, y: H * .015 };
      const w = Math.min(W * .30, H * .54); box = { w, x: Math.min(W * .485 + h * .035, s0.left - r.left - w * .985), y: H - w / ratio - H * .01, cut: H };
    } else {
      const top = hd.bottom - r.top + 4, floor = s0.top - r.top - 10, room = floor - top;
      him = { h: room * 1.24, x: W * .42, y: top }; const w = Math.min(W * .55, room * .58); box = { w, x: Math.min(W - w * 1.03, W * .42 + room * .02), y: floor - w / ratio * .93, cut: floor };
    }
    slots = [...shelf.children].map((b) => { const q = b.getBoundingClientRect(), k = Math.min(q.width / P.tape[2], q.height / P.tape[3]); return { x: q.left - r.left + q.width / 2, y: q.top - r.top + q.height / 2, k }; });
    const k = box.w / P.size[0], b = P.body; Object.assign($('player').style, { left: box.x + b[0] * k + 'px', top: box.y + b[1] * k + 'px', width: b[2] * k + 'px', height: b[3] * k + 'px' });
  }

  // ---- drawing ----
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
  function drawCord(i, s, X, Y, k) {                  // from the pad on the right of the picture down to the player's socket
    const [px, py] = bust.pads[i], a = [X + px * s, Y + py * s], j = [box.x + P.jack[0] * k, box.y + (P.jack[1] + thump.y) * k], u = him.h;
    ctx.beginPath(); ctx.moveTo(...a);
    ctx.bezierCurveTo(a[0] + sag.x * .4, a[1] + u * .22, j[0] + u * .19 + sag.x, j[1] - u * .16, j[0] + u * .10 + sag.x * .6, j[1] - u * .012);
    ctx.quadraticCurveTo(j[0] + u * .06, j[1] + u * .012, j[0], j[1]);
    ctx.lineCap = 'round'; ctx.lineWidth = Math.max(2.4, u * .0062); ctx.strokeStyle = '#1b1b20'; ctx.stroke(); ctx.lineWidth *= .3; ctx.strokeStyle = '#5a5a66'; ctx.stroke();
  }
  function drawTape(i, u) {                           // u: 0 in the player, 1 on the shelf
    const k = box.w / P.size[0], b = P.tape, sx = box.x + (b[0] + b[2] / 2) * k, sy = box.y + (b[1] + b[3] / 2 + thump.y) * k, s = slots[i];
    const e = ease(u), hop = Math.sin(Math.PI * Math.min(1, u * 1.02)), up = wide ? H * .20 : H * .10;
    const x = lerp(sx, s.x, e), y = lerp(sy, s.y, e) - hop * up, z = lerp(k, s.k, e) * (1 + .22 * hop), im = art['tape_' + TAPES[i].id];
    ctx.save(); ctx.translate(x, y); ctx.rotate(hop * (i % 2 ? .5 : -.42)); ctx.scale(z, z); ctx.drawImage(im, -b[2] / 2, -b[3] / 2, b[2], b[3]); ctx.restore();
  }

  let last = 0;
  function tick(t) {
    requestAnimationFrame(tick);
    const dt = Math.min(.04, (t - last) / 1000 || .016); last = t;
    if (change && t - change.t0 > 1440) settle();
    const quiet = calm.matches, T = TAPES[now];
    let door = 0, aim = -3, old = null, fresh = null, seat = now;
    if (change) {
      const e = t - change.t0;
      door = e < 900 ? ease(span(e, 0, 230)) : 1 - span(e, 930, 1080);
      if (e < 1010) aim = side * 88;
      old = span(e, 170, 660); fresh = 1 - span(e, 470, 930); seat = null;
      if (e > 170) once('pop', () => { click(520, .08); thump.v += 260; });
      if (e > 470) once('off', () => { change.gone = true; shelve(); });
      if (old >= 1) once('home', () => { change.back = true; shelve(); });
      if (e > 930) once('in', () => { click(260, .12); thump.v += 420; flood.style.background = TAPES[change.to].bg; });
      if (e > 930) { const cx = box.x + box.w * .5, cy = box.y + box.w * .4, R = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy)); flood.style.clipPath = `circle(${(R * ease(span(e, 930, 1420))).toFixed(0)}px at ${cx.toFixed(0)}px ${cy.toFixed(0)}px)`; }
      if (e > 1080) once('shut', () => { click(1300, .1); thump.v += 200; now = change.to; track = 0; words(); });
    } else if (!quiet) aim = -3 - mouse.x * 9;

    // springs: his head, the player, the cord
    if (!quiet) for (let n = 0; n < 2; n++) {
      const h = dt / 2, stiff = change ? 190 : 120;
      head.v += ((aim - head.a) * stiff - head.v * (change ? 20 : 17)) * h; head.a += head.v * h;
      thump.v += (-thump.y * 900 - thump.v * 26) * h; thump.y += thump.v * h;
      sag.v += ((clamp(-head.v * .10, -70, 70) - sag.x) * 70 - sag.v * 6) * h; sag.x += sag.v * h;
    }
    if (playing && !change && !quiet) { reel += dt * 11; beat += dt * T.bpm / 60; }
    // eyes: the cursor, or a tape in the air, or the next place he is about to look
    let gx = 0, gy = 0;
    if (!quiet && him) {
      const ex = him.x, ey = him.y + him.h * .33; let tx = mouse.x * W / 2 + W / 2, ty = (mouse.y + 1) * H / 2;
      if (t - mouse.at > 5000) { const g = [[0, 0], [.7, .8], [0, 0], [-.9, .3], [0, 0]][Math.floor(t / 1500) % 5]; gx = g[0]; gy = g[1]; }
      else { const n = Math.hypot(tx - ex, ty - ey, him.h * .16); gx = (tx - ex) / n; gy = (ty - ey) / n; }
      if (change) { gx = clamp(-aim / 20, -1, 1); gy = .1; }
    }
    gaze.x = lerp(gaze.x, gx, .3); gaze.y = lerp(gaze.y, gy, .3);

    if (!bust || !frames.some(Boolean)) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const nod = quiet ? 0 : Math.pow(Math.abs(Math.sin(Math.PI * beat)), 1.6) * (playing ? 1 : 0), k = box.w / P.size[0];
    const i = nearest(Math.round(clamp((head.a + 90) / 180) * (bust.count - 1))), s = him.h / bust.h, X = him.x - bust.head.cx * bust.w * s, Y = him.y + nod * him.h * .007;
    const front = bust.pads[i][2];
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, box.cut); ctx.clip();      // on a phone he stops at the shelf
    if (!front) drawCord(i, s, X, Y, k);
    ctx.save(); ctx.translate(X, Y); ctx.scale(s, s); drawEyes(i); ctx.drawImage(frames[i], 0, 0, bust.w, bust.h); ctx.restore();
    ctx.restore();
    if (front) drawCord(i, s, X, Y, k);
    if (!art.body) return;
    const layer = (n, dx = 0, dy = 0) => { const p = P.layers[n], im = art[n]; if (im) ctx.drawImage(im, box.x + (p[0] + dx) * k, box.y + (p[1] + dy + thump.y) * k, p[2] * k, p[3] * k); };
    layer('shadow'); layer('body');
    if (seat != null) drawTape(seat, 0); else { if (old < .02) drawTape(change.from, 0); if (fresh <= 0) drawTape(change.to, 0); }
    layer('reel_' + (Math.floor(reel) % 6)); layer('door_' + Math.round(door * 7));
    if (seat == null) { if (old >= .02 && old < 1) drawTape(change.from, old); if (fresh > 0 && change.gone) drawTape(change.to, fresh); }
  }

  // ---- sound, made here: tape-deck clicks and a short groove for each tape; off until asked for ----
  let ac = null, out = null, on = false, step = 0, due = 0;
  const wake = () => { if (on && ac?.state === 'suspended') ac.resume(); };
  const noise = () => { const b = ac.createBuffer(1, ac.sampleRate * .3, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b; };
  function burst(at, len, vol, type, freq) { const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(); s.buffer = ac.hush ||= noise(); f.type = type; f.frequency.value = freq; g.gain.setValueAtTime(vol, at); g.gain.exponentialRampToValueAtTime(.0001, at + len); s.connect(f).connect(g).connect(out); s.start(at); s.stop(at + len); }
  function tone(at, freq, len, vol, type = 'triangle', to = freq) { const o = ac.createOscillator(), g = ac.createGain(); o.type = type; o.frequency.setValueAtTime(freq, at); o.frequency.exponentialRampToValueAtTime(to, at + Math.min(len, .12)); g.gain.setValueAtTime(.0001, at); g.gain.linearRampToValueAtTime(vol, at + .008); g.gain.exponentialRampToValueAtTime(.0001, at + len); o.connect(g).connect(out); o.start(at); o.stop(at + len); }
  function click(freq, vol) { if (on) { burst(ac.currentTime, .06, vol * 4, 'bandpass', freq * 2); tone(ac.currentTime, freq, .05, vol, 'square', freq / 3); } }
  function hiss(vol) { if (on) burst(ac.currentTime, .28, vol, 'highpass', 5000); }
  const hz = (m) => 440 * 2 ** ((m - 69) / 12);
  setInterval(() => {
    if (!on || !playing || change || document.hidden) { due = 0; return; }
    const T = TAPES[now], q = 60 / T.bpm / 2; if (!due) { due = ac.currentTime + .06; step = 0; beat = Math.ceil(beat); }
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
  shelf.append(...TAPES.map((t, i) => {
    const b = document.createElement('button'), im = new Image(), s = document.createElement('span');
    b.id = 'tape-' + t.id; b.setAttribute('aria-label', t.name + ' tape'); im.alt = ''; im.src = `assets/tape_${t.id}.webp`; s.textContent = t.name; b.append(im, s); b.onclick = () => put(i); return b;
  }));
  $('next').onclick = $('player').onclick = () => put((waiting ?? change?.to ?? now) + 1);
  $('prev').onclick = () => put((waiting ?? change?.to ?? now) - 1);
  $('play').onclick = (e) => { playing = !playing; wake(); click(700, .06); thump.v += 140; e.target.textContent = playing ? 'Pause' : 'Play'; e.target.setAttribute('aria-pressed', playing); };
  $('sound').onclick = (e) => {
    if (!ac) try { ac = new (window.AudioContext || window.webkitAudioContext)(); out = ac.createDynamicsCompressor(); const g = ac.createGain(); g.gain.value = .5; out.connect(g).connect(ac.destination); } catch { return; }
    on = !on; if (on) { ac.resume(); click(900, .06); } else ac.suspend();
    e.target.textContent = on ? 'Sound on' : 'Sound off'; e.target.setAttribute('aria-pressed', on);
  };
  addEventListener('keydown', (e) => { if (e.metaKey || e.ctrlKey || e.altKey) return; if (e.key === 'ArrowRight') $('next').click(); else if (e.key === 'ArrowLeft') $('prev').click(); });
  addEventListener('hashchange', () => { const i = TAPES.findIndex((t) => '#' + t.id === location.hash); if (i >= 0) put(i); });
  addEventListener('pointermove', (e) => { if (e.pointerType === 'touch') return; mouse.x = e.clientX / innerWidth * 2 - 1; mouse.y = e.clientY / innerHeight * 2 - 1; mouse.at = performance.now(); }, { passive: true });

  // ---- start ----
  stage.style.setProperty('--bg', TAPES[now].bg); document.body.style.setProperty('--bg', TAPES[now].bg); words(); shelve(); measure();
  (async () => {
    man = await (await fetch('assets/scene.json')).json(); P = man.player; shelf.style.setProperty('--ratio', P.tape[2] / P.tape[3]);
    const b = man.bust, load = async (i) => { const im = await picture(`assets/bust/${String(i).padStart(3, '0')}.webp`); if (im) { await im.decode?.().catch(() => {}); frames[i] = im; } };
    const has = b.eyes.map((e, i) => e.length === 2 ? i : -1).filter((i) => i >= 0); b.span = [has[0], has.at(-1)];
    const first = Math.round((head.a + 90) / 180 * (b.count - 1));
    [eyes] = await Promise.all([picture('assets/eyes.webp'), load(first), ...Object.keys(P.layers).filter((n) => !/^(reel|door)_[1-9]/.test(n)).map(async (n) => { art[n] = await picture(`assets/${n}.webp`); })]);
    bust = b; measure(); requestAnimationFrame(tick);
    Object.keys(P.layers).filter((n) => !art[n]).forEach(async (n) => { art[n] = await picture(`assets/${n}.webp`); });
    // a few frames right across the turn first, then the ones between, so an early change already works
    const todo = [...new Set([8, 4, 2, 1].flatMap((g) => Array.from({ length: Math.ceil(b.count / g) }, (_, i) => i * g)))].filter((i) => i !== first);
    await Promise.all(Array.from({ length: 6 }, async () => { while (todo.length) await load(todo.shift()); }));
    root.dataset.ready = '';
  })();
  new ResizeObserver(measure).observe(stage); addEventListener('resize', measure); document.fonts?.ready.then(measure);
}
