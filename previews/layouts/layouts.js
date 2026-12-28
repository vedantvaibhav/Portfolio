// Three page layouts: projects on one side, Vedant and his tape player on the other.
// Scrolling into a category changes the tape. The drawing is the same as in ../walkman/player.js.
{
  const CATS = [
    { id: 'product', name: 'Product', bg: '#a9c6ff', mid: '#7ba5fb', deep: '#2447d8', bpm: 92, chords: [[57, 60, 64, 67], [53, 57, 60, 64], [60, 64, 67, 71], [55, 59, 62, 65]], items: ['First product', 'Second product', 'Third product'] },
    { id: 'motion', name: 'Motion', bg: '#ffa9b4', mid: '#ff8290', deep: '#d81f3c', bpm: 112, chords: [[50, 57, 60, 65], [55, 59, 65, 69], [48, 55, 59, 64], [57, 60, 64, 67]], items: ['Launch film', 'Interface motion', 'Loops'] },
    { id: 'code', name: 'Code', bg: '#93e2c3', mid: '#63cda6', deep: '#0a6b50', bpm: 100, chords: [[52, 59, 62, 67], [48, 55, 59, 64], [55, 59, 62, 66], [50, 57, 60, 66]], items: ['Web build', 'Tool', 'Experiment'] },
    { id: 'me', name: 'Me', bg: '#ffd257', mid: '#fbb92f', deep: '#ff7a1f', bpm: 82, chords: [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]], items: ['Who I am', 'Where I worked', 'Say hello'] },
  ];
  const VIEWS = ['hand', 'pocket', 'ledge'];

  const $ = (id) => document.getElementById(id), N = CATS.length, root = document.documentElement, body = document.body;
  const stage = $('stage'), canvas = $('scene'), ctx = canvas.getContext('2d'), flood = $('flood'), rack = $('rack'), machine = $('machine');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t, ease = (t) => t * t * (3 - 2 * t), span = (t, a, b) => clamp((t - a) / (b - a));
  const picture = (src) => new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = src; });

  let bust, P, hold, art = {}, eyes = null, view = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'hand';
  const frames = [];
  let W = 0, H = 0, dpr = 1, wide = true, him, seat, box, slots = [], pose = null;
  let now = 0, change = null, waiting = null, side = 1, playing = true, held = 0;
  const head = { a: 17, v: 0 }, thump = { y: 0, v: 0 }, sag = { x: 0, v: 0 }, gaze = { x: 0, y: 0 }, mouse = { x: 0, y: 0, at: -1e9 }, lift = CATS.map(() => 0), over = CATS.map(() => 0);
  let reel = 0, beat = 0, along = 0, rush = 0, lastY = 0;
  const dir = () => view === 'pocket' ? -1 : 1, rest = () => 17 * dir();   // he looks towards the projects

  // ---- the projects ----
  $('work').innerHTML = CATS.map((c) => `<section id="${c.id}-work"><h2>${c.name}</h2><ul>${c.items.map((n, i) => `<li><button class="card" id="${c.id}-${i}"><span class="pic">${COVERS[c.id][i]}</span><span class="t">${n} <i>${c.id === 'me' ? '' : '20XX'}</i></span><span class="d">One line on what it was and what I did.</span></button></li>`).join('')}</ul></section>`).join('');
  const sections = [...document.querySelectorAll('section')], cards = [...document.querySelectorAll('.card')];
  cards.forEach((c) => { c.onclick = () => { click(1500, .03); thump.v -= 90; if (view === 'ledge') { const open = c.getAttribute('aria-expanded') === 'true'; c.closest('ul').querySelectorAll('.card').forEach((x) => x.setAttribute('aria-expanded', false)); c.setAttribute('aria-expanded', !open); } }; });
  const reach = () => 48 + (wide ? innerHeight * .42 : H + (innerHeight - H) * .35);
  function where() {                                                      // which category is being read, and how far through it
    const y = reach(); let k = 0; sections.forEach((s, i) => { if (s.getBoundingClientRect().top <= y) k = i; });
    const r = sections[k].getBoundingClientRect(); along = clamp((y - r.top) / r.height); return k;
  }
  addEventListener('scroll', () => { rush += clamp(scrollY - lastY, -80, 80); lastY = scrollY; const k = where(); if (performance.now() > held) put(k); else held = Math.max(held, performance.now() + 160); }, { passive: true });
  function go(i) {
    i = (i + N) % N; put(i); held = performance.now() + 900;
    const top = i === 0 ? 0 : sections[i].getBoundingClientRect().top + scrollY - 48 - (wide ? 0 : H); scrollTo({ top, behavior: calm.matches ? 'instant' : 'smooth' });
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
  function show(v) {
    view = v; waiting = null; if (change) settle(); body.dataset.v = v; head.a = rest(); head.v = 0; held = performance.now() + 300;
    document.querySelectorAll('nav a').forEach((a) => a.hash === '#' + v ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
    cards.forEach((c, i) => v === 'ledge' ? c.setAttribute('aria-expanded', i % 3 === 0) : c.removeAttribute('aria-expanded'));
    measure(); scrollTo({ top: 0, behavior: 'instant' }); where(); put(0);
  }

  // ---- where everything goes ----
  function measure() {
    wide = innerWidth > 960; dpr = Math.min(devicePixelRatio || 1, 2);
    if (!wide) root.style.setProperty('--sh', Math.round(clamp(innerHeight * .46, 300, 460)) + 'px');
    W = stage.clientWidth; H = stage.clientHeight; canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr); pose = null;
    if (!P) return;
    const ratio = P.size[0] / P.size[1], tr = P.tape[2] / P.tape[3], L = clamp(W * .034, 20, 60);
    if (wide) {
      const tw = clamp(Math.min(W * .098, H * .17), 84, 168), rail = view === 'ledge' ? 0 : tw + 34, fig = clamp(W * (view === 'ledge' ? .52 : .45), 420, W * .55); root.style.setProperty('--rail', rail + 'px'); root.style.setProperty('--fig', fig + 'px');
      if (view === 'hand') {
        const h = Math.min(H * 1.03, fig * 1.7); him = { h, x: W - fig * .47, y: H - h * .955, cut: H };
        const w = Math.min(h * .43, fig * .66); seat = { w, x: him.x - w * .74, y: H - w / ratio * 1.18 };
      } else if (view === 'pocket') { const h = Math.min(H * 1.03, fig * 1.7); him = { h, x: fig * .50, y: H - h * .955, cut: H }; seat = { w: 1, x: 0, y: 0 }; }
      else {
        const ly = H * .77, lx = W - fig + L * .4, h = Math.min(H * .92, fig * 1.5); him = { h, x: W - fig * .35, y: ly - h * .82, cut: ly + 2 };
        const w = Math.min(fig * .44, H * .44); seat = { w, x: lx + w * .02, y: ly - w / ratio * .865 }; stage.style.setProperty('--lx', lx + 'px'); stage.style.setProperty('--ly', ly + 'px'); stage.style.setProperty('--lh', H - ly + 'px');
      }
      if (view === 'ledge') { const x0 = W - fig + L * .4, room = W - x0, t = Math.min(room / 4 - 18, H * .15 * tr); slots = CATS.map((_, i) => ({ x: x0 + room * (i + .5) / 4, y: H * .895, w: t, rot: [-.05, .03, -.04, .05][i] })); }
      else { const step = Math.min(tw / tr + 26, (H - 60) / 4), x = view === 'hand' ? L + tw / 2 : W - L - tw / 2; slots = CATS.map((_, i) => ({ x, y: H / 2 + (i - 1.5) * step, w: tw, rot: [-.05, .04, -.03, .06][i] })); }
    } else {
      const cell = Math.min((W - 32 - 24) / 4, 130), row = cell / tr + 10, floor = H - row - 4, left = (W - cell * 4 - 24) / 2, h = floor * 1.24;
      him = { h, x: W * (view === 'pocket' ? .46 : .60), y: floor * .03, cut: floor };
      if (view === 'pocket') { him.h = floor * 1.12; seat = { w: 1, x: 0, y: 0 }; }
      else if (view === 'hand') { const w = Math.min(h * .42, W * .5); seat = { w, x: him.x - w * .86, y: floor - w / ratio * .86 }; }
      else { const w = Math.min(h * .42, W * .44); seat = { w, x: him.x - w * 1.34, y: floor - w / ratio * .885 }; stage.style.setProperty('--lx', '0px'); stage.style.setProperty('--ly', floor - 6 + 'px'); stage.style.setProperty('--lh', H - floor + 6 + 'px'); }
      slots = CATS.map((_, i) => ({ x: left + cell / 2 + i * (cell + 8), y: floor + row / 2, w: cell, rot: 0 }));
    }
    box = { ...seat };
    [...rack.children].forEach((b, i) => { const s = slots[i], h = s.w / tr; Object.assign(b.style, { left: s.x - s.w / 2 + 'px', top: 48 + s.y - h / 2 + 'px', width: s.w + 'px', height: Math.max(h, 44) + 'px' }); });
    if (view === 'pocket') { const s = him.h / bust.h, a = hold.pocket.at[31], x = him.x + (a[0] - bust.head.cx * bust.w) * s, y = him.y + a[1] * s; Object.assign(machine.style, { left: x - 55 * s - 12 + 'px', top: 48 + y - 170 * s + 'px', width: 110 * s + 24 + 'px', height: 280 * s + 'px' }); }
    else { const k = seat.w / P.size[0], b = P.body; Object.assign(machine.style, { left: seat.x + b[0] * k + 'px', top: 48 + seat.y + b[1] * k + 'px', width: b[2] * k + 'px', height: b[3] * k + 'px' }); }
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
  function cord(from, to, bulge) {
    const u = him.h, drop = Math.max(u * .08, (to[1] - from[1]) * .7); ctx.beginPath(); ctx.moveTo(...from);
    ctx.bezierCurveTo(from[0] - u * .03 + sag.x * .4, from[1] + drop, to[0] + bulge[0] * u + sag.x, to[1] + bulge[1] * u, ...to);
    ctx.lineCap = 'round'; ctx.lineWidth = Math.max(2.2, u * .0058); ctx.strokeStyle = '#1b1b20'; ctx.stroke(); ctx.lineWidth *= .3; ctx.strokeStyle = '#5a5a66'; ctx.stroke();
  }
  const place = (im, p, dy = 0) => { const k = box.w / P.size[0]; if (im) ctx.drawImage(im, box.x + p[0] * k, box.y + (p[1] + dy) * k, p[2] * k, p[3] * k); };
  const layer = (n, dy = 0) => place(art[n], P.layers[n], dy);
  function seatOf() {                                                      // where a tape sits: in the player, or down in the pocket
    const b = P.tape; if (view === 'pocket') { const { X, Y, s, i } = pose, a = hold.pocket.at[Math.min(i, hold.pocket.at.length - 1)]; return [X + a[0] * s, Y + (a[1] - 62) * s, 118 * s / b[2]]; }
    const k = box.w / P.size[0]; return [box.x + (b[0] + b[2] / 2) * k, box.y + (b[1] + b[3] / 2 + thump.y) * k, k];
  }
  function drawTape(i, u) {
    const b = P.tape, s = slots[i], [sx, sy, k] = seatOf(), e = ease(u), hop = Math.sin(Math.PI * Math.min(1, u * 1.02)), up = H * (view === 'pocket' ? .20 : wide ? .17 : .10), l = u === 1 ? lift[i] : 0;
    const x = lerp(sx, s.x, e), y = lerp(sy, s.y, e) - hop * up - l * s.w * .07, z = lerp(k, s.w / b[2], e) * (1 + (view === 'pocket' ? .5 : .2) * hop + .05 * l), a = s.rot * (1 - l * .7) * e + hop * (i % 2 ? .5 : -.42);
    if (u > .02 && art.tape_shadow) { ctx.save(); ctx.globalAlpha = .7; ctx.translate(x + s.w * .02, y + s.w * (.05 + .05 * l + .1 * hop)); ctx.rotate(a); ctx.scale(z, z); ctx.drawImage(art.tape_shadow, -b[2] / 2 - 60, -b[3] / 2 - 60); ctx.restore(); }
    ctx.save(); ctx.translate(x, y); ctx.rotate(a); ctx.scale(z, z); ctx.drawImage(art['tape_' + CATS[i].id], -b[2] / 2, -b[3] / 2, b[2], b[3]); ctx.restore();
  }

  let last = 0;
  function tick(t) {
    requestAnimationFrame(tick);
    if (change && t - change.t0 > 1440) settle();
    const dt = Math.min(.04, (t - last) / 1000 || .016); last = t; const quiet = calm.matches, e = change ? t - change.t0 : 0, d = dir(), pocket = view === 'pocket';
    rush *= Math.exp(-dt * 6);
    let aim = rest(), door = 0, old = 0, fresh = 0;
    if (change) {
      if (e < 1010) aim = side > 0 ? 88 * d : pocket ? 42 : -86 * d;
      door = e < 900 ? ease(span(e, 0, 230)) : 1 - span(e, 930, 1080); old = span(e, 170, 660); fresh = 1 - span(e, 470, 930);
      if (e > 170) once('pop', () => { click(520, .08); thump.v += 260; }); if (e > 470) once('off', () => { change.gone = true; shelve(); }); if (old >= 1) once('home', () => { change.back = true; shelve(); });
      if (e > 930) {
        once('in', () => { click(260, .12); thump.v += 420; tint(flood, CATS[change.to]); });
        const [cx, cy] = seatOf(), far = Math.hypot(Math.max(cx, W - cx), Math.max(cy, H - cy)); flood.style.clipPath = `circle(${(far * ease(span(e, 930, 1400))).toFixed(0)}px at ${cx.toFixed(0)}px ${cy.toFixed(0)}px)`;
      }
      if (e > 1080) once('shut', () => { click(1300, .1); thump.v += 160; });
    } else if (!quiet) aim = rest() + d * (along * 30 - 12) - mouse.x * 5 - clamp(rush * .12, -16, 16) * d;   // reading on turns him, bit by bit
    if (!quiet) for (let n = 0; n < 2; n++) {
      const h = dt / 2; head.v += ((aim - head.a) * (change ? 190 : 90) - head.v * (change ? 20 : 16)) * h; head.a += head.v * h;
      thump.v += (-thump.y * 900 - thump.v * 26) * h; thump.y += thump.v * h; sag.v += ((clamp(-head.v * .10, -70, 70) - sag.x) * 70 - sag.v * 6) * h; sag.x += sag.v * h;
    } else head.a = rest();
    for (let i = 0; i < N; i++) lift[i] = lerp(lift[i], over[i] && !change && i !== now ? 1 : 0, .22);
    if (playing && !change && !quiet) { reel += dt * 11; beat += dt * CATS[now].bpm / 60; }
    if (!him || !frames.some(Boolean)) return;
    let gx = 0, gy = 0;
    if (!quiet) {
      if (Math.abs(rush) > 14) { gx = -.7 * d; gy = clamp(rush / 60, -1, 1); }                                     // following the page as it moves
      else if (t - mouse.at > 4000) [gx, gy] = [[-.8 * d, .3], [0, 0], [-.6 * d, .7], [0, 0], [.5 * d, 0]][Math.floor(t / 1500) % 5];
      else { const dx = (mouse.x + 1) / 2 * W - him.x, dy = mouse.py - (him.y + him.h * .33), n = Math.hypot(dx, dy, him.h * .16); gx = dx / n; gy = dy / n; }
      if (change) { gx = clamp(-(aim - rest()) / 20, -1, 1); gy = .1; }
    }
    gaze.x = lerp(gaze.x, gx, .3); gaze.y = lerp(gaze.y, gy, .3);

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const nod = quiet || !playing ? 0 : Math.abs(Math.sin(Math.PI * beat)) ** 1.6, i = nearest(Math.round(clamp((head.a + 90) / 180) * (bust.count - 1))), s = him.h / bust.h, X = him.x - bust.head.cx * bust.w * s, Y = him.y + nod * him.h * .007; pose = { X, Y, s, i };
    // the hand rides along with him: a little sway as he turns, a little of the beat
    if (view === 'hand') { box.x = seat.x + (head.a - rest()) * him.h * -.0004; box.y = seat.y + nod * him.h * .010 + Math.sin(t / 1300) * him.h * (quiet ? 0 : .003); } else { box.x = seat.x; box.y = seat.y; }
    const pad = [X + bust.padsL[i][0] * s, Y + bust.padsL[i][1] * s], hidden = head.a > 5, k = box.w / P.size[0], jack = [box.x + P.jack[0] * k, box.y + (P.jack[1] + thump.y) * k];
    const pk = hold.pocket, at = pk.at[i], px = X + at[0] * s, py = Y + (at[1] + thump.y * .35) * s, yaw = (-90 + i * 180 / (bust.count - 1) + 20) * Math.PI / 180, plug = [px + 34 * s * Math.cos(yaw), py - 146 * s];
    const wire = () => pocket ? cord(pad, plug, [.02, -.07]) : cord(pad, jack, view === 'hand' ? [.10, .06] : [.13, .04]);
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, him.cut); ctx.clip();
    if (hidden) wire();
    ctx.save(); ctx.translate(X, Y); ctx.scale(s, s); drawEyes(i); ctx.drawImage(frames[i], 0, 0, bust.w, bust.h); ctx.restore();
    if (!hidden) wire();
    ctx.restore();
    const laid = () => { for (let j = 0; j < N; j++) if (change ? (j !== change.from || old >= 1) && !(j === change.to && change.gone) : j !== now) drawTape(j, 1); };
    const flying = (lo, hi) => { if (!change) return; if (old > .02 && old < 1 && old >= lo && old < hi) drawTape(change.from, old); if (fresh > 0 && change.gone && fresh >= lo && fresh < hi) drawTape(change.to, fresh); };
    if (pocket) {
      flying(0, .2);                                                       // still partly inside: behind the pocket's cloth
      if (i < pk.count && art.pocket) { const [w, h] = pk.cell; ctx.drawImage(art.pocket, i % pk.cols * w, Math.floor(i / pk.cols) * h, w, h, px - pk.mid[0] * s, py - pk.mid[1] * s, w * s, h * s); }
      laid(); flying(.2, 2); return;
    }
    ctx.save(); if (view === 'hand') { ctx.beginPath(); ctx.rect(0, 0, W, him.cut); ctx.clip(); }
    layer('shadow'); layer('body', thump.y);
    if (!change) drawTape(now, 0); else { if (old < .02) drawTape(change.from, 0); if (fresh <= 0) drawTape(change.to, 0); }
    layer('reel_' + (Math.floor(reel) % 6), thump.y); layer('door_' + Math.round(door * 7), thump.y);
    if (view === 'hand') { place(art.hand_shadow, hold.hand_shadow, thump.y); place(art.hand, hold.hand, thump.y); }
    ctx.restore(); laid(); flying(0, 2);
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
  addEventListener('hashchange', () => { const v = location.hash.slice(1); if (VIEWS.includes(v)) show(v); });
  addEventListener('pointermove', (e) => { if (e.pointerType === 'touch') return; mouse.x = e.clientX / innerWidth * 2 - 1; mouse.py = e.clientY - 48; mouse.at = performance.now(); }, { passive: true });

  // ---- start ----
  history.scrollRestoration = 'manual'; tint(root, CATS[0]); tint(flood, CATS[0]); shelve(); show(view);
  (async () => {
    const man = await (await fetch('assets/scene.json')).json(), b = man.bust, load = async (i) => { const im = await picture(`assets/bust/${String(i).padStart(3, '0')}.webp`); if (im) { await im.decode?.().catch(() => {}); frames[i] = im; } }, get = async (n) => { art[n] ||= await picture(`assets/${n}.webp`); };
    const has = b.eyes.map((e, i) => e.length === 2 ? i : -1).filter((i) => i >= 0); b.span = [has[0], has.at(-1)]; const first = Math.round((rest() + 90) / 180 * (b.count - 1));
    [eyes] = await Promise.all([picture('assets/eyes.webp'), load(first), ...[...Object.keys(man.player.layers).filter((n) => !/^(reel|door)_[1-9]/.test(n)), 'tape_shadow', 'hand', 'hand_shadow', 'pocket'].map(get)]);
    bust = b; hold = man.hold; P = man.player; measure(); requestAnimationFrame(tick); Object.keys(P.layers).forEach(get);
    const todo = [...new Set([8, 4, 2, 1].flatMap((g) => Array.from({ length: Math.ceil(b.count / g) }, (_, i) => i * g)))].filter((i) => i !== first);
    await Promise.all(Array.from({ length: 6 }, async () => { while (todo.length) await load(todo.shift()); })); root.dataset.ready = '';
  })();
  addEventListener('resize', measure);
}
