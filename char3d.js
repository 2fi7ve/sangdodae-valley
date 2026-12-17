// Sangdodae Valley 3D 생도 캐릭터: 몸·얼굴·제복 6종·모자 4종·조종사 헬멧 4종·포즈
import * as THREE from 'three';
import { RoundedBoxGeometry } from './vendor/RoundedBoxGeometry.js';

export const OUTFITS = [
  ['dong', '동근무복'], ['winterdress', '동정복'], ['summer', '하정복'],
  ['flight', '조종복'], ['ceremonial', '예복'], ['combat', '전투복']
];
export const HATS = [
  ['auto', '제복 모자'], ['h15', 'F-15 헬멧'], ['h21', 'KF-21 헬멧'], ['h16', 'F-16 헬멧'], ['h35', 'F-35 헬멧'], ['none', '벗기']
];
export const POSES = [['attention', '차렷'], ['parade_rest', '열중 쉬어'], ['salute', '경례'], ['hip', '허리손'], ['march', '행진']];

const C = {
  skin: 0xffe0c8, hair: 0x4a3226, navy: 0x2a3358, navyD: 0x1f2747, shirtBlue: 0xc9dcf2, white: 0xf4f5f8,
  black: 0x1c1c22, belt: 0x23232a, silver: 0xd5d9e2, gold: 0xe8b828, olive: 0x6f7752, cer: 0x1e2862, sash: 0xf2c21b
};

