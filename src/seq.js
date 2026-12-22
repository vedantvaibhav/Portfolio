// About Vedant, image-sequence version: pre-rendered turntable frames of the
// character, scrubbed by scroll. Each section names a shot (which frame set,
// which angle, how big the head is and where it sits on screen); the player
// eases between shots as their sections pass the middle of the screen.
//
// Frame sets live in assets/seq/<set>/NNN.webp, described by
// assets/seq/manifest.json (written by tools/build_seq.py). The old three.js
// head is still available at ?3d.

const params = new URLSearchParams(location.search);
const canvas = document.getElementById('gl');

if (params.has('3d')) {
  await import(new URL('app.js', import.meta.url).href);
} else {
  await run();
}

async function run() {
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = (t) => t * t * (3 - 2 * t);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const root = document.documentElement;
  const ctx = canvas.getContext('2d');
  document.querySelector('.poster')?.remove();

  const man = await (await fetch('assets/seq/manifest.json')).json();
  const sets = {};
  for (const [name, s] of Object.entries(man.sets)) {
    sets[name] = { ...s, name, frames: Array.from({ length: s.count }, () => null) };
  }
  const has = (n) => !!sets[n];
  // a set can cover only part of the turn: from..to degrees (inclusive)
  const partial = (s) => s.from != null;
  const dense = (s) => s.count >= (partial(s) ? (s.to - s.from) / 10 : 36);

  // load frames: the first of the main set first (it's what you see first),
  // then the rest of every set
  function load(set, i) {
    return new Promise((res) => {
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => { set.frames[i] = img; res(); };
      img.onerror = () => res();
      img.src = `assets/seq/${set.name}/${String(i).padStart(3, '0')}.webp`;
    });
  }
  const main = sets.bust || Object.values(sets)[0];
  await load(main, 0);
  document.body.classList.add('ready');
  (async () => {
    for (const s of [main, ...Object.values(sets).filter((s) => s !== main)]) {
      const todo = [];
      for (let i = 0; i < s.count; i++) if (!s.frames[i]) todo.push(load(s, i));
      await Promise.all(todo);
    }
  })();

  // ---- shots ----
  const SHOTS = man.shots;
  const KEYS = ['angle', 'headH', 'x', 'y', 'close', 'fade', 'works'];
  function shot(name) {
    const s = { ...SHOTS.default, ...SHOTS[name] };
    const mobile = innerWidth < 760;
    if (mobile) Object.assign(s, s.mobile || {}, { x: s.mobile?.x ?? 0.5 });
    // a close-up set if there is one; otherwise the bust, just bigger
    s.close = s.set === 'close' && has('close') ? 1 : 0;
    return s;
  }
  const shotEls = [...document.querySelectorAll('[data-shot]')];
  let anchors = [];
  let W = 0, H = 0, dpr = 1;
  function measure() {
    dpr = Math.min(devicePixelRatio || 1, 2);
    W = innerWidth; H = innerHeight;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    anchors = shotEls.map((el) => {
      const r = el.getBoundingClientRect();
      const y = el.dataset.shot === 'hero' ? 0 : r.top + scrollY + r.height / 2 - H / 2;
      return { y, p: shot(el.dataset.shot) };
    });
  }
  function target(y) {
    if (y <= anchors[0].y) return { ...anchors[0].p };
    for (let i = 0; i < anchors.length - 1; i++) {
      const a = anchors[i], b = anchors[i + 1];
      if (y < b.y) {
        const t = smooth(clamp(((y - a.y) / (b.y - a.y) - 0.15) / 0.7, 0, 1));
        const o = {};
        for (const k of KEYS) o[k] = lerp(a.p[k], b.p[k], t);
        return o;
      }
    }
    return { ...anchors[anchors.length - 1].p };
  }

  // ---- pointer: nudges the head toward the cursor (with dense frames) ----
  const pointer = { x: 0, y: 0, last: -1e9 };
  addEventListener('pointermove', (e) => {
    pointer.x = (e.clientX / innerWidth) * 2 - 1;
    pointer.y = -(e.clientY / innerHeight) * 2 + 1;
    pointer.last = performance.now();
  }, { passive: true });

  // ---- draw one set at an angle ----
  // angle: degrees the character has turned to his left (0 = facing us)
  function frameFor(set, angle) {
    if (partial(set)) {
      const f = clamp((angle - set.from) / (set.to - set.from), 0, 1) * (set.count - 1);
      const i0 = Math.floor(f);
      return { i0, i1: Math.min(set.count - 1, i0 + 1), t: f - i0, flip: false };
    }
    let a = ((angle % 360) + 360) % 360;
    let flip = false;
    if (set.mirror) { if (a > 180) { a = 360 - a; flip = true; } }
    const span = set.mirror ? 180 : 360;
    const f = (a / span) * (set.mirror ? set.count - 1 : set.count);
    const i0 = Math.floor(f), t = f - i0;
    const i1 = set.mirror ? Math.min(set.count - 1, i0 + 1) : (i0 + 1) % set.count;
    return { i0: i0 % set.count, i1, t, flip };
  }
  function drawSet(set, cam, alpha) {
    if (alpha <= 0.002) return;
    const { i0, i1, t, flip } = frameFor(set, cam.angle);
    const hd = set.head;
    const headPx = (hd.neck - hd.top) * set.h;
    const s = (cam.headH * H) / headPx;
    const cx = (flip ? 1 - hd.cx : hd.cx) * set.w, cy = ((hd.top + hd.neck) / 2) * set.h;
    const bob = reduced ? 0 : Math.sin(performance.now() / 1700) * 0.0025 * H;
    ctx.save();
    ctx.setTransform(dpr * s, 0, 0, dpr * s, dpr * (cam.x * W - cx * s), dpr * (cam.y * H - cy * s + bob));
    if (flip) { ctx.translate(set.w, 0); ctx.scale(-1, 1); }
    // few frames: cross-fade neighbours, but only around the midpoint so a
    // shot that sits on a frame shows it clean (no ghosting)
    const sparse = !dense(set);
    const tb = sparse ? smooth(clamp((t - 0.25) / 0.5, 0, 1)) : t;
    const a = set.frames[i0], b = set.frames[i1];
    if (a) { ctx.globalAlpha = alpha * (sparse ? 1 : (t < 0.5 ? 1 : 0)); ctx.drawImage(a, 0, 0, set.w, set.h); }
    if (b) { ctx.globalAlpha = alpha * (sparse ? tb : (t >= 0.5 ? 1 : 0)); ctx.drawImage(b, 0, 0, set.w, set.h); }
    if (!a && b && !sparse) { ctx.globalAlpha = alpha; ctx.drawImage(b, 0, 0, set.w, set.h); }
    ctx.restore();
  }

  const entries = [...document.querySelectorAll('.entry')];
  let cam = null, look = { x: 0, y: 0 }, activeEntry = -2;
  function frame(now) {
    requestAnimationFrame(frame);
    const tc = target(scrollY);
    if (!cam || reduced) cam = { ...tc };
    else for (const k of KEYS) cam[k] = lerp(cam[k], tc[k], 0.12);

    const idle = now - pointer.last > 5000;
    look.x = lerp(look.x, idle ? Math.sin(now / 3200) * 0.4 : pointer.x, 0.06);
    look.y = lerp(look.y, idle ? 0 : pointer.y, 0.06);
    const nudge = reduced ? 0 : (man.cursorDeg ?? 10) * (dense(main) ? 1 : 0);
    const view = { ...cam, angle: cam.angle - look.x * nudge, y: cam.y - look.y * 0.006 };

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    drawSet(main, view, 1 - cam.close);
    if (has('close')) drawSet(sets.close, view, cam.close);

    // résumé state: which entry is in focus
    let idx = -1;
    entries.forEach((el, i) => {
      const r = el.getBoundingClientRect();
      if (r.top < H * 0.62 && r.bottom > H * 0.38) idx = i;
    });
    if (idx !== activeEntry) {
      activeEntry = idx;
      entries.forEach((el, i) => el.classList.toggle('active', i === idx));
      document.body.classList.toggle('in-resume', idx >= 0);
    }
    root.style.setProperty('--works-in', cam.works.toFixed(3));
    canvas.style.opacity = (1 - cam.fade).toFixed(3);
  }

  measure();
  addEventListener('resize', measure);
  addEventListener('load', measure);
  requestAnimationFrame(frame);
  if (params.has('debug')) Object.assign(window, { sets, man, measure });
}
