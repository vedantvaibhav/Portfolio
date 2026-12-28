// Sample covers, drawn here until the real project pictures are in. Each is an 800 x 600 picture.
const COVERS = (() => {
  const k = '#17171c', c = '#f6f0e2', o = '#ff6a2b', wrap = (bg, s) => `<svg viewBox="0 0 800 600" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path fill="${bg}" d="M0 0h800v600H0z"/>${s}</svg>`;
  const bar = (x, y, w, h, f, r = 10) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${f}"/>`, dot = (x, y, r, f, s = '') => `<circle cx="${x}" cy="${y}" r="${r}" fill="${f}" ${s}/>`;
  const cursor = (x, y, s = 1) => `<path transform="translate(${x} ${y}) scale(${s})" d="M0 0l24 190 44-48 42 74 40-23-43-73 64-17z" fill="${k}" stroke="${c}" stroke-width="12" stroke-linejoin="round"/>`;
  const ring = (r, w, f, a, b) => { const p = (t) => `${400 + r * Math.cos(t)} ${300 + r * Math.sin(t)}`; return `<path d="M${p(a)}A${r} ${r} 0 ${b - a > Math.PI ? 1 : 0} 1 ${p(b)}" fill="none" stroke="${f}" stroke-width="${w}" stroke-linecap="round"/>`; };
  return {
    product: [
      wrap('#2447d8', `<g transform="rotate(-9 400 330)">${bar(266, 70, 292, 620, k, 48)}${bar(280, 84, 264, 592, c, 36)}${bar(300, 124, 224, 150, o, 20)}${dot(352, 199, 38, c)}${bar(408, 172, 92, 18, c, 9)}${bar(408, 206, 62, 18, '#ffc7a8', 9)}${[0, 1, 2, 3].map((i) => bar(300, 296 + i * 74, 224, 60, '#a9c6ff', 16) + dot(332, 326 + i * 74, 16, '#2447d8') + bar(362, 318 + i * 74, 120 - i * 14, 14, k, 7)).join('')}</g>${bar(70, 220, 150, 110, '#a9c6ff', 22)}${bar(94, 250, 102, 16, k, 8)}${bar(94, 282, 66, 16, '#2447d8', 8)}${bar(600, 330, 150, 150, c, 28)}<path d="M638 408l28 28 52-60" fill="none" stroke="${o}" stroke-width="22" stroke-linecap="round" stroke-linejoin="round"/>`),
      wrap(c, `${bar(140, 175, 520, 260, k, 130)}${bar(152, 187, 496, 236, '#5d86f5', 118)}${dot(530, 312, 104, '#c93a06')}${dot(530, 302, 104, o)}<path d="M458 252a86 86 0 0 1 104-36" fill="none" stroke="#ffc7a8" stroke-width="14" stroke-linecap="round"/>${cursor(556, 330, .95)}`),
      wrap('#1a2f96', `${[2, 1, 0].map((i) => `<g transform="translate(${i * 46} ${-i * 46})">${bar(190, 210, 330, 300, ['#f6f0e2', '#a9c6ff', '#5d86f5'][i], 26)}</g>`).join('')}${bar(224, 246, 130, 24, k, 12)}${[0, 1, 2].map((i) => bar(224, 306 + i * 44, 180 - i * 30, 16, '#b9b2a0', 8) + bar(440, 306 + i * 44, 46, 16, '#2447d8', 8)).join('')}${bar(224, 446, 262, 34, o, 17)}`),
    ],
    motion: [
      wrap('#e92c45', `${[0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => bar(18 + i * 88, 40, 52, 44, '#8e1024', 8) + bar(18 + i * 88, 516, 52, 44, '#8e1024', 8)).join('')}${dot(400, 300, 170, '#8e1024')}${dot(400, 288, 170, c)}<path d="M352 200v176a14 14 0 0 0 21 12l148-88a14 14 0 0 0 0-24l-148-88a14 14 0 0 0-21 12z" fill="${o}"/>`),
      wrap(c, `${bar(0, 500, 800, 100, '#e92c45', 0)}${Array.from({ length: 17 }, (_, i) => { const t = i / 16, h = [[-.22, .22, 420], [.22, .62, 320], [.62, 1.06, 380]].find((q) => t < q[1]), u = (t - h[0]) / (h[1] - h[0]); return dot(80 + t * 640, 446 - 4 * h[2] * u * (1 - u) * .95, i === 16 ? 58 : 52, i === 16 ? '#ffd257' : ['#ffd9d6', '#ff8795', '#fb7484', '#f66173', '#f14f63', '#ec3d54'][Math.min(5, i / 2.7 | 0)], i === 16 ? `stroke="${k}" stroke-width="10"` : ''); }).join('')}`),
      wrap('#8e1024', `${[[230, '#e92c45', .2, 5.2], [170, '#ffa9b4', 1.5, 6.3], [110, '#ffd257', 2.8, 7.6]].map(([r, f, a, b]) => ring(r, 42, f, a, b)).join('')}${dot(400, 300, 46, c)}`),
    ],
    code: [
      wrap('#0a6b50', `${bar(110, 90, 580, 440, '#063f30', 26)}${bar(100, 76, 580, 440, c, 26)}<path d="M100 134v-32a26 26 0 0 1 26-26h528a26 26 0 0 1 26 26v32z" fill="${k}"/>${dot(136, 105, 10, o)}${dot(168, 105, 10, '#ffd257')}${dot(200, 105, 10, '#93e2c3')}${bar(130, 162, 250, 200, '#93e2c3', 16)}<path d="M150 340l70-90 46 54 34-38 60 74z" fill="#0a6b50"/>${bar(404, 166, 210, 30, k, 8)}${[0, 1, 2, 3].map((i) => bar(404, 216 + i * 32, [240, 200, 226, 150][i], 14, '#b9b2a0', 7)).join('')}${[0, 1, 2].map((i) => bar(130 + i * 178, 386, 160, 104, ['#ffd257', o, '#a9c6ff'][i], 14)).join('')}`),
      wrap(c, `<g fill="none" stroke-linecap="round" stroke-linejoin="round" stroke="#0a6b50" stroke-width="54"><path d="M290 130c-86 0-86 36-86 88 0 56-12 74-60 82 48 8 60 26 60 82 0 52 0 88 86 88"/><path d="M510 130c86 0 86 36 86 88 0 56 12 74 60 82-48 8-60 26-60 82 0 52 0 88-86 88"/></g>${bar(356, 212, 88, 176, o, 10)}`),
      wrap('#063f30', ['01100110', '11111111', '11111111', '11111111', '01111110', '00111100', '00011000'].map((r, y) => [...r].map((b, x) => bar(176 + x * 57, 102 + y * 57, 50, 50, b === '1' ? (y === 1 && x === 1 || y === 1 && x === 2 || y === 2 && x === 1 ? c : y > 3 ? '#c93a06' : o) : '#0a5541', 8)).join('')).join('')),
    ],
    me: [
      `<img src="site/assets/sleeve_me.webp" alt="" style="object-position:50% 72%">`,
      wrap('#ff7a1f', `<path d="M60 470C180 470 190 300 310 300s120 90 210 90 90-240 220-240" fill="none" stroke="#c94f00" stroke-width="34" stroke-linecap="round"/><path d="M60 456C180 456 190 286 310 286s120 90 210 90 90-240 220-240" fill="none" stroke="${c}" stroke-width="26" stroke-linecap="round" stroke-dasharray="2 46"/>${[[112, 440, '#2447d8'], [310, 286, '#0a6b50'], [520, 376, '#e92c45'], [716, 140, k]].map(([x, y, f]) => `<path d="M${x} ${y}c-52-62-62-84-62-112a62 62 0 0 1 124 0c0 28-10 50-62 112z" fill="${f}"/>${dot(x, y - 112, 24, c)}`).join('')}`),
      wrap(c, `<path d="M150 110h500a60 60 0 0 1 60 60v210a60 60 0 0 1-60 60H400L280 540v-100H150a60 60 0 0 1-60-60V170a60 60 0 0 1 60-60z" fill="${k}"/><g>${[0, 1, 2].map((i) => dot(280 + i * 120, 276, 38, [o, c, '#93e2c3'][i])).join('')}</g>`),
    ],
  };
})();
