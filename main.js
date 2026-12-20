// About Vedant: a layered 2D bust with eyes that follow the cursor,
// a gentle tilt toward the pointer, and a scroll-driven "camera".

(() => {
  const L = window.BUST_LAYOUT;            // from assets/bust/layout.js
  const [BW, BH] = L.size;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const pct = (v, of) => (v / of) * 100 + '%';
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = (t) => t * t * (3 - 2 * t);

  const root = document.documentElement;
  const camera = document.querySelector('.camera');
  const stage = document.querySelector('.stage');
  const rig = stage.querySelector('.rig');
  const head = stage.querySelector('.head');
  const body = stage.querySelector('.body');
  stage.style.setProperty('--bust-ratio', `${BW} / ${BH}`);

  // ---- eyes ----
  const eyes = [...stage.querySelectorAll('.eye')].map((el) => {
    const e = L.eyes[el.dataset.eye];
    const [bx, by, bw, bh] = e.box;
    const [ix, iy, iw, ih] = e.iris;
    Object.assign(el.style, {
      left: pct(bx, BW), top: pct(by, BH), width: pct(bw, BW), height: pct(bh, BH),
    });
    const mask = `url(assets/bust/eye-${el.dataset.eye}-mask.png)`;
    el.style.webkitMaskImage = mask;
    el.style.maskImage = mask;
    const iris = el.querySelector('.iris');
    Object.assign(iris.style, {
      left: pct(ix - bx, bw), top: pct(iy - by, bh), width: pct(iw, bw), height: pct(ih, bh),
    });
    return { el, iris, x: 0, y: 0 };
  });

  // ---- earring glints ----
  Object.values(L.earrings || {}).forEach(([x, y, r], i) => {
    const g = document.createElement('div');
    g.className = 'glint';
    Object.assign(g.style, {
      left: pct(x - r * 0.3, BW), top: pct(y - r * 0.35, BH),
      width: pct(r * 2.2, BW), animationDelay: `${i * 0.35}s`,
    });
    head.appendChild(g);
  });

  // ---- sticker slots (placeholders) ----
  const stickerBox = stage.querySelector('.stickers');
  const slots = (L.slots || []).map(([x, y, w, h, rot], i) => {
    const s = document.createElement('div');
    s.className = 'slot';
    s.textContent = `sticker ${i + 1}`;
    Object.assign(s.style, {
      left: pct(x, 1), top: pct(y, 1), width: pct(w, 1), height: pct(h, 1),
    });
    s.style.setProperty('--r', `${rot || 0}deg`);
    stickerBox.appendChild(s);
    return s;
  });

  // ---- camera shots ----
  // s: zoom, [fx, fy]: point on the bust (0-1), [ax, ay]: where it lands on screen (0-1).
  const SHOTS = Object.assign({
    hero: { s: 1, base: true },
    s1: { s: 2.4, f: [0.36, 0.36], a: [0.32, 0.5] },
    s2: { s: 2.6, f: [0.5, 0.2], a: [0.32, 0.45] },
    s3: { s: 2.4, f: [0.64, 0.38], a: [0.30, 0.5] },
    s4: { s: 2.2, f: [0.5, 0.42], a: [0.32, 0.5] },
    works: { s: 0.95, f: [0.5, 0.4], a: [0.27, 0.5], works: 1 },
    side: { s: 0.7, f: [0.5, 0.4], a: [0.5, -0.1], fade: 1 },
    contact: { s: 0.7, f: [0.5, 0.4], a: [0.5, -0.1], fade: 1 },
  }, L.shots || {});
  const mobileTweak = (shot) => {
    if (innerWidth > 760 || !shot.a) return shot;
    // on phones keep the subject centred and higher; text sits underneath
    return { ...shot, a: [0.5, Math.min(shot.a[1], 0.36)], s: shot.s * (shot.works ? 0.9 : 0.85) };
  };

  const shotEls = [...document.querySelectorAll('[data-shot]')];
  let anchors = [];
  let base = { left: 0, top: 0, w: 0, h: 0 };

  function measure() {
    base = {
      w: stage.offsetWidth, h: stage.offsetHeight,
      left: stage.offsetLeft - stage.offsetWidth / 2, top: stage.offsetTop,
    };
    anchors = shotEls.map((el) => {
      const r = el.getBoundingClientRect();
      const top = r.top + scrollY;
      const isHero = el.dataset.shot === 'hero';
      return { y: isHero ? 0 : top + r.height / 2 - innerHeight / 2, shot: mobileTweak(SHOTS[el.dataset.shot]), el };
    });
  }

  function camFor(shot) {
    if (shot.base) return { s: 1, x: 0, y: 0, works: 0, fade: 0 };
    const px = base.left + shot.f[0] * base.w;
    const py = base.top + shot.f[1] * base.h;
    return {
      s: shot.s,
      x: shot.a[0] * innerWidth - shot.s * px,
      y: shot.a[1] * innerHeight - shot.s * py,
      works: shot.works || 0, fade: shot.fade || 0,
    };
  }

  function targetCam(y) {
    if (y <= anchors[0].y) return camFor(anchors[0].shot);
    for (let i = 0; i < anchors.length - 1; i++) {
      const a = anchors[i], b = anchors[i + 1];
      if (y < b.y) {
        // hold on each shot for a moment, then glide to the next
        const t = smooth(clamp(((y - a.y) / (b.y - a.y) - 0.18) / 0.64, 0, 1));
        const ca = camFor(a.shot), cb = camFor(b.shot);
        return {
          s: lerp(ca.s, cb.s, t), x: lerp(ca.x, cb.x, t), y: lerp(ca.y, cb.y, t),
          works: lerp(ca.works, cb.works, t), fade: lerp(ca.fade, cb.fade, t), i, t,
        };
      }
    }
    return camFor(anchors[anchors.length - 1].shot);
  }

  // ---- pointer ----
  const pointer = { x: innerWidth / 2, y: innerHeight * 0.35, last: -1e9 };
  addEventListener('pointermove', (ev) => {
    pointer.x = ev.clientX; pointer.y = ev.clientY; pointer.last = performance.now();
  }, { passive: true });

  const cur = { nx: 0, ny: 0 };
  let cam = null;
  let activeEntry = -1;
  const entries = [...document.querySelectorAll('.entry')];

  function frame(t) {
    requestAnimationFrame(frame);

    // camera (eased toward the scroll target)
    const tc = targetCam(scrollY);
    if (!cam || reduced) cam = { ...tc };
    else for (const k of ['s', 'x', 'y', 'works', 'fade']) cam[k] = lerp(cam[k], tc[k], 0.14);
    camera.style.transform = `translate3d(${cam.x}px, ${cam.y}px, 0) scale(${cam.s})`;
    root.style.setProperty('--works-in', cam.works.toFixed(3));
    root.style.setProperty('--hero-fade', clamp(1 - scrollY / (innerHeight * 0.6), 0, 1).toFixed(3));
    document.querySelector('.scene').style.opacity = (1 - cam.fade).toFixed(3);

    // which résumé entry is in focus; stick its sticker on (and keep earlier ones)
    let idx = -1;
    entries.forEach((el, i) => {
      const r = el.getBoundingClientRect();
      if (r.top < innerHeight * 0.62 && r.bottom > innerHeight * 0.38) idx = i;
    });
    if (idx !== activeEntry) {
      activeEntry = idx;
      entries.forEach((el, i) => el.classList.toggle('active', i === idx));
      document.body.classList.toggle('in-resume', idx >= 0);
    }
    const pastResume = scrollY > (anchors.find((a) => a.shot === SHOTS.works)?.y ?? 1e9) - innerHeight;
    slots.forEach((s, i) => s.classList.toggle('on', i <= idx || (pastResume && i < entries.length)));

    // gentle tilt toward the pointer (no shake)
    const p = t - pointer.last > 5000
      ? { x: innerWidth / 2 + Math.sin(t / 3200) * innerWidth * 0.18, y: innerHeight * 0.4 + Math.sin(t / 4100 + 1) * innerHeight * 0.08 }
      : pointer;
    const sr = stage.getBoundingClientRect();
    const hx = sr.left + sr.width * 0.5;
    const hy = sr.top + sr.height * 0.33;
    const tnx = clamp((p.x - hx) / (innerWidth * 0.5), -1, 1);
    const tny = clamp((p.y - hy) / (innerHeight * 0.6), -1, 1);
    cur.nx = lerp(cur.nx, tnx, 0.05);
    cur.ny = lerp(cur.ny, tny, 0.05);
    const k = reduced ? 0 : 1;
    const sw = base.w;
    rig.style.transform = `rotateY(${cur.nx * 3.2 * k}deg) rotateX(${-cur.ny * 1.6 * k}deg)`;
    head.style.transform =
      `translate3d(${cur.nx * sw * 0.007 * k}px, ${cur.ny * sw * 0.004 * k}px, 20px) rotate(${cur.nx * 0.6 * k}deg)`;
    body.style.transform = `translate3d(${-cur.nx * sw * 0.002 * k}px, 0, 0)`;

    // eyes aim at the pointer
    eyes.forEach((e) => {
      const r = e.el.getBoundingClientRect();
      const dx = p.x - (r.left + r.width / 2);
      const dy = p.y - (r.top + r.height / 2);
      const d = Math.hypot(dx, dy) || 1;
      const reach = d / (d + r.width * 1.2);
      e.x = lerp(e.x, (dx / d) * reach * 0.19 * r.width, 0.2);
      e.y = lerp(e.y, (dy / d) * reach * 0.15 * r.height, 0.2);
      e.iris.style.transform = `translate(${e.x}px, ${e.y}px)`;
    });
  }

  measure();
  addEventListener('resize', () => { measure(); specks(); });
  addEventListener('load', measure);
  requestAnimationFrame(frame);

  // ---- dark specks on the sage background ----
  const cv = document.querySelector('.specks');
  const ctx = cv.getContext('2d');
  function specks() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    cv.width = innerWidth * dpr; cv.height = innerHeight * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const n = Math.round((innerWidth * innerHeight) / 9000);
    for (let i = 0; i < n; i++) {
      const x = rnd() * innerWidth, y = rnd() * innerHeight, s = 0.6 + rnd() * 1.8;
      ctx.fillStyle = `rgba(${40 + rnd() * 30},${70 + rnd() * 30},${45 + rnd() * 20},${0.25 + rnd() * 0.45})`;
      ctx.beginPath();
      ctx.ellipse(x, y, s, s * (0.5 + rnd() * 0.7), rnd() * Math.PI, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  specks();
})();
