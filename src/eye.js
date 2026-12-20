import * as THREE from 'three';

// A cartoon eyeball: white sphere with an iris painted around its +Z pole,
// so `eye.lookAt(point)` aims the pupil at the point.
export function makeEyeMaterial({ iris = '#7a4a22', irisDark = '#3b200c', sclera = '#f7f3ee', size = 0.42, pupil = 0.17 } = {}) {
  const W = 512, H = 256;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(W, H);
  // canvas pixels are sRGB: take the colours' sRGB components
  const srgb = (h) => new THREE.Color(h).getRGB({ r: 0, g: 0, b: 0 }, THREE.SRGBColorSpace);
  const ci = srgb(iris), cd = srgb(irisDark), cs = srgb(sclera);
  for (let y = 0; y < H; y++) {
    const theta = (y + 0.5) / H * Math.PI;              // 0 at top
    for (let x = 0; x < W; x++) {
      const phi = (x + 0.5) / W * Math.PI * 2;
      // SphereGeometry vertex direction for this uv
      const dx = -Math.cos(phi) * Math.sin(theta);
      const dz = Math.sin(phi) * Math.sin(theta);
      const a = Math.acos(Math.max(-1, Math.min(1, dz)));   // angle from +Z
      let r = cs.r, g = cs.g, b = cs.b;                       // sclera
      // soft pink toward the back
      const back = Math.max(0, (a - 1.2) / 1.9);
      r -= back * 0.05; g -= back * 0.12; b -= back * 0.1;
      if (a < size) {
        const t = a / size;
        const ring = Math.pow(t, 3);
        r = ci.r * (1 - ring) + cd.r * ring;
        g = ci.g * (1 - ring) + cd.g * ring;
        b = ci.b * (1 - ring) + cd.b * ring;
        // radial streaks
        const ang = Math.atan2(Math.cos(theta), dx);
        const streak = 0.08 * Math.sin(ang * 38) * t;
        r += streak; g += streak * 0.7; b += streak * 0.4;
        if (a < pupil) { r = g = b = 0.03; }
        // tiny catch-light
      }
      // edge darkening right outside the iris
      if (a >= size && a < size + 0.03) { r *= 0.75; g *= 0.75; b *= 0.75; }
      const i = (y * W + x) * 4;
      img.data[i] = r * 255; img.data[i + 1] = g * 255; img.data[i + 2] = b * 255; img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return new THREE.MeshPhysicalMaterial({
    map: tex, roughness: 0.45, clearcoat: 1, clearcoatRoughness: 0.08, envMapIntensity: 1,
  });
}
