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
      img.onload = async () => {
        await set.eyeSheet;              // frames with cut-out eyes wait for the eyes
        set.frames[i] = img; res();
      };
      img.onerror = () => res();
      img.src = `assets/seq/${set.name}/${String(i).padStart(3, '0')}.webp`;
    });
  }
  // sets with movable eyes (tools/build_eyes.py) keep them on one small sheet
  for (const s of Object.values(sets)) {
    if (!s.eyes) continue;
    s.eyeSheet = new Promise((res) => {
      const img = new Image();
      img.onload = () => { s.eyeImg = img; res(); };
      img.onerror = () => res();
      img.src = `assets/seq/${s.name}/eyes.webp`;
    });
  }
  const main = sets.bust || Object.values(sets)[0];
  // the opening shot's frame comes first, then its neighbours, outwards
  const openAngle = { ...man.shots.default, ...man.shots.hero }.angle || 0;
  const first = (s) => { const f = frameFor(s, openAngle); return f.t < 0.5 ? f.i0 : f.i1; };
  await load(main, first(main));
  document.body.classList.add('ready');
  (async () => {
    for (const s of [main, ...Object.values(sets).filter((s) => s !== main)]) {
      const at = first(s), far = (i) => { const d = Math.abs(i - at); return partial(s) || s.mirror ? d : Math.min(d, s.count - d); };
      const todo = Array.from({ length: s.count }, (_, i) => i).filter((i) => !s.frames[i]).sort((a, b) => far(a) - far(b));
      await Promise.all(Array.from({ length: 8 }, async () => { while (todo.length) await load(s, todo.shift()); }));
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

  // ---- gaze: where the eyes point, x and y from -1 to 1 (0 = at the viewer) ----
  // With a mouse he watches the cursor. Otherwise he glances about: a look to
  // one side, back at you, down at the scroll hint.
  const gaze = { x: 0, y: 0 };
  const GLANCES = [[0, 0, 1500], [-0.9, 0.05, 750], [0, 0, 1300], [0.9, -0.1, 800], [0, 0, 900],
    [0.1, 0.9, 700], [0, 0, 2200], [-0.6, -0.6, 600], [0.75, -0.15, 700]];
  let glance = 0, glanceEnd = 0;
  function gazeTarget(now, idle, turn) {
    if (reduced) return [0, 0];
    let g;
    if (idle) {
      if (now > glanceEnd) {
        if (glanceEnd) glance = (glance + 1) % GLANCES.length;
        glanceEnd = now + GLANCES[glance][2] * (0.85 + Math.random() * 0.3);
      }
      g = GLANCES[glance];
    } else {
      const dx = (pointer.x + 1) / 2 * W - cam.x * W, dy = (1 - pointer.y) / 2 * H - cam.y * H;
      const n = Math.hypot(dx, dy, 0.3 * cam.headH * H);
      g = [dx / n, dy / n];
    }
    // while the head turns, the eyes get there first
    const lead = clamp(-turn / 14, -1, 1), k = Math.abs(lead);
    return [lerp(g[0], lead, k), g[1] * (1 - k)];
  }
  // towards the side views one eye goes out of sight: ease back to rest before that
  function eyeFreedom(set, i) {
    if (!set.eyeSpan) {
      let lo = first(set), hi = lo;
      while (set.eyes[lo - 1]?.length === 2) lo--;
      while (set.eyes[hi + 1]?.length === 2) hi++;
      set.eyeSpan = [lo, hi];
    }
    const [lo, hi] = set.eyeSpan;
    return Math.min(lo === 0 ? 1 : clamp((i - lo) / 5, 0, 1), hi === set.count - 1 ? 1 : clamp((hi - i) / 5, 0, 1));
  }
  function drawEyes(set, i) {
    const eyes = set.eyes?.[i];
    if (!eyes?.length || !set.eyeImg) return;
    // both eyes move by the same amount; stop before an iris leaves its opening
    let left = Infinity, right = Infinity, r = Infinity;
    for (const [, , cx, , er, [x0, x1]] of eyes) {
      r = Math.min(r, er);
      left = Math.min(left, cx - x0 - er * 0.5); right = Math.min(right, x1 - cx - er * 0.5);
    }
    const reach = Math.min(0.75 * r, gaze.x < 0 ? left : right), free = eyeFreedom(set, i);
    const dx = gaze.x * Math.max(0, reach) * free, dy = gaze.y * r * (gaze.y < 0 ? 0.3 : 0.36) * free;
    for (const [w] of eyes) ctx.drawImage(set.eyeImg, w[0], w[1], w[2], w[3], w[4], w[5], w[2], w[3]);
    for (const [, p] of eyes) ctx.drawImage(set.eyeImg, p[0], p[1], p[2], p[3], p[4] + dx, p[5] + dy, p[2], p[3]);
  }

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
    if (set.eyes) {                       // eyes sit behind the face, which has two openings
      let k = t < 0.5 ? i0 : i1;
      for (let d = 1; !set.frames[k] && d < set.count; d++) k = set.frames[i0 - d] ? i0 - d : set.frames[i1 + d] ? i1 + d : k;
      if (set.frames[k]) {
        ctx.globalAlpha = alpha; drawEyes(set, k);
        ctx.drawImage(set.frames[k], 0, 0, set.w, set.h);
      }
      ctx.restore();
      return;
    }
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
    const [gx, gy] = gazeTarget(now, idle, tc.angle - cam.angle);
    gaze.x = lerp(gaze.x, gx, 0.28); gaze.y = lerp(gaze.y, gy, 0.28);
    // the eyes go first and the head drifts after them
    look.x = lerp(look.x, idle ? (main.eyes ? GLANCES[glance][0] * 0.5 : Math.sin(now / 3200) * 0.4) : pointer.x, main.eyes ? 0.035 : 0.06);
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
  if (params.has('debug')) Object.assign(window, { sets, man, measure, gaze });
}