// ── 공용 재질 ──
const grad = (() => {
  const d = new Uint8Array([90, 90, 90, 255, 175, 175, 175, 255, 255, 255, 255, 255]);
  const t = new THREE.DataTexture(d, 3, 1, THREE.RGBAFormat);
  t.magFilter = t.minFilter = THREE.NearestFilter; t.needsUpdate = true; return t;
})();
const loader = new THREE.TextureLoader();
const texCache = {};
const tex = (url, rep) => {
  const k = url + (rep || '');
  if (!texCache[k]) {
    const t = loader.load(url); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
    if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep); }
    texCache[k] = t;
  }
  return texCache[k];
};
const toon = (color, map, extra) => new THREE.MeshToonMaterial(Object.assign({ color, gradientMap: grad, map: map || null }, extra || {}));
const OUT_MAT = new THREE.ShaderMaterial({
  uniforms: { th: { value: 0.016 } }, side: THREE.BackSide,
  vertexShader: 'uniform float th;void main(){vec3 p=position+normal*th;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.0);}',
  fragmentShader: 'void main(){gl_FragColor=vec4(0.11,0.09,0.1,1.0);}'
});
// 만화처럼 검은 외곽선을 붙인 메시
function M(geo, mat, outline = true) {
  const m = new THREE.Mesh(geo, mat);
  if (outline) { const o = new THREE.Mesh(geo, OUT_MAT); o.raycast = () => {}; m.add(o); }
  return m;
}
const flat = (w, h, map, opts) => new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial(Object.assign({ map, transparent: true, alphaTest: 0.05 }, opts || {})));
const canvasTex = (w, h, draw) => {
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h; draw(cv.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
};

// ── 얼굴 (머리 구의 앞쪽 u=0.25 에 그려요) ──
function faceTexture() {
  return canvasTex(1024, 512, (g, W, H) => {
    g.fillStyle = '#ffe0c8'; g.fillRect(0, 0, W, H);
    const cx = 256, ey = 262;
    // 볼
    for (const s of [-1, 1]) {
      const gr = g.createRadialGradient(cx + s * 92, ey + 44, 2, cx + s * 92, ey + 44, 34);
      gr.addColorStop(0, 'rgba(255,140,150,.75)'); gr.addColorStop(1, 'rgba(255,140,150,0)');
      g.fillStyle = gr; g.fillRect(cx + s * 92 - 40, ey + 4, 80, 80);
    }
    // 눈
    for (const s of [-1, 1]) {
      g.fillStyle = '#17171c'; g.beginPath(); g.ellipse(cx + s * 56, ey, 17, 22, 0, 0, 7); g.fill();
      g.fillStyle = '#fff'; g.beginPath(); g.arc(cx + s * 56 + 5, ey - 8, 6.5, 0, 7); g.fill();
      g.beginPath(); g.arc(cx + s * 56 - 6, ey + 7, 3, 0, 7); g.fill();
      // 눈썹
      g.strokeStyle = '#3b2a22'; g.lineWidth = 6; g.lineCap = 'round';
      g.beginPath(); g.moveTo(cx + s * 38, ey - 40); g.quadraticCurveTo(cx + s * 56, ey - 50, cx + s * 74, ey - 42); g.stroke();
    }
    // 입
    g.strokeStyle = '#7a3b34'; g.lineWidth = 5;
    g.beginPath(); g.moveTo(cx - 16, ey + 42); g.quadraticCurveTo(cx, ey + 56, cx + 16, ey + 42); g.stroke();
  });
}

// ── 뼈대 길이 ──
const HIP_Y = 0.84, SH = { x: 0.47, y: 0.72 }, UA = 0.36, FA = 0.34, TH = 0.42, SN = 0.39;

export function makeCharacter(opt = {}) {
  const root = new THREE.Group();
  const body = new THREE.Group(); root.add(body);
  const st = { outfit: 'dong', hat: 'auto', pose: 'attention', grade: 1, ...opt };
  const mats = {
    skin: toon(C.skin), hair: toon(C.hair), top: toon(C.navy), sleeve: toon(C.navy), cuff: toon(C.navy), hand: toon(C.skin),
    pants: toon(C.navy), shoe: toon(C.black, null, {}), dark: toon(C.belt)
  };

  // 몸통
  const torso = new THREE.Group(); torso.position.y = HIP_Y; body.add(torso);
  const torsoMesh = M(new RoundedBoxGeometry(0.86, 0.82, 0.52, 4, 0.16), mats.top); torsoMesh.position.y = 0.41; torso.add(torsoMesh);
  const pelvis = M(new RoundedBoxGeometry(0.8, 0.26, 0.48, 3, 0.12), mats.pants); pelvis.position.y = 0.02; torso.add(pelvis);
  const neck = M(new THREE.CylinderGeometry(0.13, 0.15, 0.16, 16), mats.skin); neck.position.y = 0.86; torso.add(neck);

  // 머리
  const head = new THREE.Group(); head.position.y = 0.82 + 0.6; torso.add(head);
  const skull = M(new THREE.SphereGeometry(0.6, 48, 32), toon(0xffffff, faceTexture()));
  skull.scale.set(1.06, 0.96, 1); head.add(skull);
  for (const s of [-1, 1]) { const e = M(new THREE.SphereGeometry(0.12, 16, 12), mats.skin); e.position.set(s * 0.62, -0.04, 0); e.scale.set(0.6, 1, 0.8); head.add(e); }
  const hair = new THREE.Group(); head.add(hair);
  {
    const top = M(new THREE.SphereGeometry(0.625, 40, 24, 0, Math.PI * 2, 0, 1.12), mats.hair); top.scale.set(1.07, 0.97, 1.03); hair.add(top);
    const back = M(new THREE.SphereGeometry(0.62, 40, 24, Math.PI * 0.95, Math.PI * 1.1, 0, 2.05), mats.hair); back.scale.set(1.07, 0.97, 1.03); hair.add(back);
    for (const [x, r] of [[-0.3, 0.2], [-0.08, 0.22], [0.16, 0.21], [0.36, 0.17]]) {
      const f = M(new THREE.SphereGeometry(r, 16, 12), mats.hair); f.position.set(x, 0.3, 0.36); f.scale.set(1.15, 0.6, 0.55); hair.add(f);
    }
    for (const s of [-1, 1]) { const sb = M(new THREE.SphereGeometry(0.16, 14, 10), mats.hair); sb.position.set(s * 0.58, 0.05, 0.12); sb.scale.set(0.5, 1.3, 0.8); hair.add(sb); }
  }
  const hatSlot = new THREE.Group(); head.add(hatSlot);

  // 팔다리: 관절 위치를 매 프레임 계산해서 막대를 붙여요
  const limb = (r, mat) => { const m = M(new THREE.CapsuleGeometry(r, 1, 6, 14), mat); body.add(m); return m; };
  const arms = [1, -1].map(s => ({
    s, upper: limb(0.115, mats.sleeve), upperSkin: limb(0.105, mats.skin), fore: limb(0.105, mats.cuff),
    hand: (() => { const h = M(new THREE.SphereGeometry(0.115, 16, 12), mats.hand); body.add(h); return h; })()
  }));
  const legs = [1, -1].map(s => ({
    s, thigh: limb(0.165, mats.pants), shin: limb(0.155, mats.pants),
    shoe: (() => { const g = new THREE.Group(); const sh = M(new RoundedBoxGeometry(0.28, 0.14, 0.4, 3, 0.06), mats.shoe); sh.position.set(0, 0.05, 0.06); g.add(sh); body.add(g); g.userData.m = sh; return g; })()
  }));
  const UP = new THREE.Vector3(0, 1, 0);
  const place = (m, a, b, r) => {
    const d = new THREE.Vector3().subVectors(b, a), L = d.length();
    m.position.copy(a).addScaledVector(d, 0.5);
    m.quaternion.setFromUnitVectors(UP, d.normalize());
    m.scale.set(1, Math.max(0.01, L - 0.05), 1);
    // 캡슐 끝 반구가 늘어나지 않도록 y만 길이로 늘린 뒤 반지름은 그대로
    m.userData.r = r;
  };
  // 캡슐(길이 1)을 길이 L로 늘리면 끝이 찌그러지므로, 각 막대는 길이에 맞춰 새 지오메트리를 써요
  const geoCache = {};
  const setLen = (m, r, L) => {
    const k = r.toFixed(3) + '_' + L.toFixed(2);
    if (!geoCache[k]) geoCache[k] = new THREE.CapsuleGeometry(r, Math.max(0.01, L), 6, 14);
    if (m.geometry !== geoCache[k]) { m.geometry = geoCache[k]; if (m.children[0]) m.children[0].geometry = geoCache[k]; }
    m.scale.set(1, 1, 1);
  };
  const bone = (m, a, b, r) => { place(m, a, b, r); setLen(m, r, a.distanceTo(b)); };
  const ik = (S, T, a, b, pole) => {
    const d0 = new THREE.Vector3().subVectors(T, S); let d = d0.length();
    const dir = d0.clone().normalize(); d = Math.min(d, (a + b) * 0.999);
    const along = (a * a - b * b + d * d) / (2 * d), h = Math.sqrt(Math.max(0, a * a - along * along));
    const p = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
    const E = S.clone().addScaledVector(dir, along).addScaledVector(p, h);
    return [E, S.clone().addScaledVector(dir, d)];
  };

  // ── 옷 꾸밈 (옷 바꿀 때마다 새로) ──
  let deco = new THREE.Group(); torso.add(deco);
  let armDeco = [];
  const board = (img, s) => {
    const g = new THREE.Group();
    const b = M(new RoundedBoxGeometry(0.2, 0.04, 0.3, 2, 0.015), toon(C.navyD));
    g.add(b);
    const top = flat(0.3, 0.17, tex(img)); top.rotation.set(-Math.PI / 2, 0, Math.PI / 2 * s); top.position.y = 0.022; g.add(top);
    g.position.set(s * 0.34, 0.83, 0); g.rotation.z = -s * 0.32; return g;
  };
  function buildOutfit() {
    torso.remove(deco); deco = new THREE.Group(); torso.add(deco);
    armDeco.forEach(m => body.remove(m)); armDeco = [];
    const o = st.outfit, gN = Math.min(4, Math.max(1, st.grade | 0));
    const camo = tex('camo.png', 3);
    const col = { dong: C.navy, winterdress: C.navyD, summer: C.white, flight: C.olive, ceremonial: C.cer, combat: 0xffffff }[o];
    const pantsCol = { flight: C.olive, ceremonial: C.white, combat: 0xffffff }[o] || C.navy;
    mats.top.color.set(col); mats.top.map = o === 'combat' ? camo : null; mats.top.needsUpdate = true;
    mats.sleeve.color.set(col); mats.sleeve.map = mats.top.map; mats.sleeve.needsUpdate = true;
    mats.cuff.color.set(o === 'summer' ? C.skin : col); mats.cuff.map = o === 'combat' ? camo : null; mats.cuff.needsUpdate = true;
    mats.pants.color.set(pantsCol); mats.pants.map = o === 'combat' ? camo : null; mats.pants.needsUpdate = true;
    mats.hand.color.set(o === 'ceremonial' ? C.white : C.skin);
    mats.shoe.color.set(o === 'ceremonial' ? C.white : C.black);
    const boots = o === 'combat' || o === 'flight';
    legs.forEach(l => { l.shoe.userData.m.scale.set(1, boots ? 1.9 : 1, 1); l.shoe.userData.m.position.y = boots ? 0.1 : 0.05; });
    arms.forEach(a => { a.short = o === 'summer'; a.upperSkin.visible = a.short; });
    const F = 0.265; // 가슴 앞면 z
    const add = (m, x, y, z) => { m.position.set(x, y, z); deco.add(m); return m; };
    const belt = (c, h = 0.1) => add(M(new RoundedBoxGeometry(0.9, h, 0.56, 2, 0.04), toon(c)), 0, 0.12, 0);
    const buckle = () => add(M(new RoundedBoxGeometry(0.12, 0.08, 0.03, 2, 0.01), toon(C.silver)), 0, 0.12, 0.285);
    const pocket = (x, y, c) => { const p = add(M(new RoundedBoxGeometry(0.2, 0.17, 0.03, 2, 0.02), toon(c)), x, y, F); const f = add(M(new RoundedBoxGeometry(0.22, 0.06, 0.04, 2, 0.02), toon(c)), x, y + 0.08, F + 0.01); return [p, f]; };
    const collar = (c, open) => {
      for (const s of [-1, 1]) { const k = add(M(new THREE.ConeGeometry(0.12, 0.2, 3), toon(c)), s * 0.1, 0.74, 0.2); k.rotation.set(0.35, 0, s * 2.6); k.scale.set(1, 1, 0.4); }
    };
    const tie = (c, stripes) => {
      const t = canvasTex(32, 128, (g, w, h) => { g.fillStyle = c; g.fillRect(0, 0, w, h); if (stripes) { g.strokeStyle = stripes; g.lineWidth = 6; for (let y = -40; y < h + 40; y += 22) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y + 22); g.stroke(); } } });
      const k = add(M(new THREE.ConeGeometry(0.035, 0.06, 4), toon(0xffffff, t)), 0, 0.72, F + 0.01); k.rotation.x = Math.PI;
      const b = add(M(new RoundedBoxGeometry(0.075, 0.46, 0.02, 2, 0.01), toon(0xffffff, t)), 0, 0.47, F + 0.005);
      const tip = add(M(new THREE.ConeGeometry(0.053, 0.07, 4), toon(0xffffff, t)), 0, 0.215, F + 0.005); tip.rotation.set(Math.PI, Math.PI / 4, 0); tip.scale.z = 0.3;
    };
    const shirtV = (c) => { const v = add(M(new THREE.ConeGeometry(0.15, 0.24, 3), toon(c)), 0, 0.71, 0.21); v.rotation.set(Math.PI + 0.25, 0, 0); v.scale.z = 0.35; };
    const nameplate = () => add(flat(0.17, 0.06, canvasTex(170, 60, (g) => { g.fillStyle = '#111'; g.fillRect(0, 0, 170, 60); g.fillStyle = '#fff'; g.font = 'bold 36px sans-serif'; g.textAlign = 'center'; g.fillText('상도대', 85, 43); })), -0.2, 0.6, F + 0.03);
    const buttons = (xs, c, from = 0.62, to = 0.24, step = 0.12) => xs.forEach(x => { for (let y = from; y >= to; y -= step) add(M(new THREE.SphereGeometry(0.026, 10, 8), toon(c), false), x, y, F + 0.012); });

    if (o === 'dong') {
      shirtV(C.shirtBlue); tie('#2a3358', '#9db4d6'); collar(C.navy); pocket(-0.2, 0.47, 0x2c375e); pocket(0.2, 0.47, 0x2c375e); nameplate();
      belt(C.belt); buckle();
      for (const s of [-1, 1]) deco.add(board('board_' + gN + '.png', s));
    } else if (o === 'winterdress') {
      shirtV(C.white); tie('#15151b');
      for (const s of [-1, 1]) { const l = add(M(new THREE.ConeGeometry(0.16, 0.5, 3), toon(0x1a2038)), s * 0.13, 0.55, 0.235); l.rotation.set(Math.PI, 0, s * 0.35); l.scale.z = 0.2; }
      buttons([0], C.gold, 0.4, 0.1, 0.13); pocket(-0.22, 0.25, 0x252c4c); pocket(0.22, 0.25, 0x252c4c); nameplate();
      for (const s of [-1, 1]) { deco.add(board('board_' + gN + '.png', s)); const e = add(flat(0.1, 0.06, tex('emblem.png')), s * 0.2, 0.73, 0.22); e.rotation.y = s * 0.3; }
      arms.forEach(a => { const b = M(new THREE.CylinderGeometry(0.118, 0.118, 0.05, 16), toon(C.black)); body.add(b); armDeco.push(b); a.band = b; });
    } else if (o === 'summer') {
      collar(C.white); shirtV(0xe8e9ee); pocket(-0.2, 0.47, 0xe9eaef); pocket(0.2, 0.47, 0xe9eaef); buttons([0], 0xe0e2e8, 0.6, 0.2, 0.13); nameplate();
      belt(C.belt); buckle();
      for (const s of [-1, 1]) deco.add(board('board_' + gN + '.png', s));
    } else if (o === 'flight') {
      add(M(new RoundedBoxGeometry(0.018, 0.66, 0.02, 1, 0.005), toon(0xa8ad98), false), 0, 0.42, F + 0.005);
      collar(C.olive);
      const n = add(flat(0.24, 0.124, tex('name_patch.png')), -0.2, 0.58, F + 0.012);
      const ac = add(flat(0.17, 0.17, tex('academy_patch.png')), 0.21, 0.58, F + 0.012);
      pocket(-0.2, 0.36, 0x666e4a); pocket(0.2, 0.36, 0x666e4a);
      belt(0x5d6545, 0.09);
      for (const s of [-1, 1]) deco.add(board('fboard_' + gN + '.png', s));
    } else if (o === 'ceremonial') {
      add(M(new THREE.CylinderGeometry(0.17, 0.2, 0.1, 18), toon(C.cer)), 0, 0.83, 0);
      buttons([-0.14, 0.14], C.silver, 0.66, 0.28, 0.1);
      for (const y of [0.5, 0.36]) for (const s of [-1, 1]) { const c = add(M(new THREE.TorusGeometry(0.05, 0.008, 6, 16, Math.PI), toon(C.silver), false), s * 0.14, y, F + 0.012); c.rotation.z = Math.PI; }
      belt(C.sash, 0.15); add(M(new RoundedBoxGeometry(0.1, 0.1, 0.03, 2, 0.01), toon(C.gold)), 0, 0.12, 0.29);
      const tas = add(new THREE.Group(), 0.2, 0.04, 0.27);
      tas.add(M(new THREE.CylinderGeometry(0.02, 0.05, 0.22, 10), toon(C.gold)));
      for (const s of [-1, 1]) {
        const ep = add(new THREE.Group(), s * 0.33, 0.84, 0); ep.rotation.z = -s * 0.32;
        ep.add(M(new RoundedBoxGeometry(0.22, 0.05, 0.3, 2, 0.02), toon(C.gold)));
        const fr = M(new THREE.CylinderGeometry(0.15, 0.17, 0.1, 18, 1, true), toon(0xd9a51c, null, { side: THREE.DoubleSide })); fr.position.set(s * 0.09, -0.05, 0); fr.scale.z = 0.9; ep.add(fr);
      }
    } else if (o === 'combat') {
      collar(0xffffff); deco.children.slice(-2).forEach(k => { k.material = toon(0xffffff, camo); });
      pocket(-0.2, 0.5, 0xffffff); pocket(0.2, 0.5, 0xffffff); deco.children.slice(-4).forEach(k => { k.material = toon(0xe8e8e8, camo); });
      add(flat(0.1, 0.1, tex('rank_' + gN + '.png')), 0, 0.62, F + 0.02);
      add(M(new RoundedBoxGeometry(0.018, 0.6, 0.02, 1, 0.005), toon(0x4d5438), false), 0, 0.42, F + 0.003);
      belt(0x3b3f2c, 0.09); buckle();
    }
    // 바지 옆줄 (예복)
    legs.forEach(l => { if (l.stripe) { body.remove(l.stripe); l.stripe = null; } });
    if (o === 'ceremonial') legs.forEach(l => { const s = M(new THREE.CapsuleGeometry(0.03, 1, 4, 8), toon(C.cer), false); body.add(s); l.stripe = s; });
    buildHat();
  }

  // ── 모자 ──
  function buildHat() {
    hatSlot.clear();
    let h = st.hat === 'auto' ? { dong: 'garrison', flight: 'garrison', winterdress: 'peaked', summer: 'peaked', ceremonial: 'shako', combat: 'combat' }[st.outfit] : st.hat;
    hair.children.forEach(c => c.visible = true);
    if (h === 'none') return;
    const g = new THREE.Group(); hatSlot.add(g);
    if (h === 'garrison') {
      const sh = new THREE.Shape();
      sh.moveTo(-0.7, 0); sh.lineTo(0.7, 0); sh.quadraticCurveTo(0.78, 0.22, 0.7, 0.4); sh.quadraticCurveTo(0.2, 0.3, -0.3, 0.32); sh.quadraticCurveTo(-0.66, 0.32, -0.74, 0.2); sh.closePath();
      const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.84, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.04, bevelSegments: 3, curveSegments: 16 });
      geo.translate(0, 0, -0.42); geo.rotateY(-Math.PI / 2);
      const p = geo.attributes.position;
      for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = 1 - 0.7 * Math.min(1, Math.max(0, y / 0.4)) ** 1.3; p.setX(i, p.getX(i) * k); }
      geo.computeVertexNormals();
      const cap = M(geo, toon(C.navy)); g.add(cap);
      // 흰 줄
      for (const s of [-1, 1]) {
        const pts = [[-0.68, 0.14], [-0.2, 0.17], [0.3, 0.2], [0.68, 0.26]].map(([z, y]) => new THREE.Vector3(s * (0.46 * (1 - 0.7 * (y / 0.4) ** 1.3) + 0.012), y, z));
        g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, 0.012, 6), toon(C.white)));
      }
      const e = flat(0.3, 0.18, tex('emblem.png')); e.position.set(0.0, 0.17, 0.62); e.rotation.y = 0; g.add(e);
      g.position.set(-0.04, 0.36, 0.0); g.rotation.set(-0.08, 0, 0.14); g.scale.set(1.05, 1, 1);
      hair.children[0].visible = false;
    } else if (h === 'peaked') {
      const prof = [[0, 0.44], [0.4, 0.44], [0.72, 0.4], [0.76, 0.34], [0.66, 0.2], [0.62, 0.12]].map(([x, y]) => new THREE.Vector2(x, y));
      g.add(M(new THREE.LatheGeometry(prof, 48), toon(0x34406e)));
      g.add(M(new THREE.CylinderGeometry(0.625, 0.62, 0.16, 48), toon(C.black)));
      const pip = new THREE.Mesh(new THREE.TorusGeometry(0.632, 0.018, 8, 48), toon(C.white)); pip.rotation.x = Math.PI / 2; pip.position.y = 0.05; g.add(pip);
      const vs = new THREE.Shape(); vs.absellipse(0, 0, 0.6, 0.36, Math.PI, 2 * Math.PI, false); vs.lineTo(0.6, 0);
      const vg = new THREE.ExtrudeGeometry(vs, { depth: 0.025, bevelEnabled: true, bevelSize: 0.01, bevelThickness: 0.01, curveSegments: 24 });
      const vis = M(vg, toon(0x0f0f14, null, {})); vis.rotation.x = Math.PI / 2 + 0.38; vis.position.set(0, -0.06, 0.3); vis.scale.y = -1; g.add(vis);
      const e = flat(0.36, 0.22, tex('emblem.png')); e.position.set(0, 0.28, 0.715); e.rotation.x = -0.25; g.add(e);
      g.position.set(0, 0.2, 0.02); g.rotation.x = -0.1;
      hair.children[0].visible = false;
    } else if (h === 'shako') {
      const t = canvasTex(1024, 512, (c, W, H) => {
        c.fillStyle = '#f5f6f9'; c.fillRect(0, 0, W, H);
        const x0 = W / 2; c.fillStyle = '#1f2a5c';
        c.fillRect(x0 - 150, 70, 40, 360); c.fillRect(x0 + 110, 70, 40, 360);
        c.beginPath(); c.moveTo(x0 - 100, 110); c.lineTo(x0 - 40, 110); c.lineTo(x0, 200); c.lineTo(x0 + 40, 110); c.lineTo(x0 + 100, 110); c.lineTo(x0 + 100, 380); c.lineTo(x0 + 50, 380); c.lineTo(x0 + 50, 260); c.lineTo(x0, 330); c.lineTo(x0 - 50, 260); c.lineTo(x0 - 50, 380); c.lineTo(x0 - 100, 380); c.closePath(); c.fill();
        c.fillStyle = '#1f2a5c'; c.fillRect(0, 470, W, 42);
      });
      const cyl = M(new THREE.CylinderGeometry(0.6, 0.64, 0.95, 48, 1, false, Math.PI), toon(0xffffff, t)); cyl.position.y = 0.38; g.add(cyl);
      const top = M(new THREE.CylinderGeometry(0.6, 0.6, 0.02, 48), toon(C.white)); top.position.y = 0.86; g.add(top);
      const vs = new THREE.Shape(); vs.absellipse(0, 0, 0.6, 0.3, Math.PI, 2 * Math.PI, false); vs.lineTo(0.6, 0);
      const vis = M(new THREE.ExtrudeGeometry(vs, { depth: 0.02, bevelEnabled: false, curveSegments: 24 }), toon(0x0f0f14)); vis.rotation.x = Math.PI / 2 + 0.35; vis.position.set(0, -0.08, 0.32); vis.scale.y = -1; g.add(vis);
      const plume = new THREE.Group(); plume.position.set(0, 0.86, 0.12); g.add(plume);
      for (let i = 0; i < 14; i++) {
        const f = M(new THREE.SphereGeometry(0.11, 12, 10), toon(0xffffff)); const a = i * 2.4, r = 0.05 + (i % 3) * 0.03;
        f.position.set(Math.cos(a) * r, 0.12 + i * 0.045, Math.sin(a) * r * 0.6); f.scale.set(0.7, 1.9, 0.7); f.rotation.z = Math.cos(a) * 0.4; plume.add(f);
      }
      const strap = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.015, 6, 40, Math.PI * 0.8), toon(C.gold)); strap.rotation.set(0, 0, Math.PI * 1.1); strap.position.set(0, -0.08, 0.05); strap.scale.set(1, 0.4, 1); g.add(strap);
      g.position.set(0, 0.12, 0); hair.children[0].visible = false;
    } else if (h === 'combat') {
      const camo = tex('camo.png', 2);
      const crown = M(new THREE.SphereGeometry(0.66, 40, 20, 0, Math.PI * 2, 0, Math.PI / 2), toon(0xeeeeee, camo)); crown.scale.set(1.0, 0.62, 1.0); g.add(crown);
      const band = M(new THREE.CylinderGeometry(0.66, 0.66, 0.14, 40, 1, true), toon(0xeeeeee, camo, { side: THREE.DoubleSide })); band.position.y = -0.06; g.add(band);
      const bs = new THREE.Shape(); bs.absellipse(0, 0, 0.5, 0.42, Math.PI, 2 * Math.PI, false); bs.lineTo(0.5, 0);
      const bill = M(new THREE.ExtrudeGeometry(bs, { depth: 0.03, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, curveSegments: 20 }), toon(0xeeeeee, camo)); bill.rotation.x = Math.PI / 2 + 0.12; bill.scale.y = -1; bill.position.set(0, -0.11, 0.5); g.add(bill);
      const rk = flat(0.2, 0.2, tex('rank_' + Math.min(4, Math.max(1, st.grade | 0)) + '.png')); rk.position.set(0, 0.2, 0.62); rk.rotation.x = -0.35; g.add(rk);
      g.position.set(0, 0.24, 0); g.rotation.x = -0.06; hair.children[0].visible = false;
    } else if (/^h\d+$/.test(h)) {
      const V = { h15: [0xb9bdc5, 0x24272f], h21: [0x6e7380, 0x1f222a], h16: [0xd2d5da, 0x2c2f38], h35: [0x585e6b, 0x26314f] }[h];
      const shell = toon(V[0]), visor = new THREE.MeshPhongMaterial({ color: V[1], shininess: 40, specular: 0x3a4458 });
      const sh1 = M(new THREE.SphereGeometry(0.74, 48, 28, Math.PI / 2 + 1.0, Math.PI * 2 - 2.0, 0, 2.1), shell); g.add(sh1);
      const sh2 = M(new THREE.SphereGeometry(0.74, 48, 12, 0, Math.PI * 2, 0, 0.72), shell); g.add(sh2);
      const vz = M(new THREE.SphereGeometry(0.765, 40, 16, Math.PI / 2 - 1.05, 2.1, 0.68, 0.82), visor); g.add(vz);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.035, 8, 40, 2.3), toon(0x3a3d45)); rim.rotation.set(Math.PI / 2 - 0.62, 0, Math.PI * 0.5 - 1.15 + Math.PI); rim.position.y = 0.15; g.add(rim);
      for (const s of [-1, 1]) { const ec = M(new THREE.CylinderGeometry(0.22, 0.22, 0.12, 24), toon(0x3b3e47)); ec.rotation.z = Math.PI / 2; ec.position.set(s * 0.72, -0.08, -0.02); g.add(ec); }
      // 산소마스크 + 호스
      const mask = M(new THREE.LatheGeometry([[0.0, 0], [0.24, 0.0], [0.27, 0.12], [0.18, 0.3], [0.08, 0.36], [0, 0.36]].map(([x, y]) => new THREE.Vector2(x, y)), 24), toon(0x7d818b)); mask.rotation.x = Math.PI / 2; mask.position.set(0, -0.3, 0.42); mask.scale.set(1, 1, 0.8); g.add(mask);
      const hose = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[0, -0.38, 0.75], [0, -0.62, 0.72], [0.12, -0.85, 0.55], [0.28, -1.05, 0.5]].map(a => new THREE.Vector3(...a))), 30, 0.05, 10), toon(0x50535c)); g.add(hose);
      for (const s of [-1, 1]) { const st2 = new THREE.Mesh(new THREE.CapsuleGeometry(0.025, 0.42, 4, 8), toon(0x2e3037)); st2.position.set(s * 0.42, -0.08, 0.42); st2.rotation.set(0.5, 0, s * 0.9); g.add(st2); }
      if (h === 'h35') { const hmd = M(new RoundedBoxGeometry(0.3, 0.1, 0.16, 2, 0.04), toon(0x2b2e36)); hmd.position.set(0, 0.58, 0.42); hmd.rotation.x = 0.7; g.add(hmd); }
      if (h === 'h21') { const strip = new THREE.Mesh(new THREE.TorusGeometry(0.745, 0.02, 6, 40, Math.PI), toon(0xc9a227)); strip.rotation.set(0, Math.PI / 2, 0); g.add(strip); }
      g.position.set(0, 0.06, 0); hair.children.forEach(c => c.visible = false);
    }
  }

  // ── 포즈 ──
  const tmp = { S: new THREE.Vector3(), T: new THREE.Vector3() };
  let blend = {}; // 손발 목표를 부드럽게 따라가요
  const lerpV = (k, v, a) => { if (!blend[k]) blend[k] = v.clone(); blend[k].lerp(v, a); return blend[k]; };
  function update(t, dt = 1 / 60) {
    const p = st.pose, a = 1 - Math.exp(-dt * 10);
    const breathe = Math.sin(t * 2.2) * 0.012;
    let bob = 0, sw = 0;
    if (p === 'march') { sw = Math.sin(t * 6.2); bob = Math.abs(Math.cos(t * 6.2)) * 0.05; }
    torso.position.y = HIP_Y + bob; torsoMesh.scale.set(1 + breathe * 0.5, 1 + breathe, 1 + breathe * 0.5);
    head.rotation.set(p === 'salute' ? -0.04 : 0, 0, Math.sin(t * 1.3) * 0.02);
    const wide = p === 'parade_rest' ? 0.14 : 0;
    // 다리
    legs.forEach(l => {
      const H = new THREE.Vector3(l.s * 0.19, HIP_Y + bob, 0);
      const ph = p === 'march' ? sw * l.s : 0;
      const lift = p === 'march' ? Math.max(0, Math.cos(t * 6.2 + (l.s > 0 ? 0 : Math.PI))) * 0.12 : 0;
      const Ft = lerpV('f' + l.s, new THREE.Vector3(l.s * (0.19 + wide), 0.07 + lift, ph * 0.22), a);
      const [K, A] = ik(H, Ft, TH, SN, new THREE.Vector3(0, 0, 1));
      bone(l.thigh, H, K, 0.165); bone(l.shin, K, A, 0.155);
      l.shoe.position.set(A.x, 0, A.z); l.shoe.position.y = Math.max(0, A.y - 0.07);
      if (l.stripe) { const o = new THREE.Vector3(l.s * 0.165, 0, 0); bone(l.stripe, H.clone().add(o), K.clone().add(o), 0.03); }
    });
    // 팔
    arms.forEach(r => {
      const s = r.s; // +1 = 캐릭터 왼팔(화면 오른쪽), -1 = 오른팔
      const S = new THREE.Vector3(s * SH.x, HIP_Y + bob + SH.y, 0);
      let T, pole = new THREE.Vector3(s * 0.4, 0, -1);
      if (p === 'salute' && s < 0) { T = new THREE.Vector3(-0.47, HIP_Y + 0.82 + 0.86, 0.42); pole = new THREE.Vector3(-1, -0.2, -0.1); }
      else if (p === 'parade_rest') { T = new THREE.Vector3(s * 0.08, HIP_Y + 0.16, -0.38); pole = new THREE.Vector3(s, -0.3, 0.1); }
      else if (p === 'hip') { T = new THREE.Vector3(s * 0.5, HIP_Y + 0.24, 0.02); pole = new THREE.Vector3(s, 0.2, -0.3); }
      else if (p === 'march') { T = new THREE.Vector3(s * 0.56, HIP_Y + 0.08, -sw * s * 0.3); pole = new THREE.Vector3(s * 0.3, 0, -1); }
      else T = new THREE.Vector3(s * 0.58, HIP_Y + 0.05, 0.03);
      T = lerpV('a' + s, T, a);
      const [E, W] = ik(S, T, UA, FA, pole);
      const short = r.short;
      bone(r.upper, S, short ? S.clone().lerp(E, 0.55) : E, short ? 0.125 : 0.115);
      if (short) bone(r.upperSkin, S, E, 0.1);
      bone(r.fore, E, W, short ? 0.098 : 0.105);
      r.hand.position.copy(W).add(new THREE.Vector3().subVectors(W, E).normalize().multiplyScalar(0.06));
      if (r.band) { r.band.position.copy(E).lerp(W, 0.8); r.band.quaternion.setFromUnitVectors(UP, new THREE.Vector3().subVectors(W, E).normalize()); }
    });
    if (p === 'salute') { const r = arms[1]; r.hand.scale.set(1.15, 0.7, 1.25); } else arms[1].hand.scale.set(1, 1, 1);
  }

  function set(o) {
    const prev = { ...st }; Object.assign(st, o);
    if (prev.outfit !== st.outfit || prev.grade !== st.grade || !root.userData.built) { buildOutfit(); root.userData.built = 1; }
    else if (prev.hat !== st.hat) buildHat();
  }
  set({});
  update(0, 1);
  return { root, set, update, state: st };
}
