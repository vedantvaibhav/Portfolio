// Flat clay head: layered cut-outs of the character sheet, tilted with the
// pointer, eyes that follow the cursor, and a stop-motion "boil".

(() => {
  // Layout of the cut-out, in source pixels (see assets/bust/layout.json).
  const BUST = { w: 1205, h: 2240 };
  const EYES = {
    L: { box: [310, 739, 192, 79], iris: [352, 727, 90, 90] },
    R: { box: [703, 738, 193, 77], iris: [754, 727, 90, 90] },
  };

  const params = new URLSearchParams(location.search);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const SMOOTH = params.has('smooth');   // ?smooth turns the stop-motion off
  const FPS = SMOOTH ? 60 : 12;          // claymation runs "on twos"

  const stage = document.querySelector('.stage');
  const rig = stage.querySelector('.rig');
  const head = stage.querySelector('.head');
  const body = stage.querySelector('.body');
  const pct = (v, of) => (v / of) * 100 + '%';

  // Place each eye socket and its iris.
  const eyes = [...stage.querySelectorAll('.eye')].map((el) => {
    const e = EYES[el.dataset.eye];
    const [bx, by, bw, bh] = e.box;
    const [ix, iy, iw, ih] = e.iris;
    Object.assign(el.style, {
      left: pct(bx, BUST.w), top: pct(by, BUST.h),
      width: pct(bw, BUST.w), height: pct(bh, BUST.h),
    });
    const mask = `url(assets/bust/eye-${el.dataset.eye}-mask.png)`;
    el.style.webkitMaskImage = mask;
    el.style.maskImage = mask;
    const iris = el.querySelector('.iris');
    Object.assign(iris.style, {
      left: pct(ix - bx, bw), top: pct(iy - by, bh),
      width: pct(iw, bw), height: pct(ih, bh),
    });
    return { el, iris, bw, bh };
  });

  // Pointer state. Without a pointer the head wanders a little on its own.
  const pointer = { x: innerWidth / 2, y: innerHeight * 0.35, last: -1e9 };
  addEventListener('pointermove', (ev) => {
    pointer.x = ev.clientX; pointer.y = ev.clientY; pointer.last = performance.now();
  }, { passive: true });

  const cur = { nx: 0, ny: 0 };
  const eyeCur = eyes.map(() => ({ x: 0, y: 0 }));
  let jitter = { x: 0, y: 0, r: 0 };
  let lastDraw = 0;

  function target(t) {
    if (t - pointer.last > 4000) {
      // idle wander
      return {
        x: innerWidth / 2 + Math.sin(t / 2300) * innerWidth * 0.22,
        y: innerHeight * 0.38 + Math.sin(t / 3100 + 1) * innerHeight * 0.12,
      };
    }
    return pointer;
  }

  function frame(t) {
    requestAnimationFrame(frame);
    const p = target(t);
    const sr = stage.getBoundingClientRect();
    const sw = sr.width;
    // head centre on screen: roughly the nose
    const hx = sr.left + sw * 0.5;
    const hy = sr.top + sr.height * 0.36;
    const tnx = Math.max(-1, Math.min(1, (p.x - hx) / (innerWidth * 0.5)));
    const tny = Math.max(-1, Math.min(1, (p.y - hy) / (innerHeight * 0.6)));
    cur.nx += (tnx - cur.nx) * 0.08;
    cur.ny += (tny - cur.ny) * 0.08;

    // eyes: aim each iris at the pointer
    eyes.forEach((e, i) => {
      const r = e.el.getBoundingClientRect();
      const dx = p.x - (r.left + r.width / 2);
      const dy = p.y - (r.top + r.height / 2);
      const d = Math.hypot(dx, dy) || 1;
      const reach = d / (d + sw * 0.25);
      const tx = (dx / d) * reach * 0.27 * r.width;
      const ty = (dy / d) * reach * 0.30 * r.height;
      eyeCur[i].x += (tx - eyeCur[i].x) * 0.25;
      eyeCur[i].y += (ty - eyeCur[i].y) * 0.25;
    });

    if (t - lastDraw < 1000 / FPS) return;
    lastDraw = t;

    if (!SMOOTH && !reduced) {
      // stop-motion boil: a tiny new offset every frame
      jitter = {
        x: (Math.random() - 0.5) * sw * 0.0016,
        y: (Math.random() - 0.5) * sw * 0.0016,
        r: (Math.random() - 0.5) * 0.25,
      };
    }

    const { nx, ny } = cur;
    const k = reduced ? 0.3 : 1;
    const breathe = reduced ? 0 : Math.sin(t / 1400) * sw * 0.0025;
    rig.style.transform =
      `rotateY(${nx * 8 * k}deg) rotateX(${-ny * 4 * k}deg)`;
    head.style.transform =
      `translate3d(${nx * sw * 0.018 * k + jitter.x}px, ${ny * sw * 0.010 * k + jitter.y + breathe}px, 30px) ` +
      `rotate(${nx * 1.6 * k + jitter.r}deg)`;
    body.style.transform =
      `translate3d(${-nx * sw * 0.004 * k}px, ${breathe * 0.4}px, 0)`;
    eyes.forEach((e, i) => {
      e.iris.style.transform = `translate(${eyeCur[i].x}px, ${eyeCur[i].y}px)`;
    });
  }
  requestAnimationFrame(frame);

  // Dark specks on the sage background
  const cv = document.querySelector('.specks');
  const ctx = cv.getContext('2d');
  function specks() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    cv.width = innerWidth * dpr; cv.height = innerHeight * dpr;
    ctx.scale(dpr, dpr);
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const n = Math.round((innerWidth * innerHeight) / 9000);
    for (let i = 0; i < n; i++) {
      const x = rnd() * innerWidth, y = rnd() * innerHeight;
      const s = 0.6 + rnd() * 1.8;
      ctx.fillStyle = `rgba(${40 + rnd() * 30},${70 + rnd() * 30},${45 + rnd() * 20},${0.25 + rnd() * 0.45})`;
      ctx.beginPath();
      ctx.ellipse(x, y, s, s * (0.5 + rnd() * 0.7), rnd() * Math.PI, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  specks();
  addEventListener('resize', specks);
})();
