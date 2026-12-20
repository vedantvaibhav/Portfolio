import * as THREE from 'three';

// Placeholder sticker texture: a die-cut white sticker with a label.
export function stickerTexture(label, hue = 0) {
  const W = 512, H = 384;
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const x = c.getContext('2d');
  const r = 70;
  const path = () => {
    x.beginPath();
    x.moveTo(r + 16, 16); x.arcTo(W - 16, 16, W - 16, H - 16, r); x.arcTo(W - 16, H - 16, 16, H - 16, r);
    x.arcTo(16, H - 16, 16, 16, r); x.arcTo(16, 16, W - 16, 16, r); x.closePath();
  };
  path(); x.fillStyle = '#fbf8f1'; x.fill();
  x.save(); x.translate(W / 2, H / 2); x.scale(0.84, 0.8); x.translate(-W / 2, -H / 2);
  path(); x.fillStyle = `hsl(${hue}, 55%, 72%)`; x.fill(); x.restore();
  x.setLineDash([22, 16]); x.lineWidth = 8; x.strokeStyle = 'rgba(40,40,40,.55)';
  x.save(); x.translate(W / 2, H / 2); x.scale(0.84, 0.8); x.translate(-W / 2, -H / 2); path(); x.stroke(); x.restore();
  x.fillStyle = '#2a2a2a'; x.font = '600 64px Inter, system-ui, sans-serif';
  x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(label, W / 2, H / 2);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}
