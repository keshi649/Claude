// 渲染引擎：每一帧只由时间 t 决定。
// 镜头画到线性、高动态的缓冲 → 转场混合 → （快镜头）多次子帧平均当运动模糊 → 辉光 → 调色、暗角、颗粒 → 水印和小印章
import * as THREE from 'three';
import { NOISE } from './glsl.js';
import { clamp } from './util.js';

export const W = 1920, H = 1080;
const VERT = 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }';

export class Engine {
  constructor(canvas, { scale = 1, fps = 30 } = {}) {
    this.scale = scale; this.fps = fps; this.w = Math.round(W * scale); this.h = Math.round(H * scale);
    const r = (this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, preserveDrawingBuffer: true, stencil: false }));
    r.setPixelRatio(1); r.setSize(this.w, this.h, false); r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.autoClear = false;
    const T = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o });
    this.T = T;
    this.scn = [0, 1].map(() => T(this.w, this.h, { depthBuffer: true, samples: 4 }));
    this.mix = T(this.w, this.h); this.acc = T(this.w, this.h, { type: THREE.FloatType }); this.tmp = T(this.w, this.h);
    this.bl = []; let bw = this.w / 2, bh = this.h / 2; for (let i = 0; i < 6; i++) { bw = Math.max(4, Math.round(bw / (i ? 2 : 1))); bh = Math.max(4, Math.round(bh / (i ? 2 : 1))); this.bl.push([T(bw, bh), T(bw, bh)]); }
    this.quadScene = new THREE.Scene(); this.quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), null); this.quad.frustumCulled = false; this.quadScene.add(this.quad);
    this.mCopy = this.fs('uniform sampler2D tA; uniform float k; void main(){ gl_FragColor=vec4(texture2D(tA,vUv).rgb*k,1.); }', { tA: null, k: 1 }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true });
    this.mBright = this.fs('uniform sampler2D tA; uniform float th; void main(){ vec3 c=min(texture2D(tA,vUv).rgb,vec3(12.)); float l=max(c.r,max(c.g,c.b)); gl_FragColor=vec4(c*smoothstep(th,th+.5,l),1.); }', { tA: null, th: 0.9 });
    this.mBlur = this.fs(`uniform sampler2D tA; uniform vec2 d; void main(){ vec3 s=texture2D(tA,vUv).rgb*.2270270; s+=(texture2D(tA,vUv+d*1.3846).rgb+texture2D(tA,vUv-d*1.3846).rgb)*.3162162; s+=(texture2D(tA,vUv+d*3.2308).rgb+texture2D(tA,vUv-d*3.2308).rgb)*.0702703; gl_FragColor=vec4(s,1.); }`, { tA: null, d: new THREE.Vector2() });
    this.ov = document.createElement('canvas'); this.ov.width = this.w; this.ov.height = this.h; this.ovc = this.ov.getContext('2d');
    this.ovT = new THREE.CanvasTexture(this.ov); this.ovT.colorSpace = THREE.NoColorSpace; this.ovT.generateMipmaps = false; this.ovT.minFilter = THREE.LinearFilter;
    this.mFinal = this.fs(`${NOISE}
      uniform sampler2D tA,b0,b1,b2,b3,b4,b5,tO; uniform float bloom,expo,sat,con,vig,grain,frame,flash,fade,chroma,zoom; uniform vec2 shake,px; uniform vec3 flashCol,tint;
      vec3 S(vec2 u){ u=clamp(u,.0008,.9992); return texture2D(tA,u).rgb; }
      vec3 tone(vec3 c){ vec3 x=max(c-.72,0.); return min(c,.72)+.28*(1.-exp(-x/.28)); } // 0.72 以下原样，往上慢慢收住，不改底图的颜色
      void main(){ vec2 u=(vUv-.5)/zoom+.5+shake; vec2 d=(u-.5); float q=dot(d,d);
        vec3 c=chroma>.001?vec3(S(u+d*q*chroma*.02).r,S(u).g,S(u-d*q*chroma*.02).b):S(u);
        vec3 b=texture2D(b0,u).rgb*.16+texture2D(b1,u).rgb*.2+texture2D(b2,u).rgb*.22+texture2D(b3,u).rgb*.2+texture2D(b4,u).rgb*.14+texture2D(b5,u).rgb*.1;
        c+=b*bloom; c*=expo*tint; c=mix(c,flashCol*1.25,flash);
        c=tone(c); c=toGam(c); float l=luma(c); c=mix(vec3(l),c,sat); c=(c-.5)*con+.5;
        float v=smoothstep(.95,.25,length(d*vec2(1.05,1.18))); c*=mix(1.,v,vig);
        float g=hash13(vec3(floor(gl_FragCoord.xy/px.x),frame*1.7))-.5; c+=g*grain*(1.-.6*luma(c));
        c*=1.-fade; vec4 o=texture2D(tO,vUv); c=mix(c,o.rgb/max(o.a,.001),o.a); gl_FragColor=vec4(clamp(c,0.,1.),1.); }`,
      { tA: null, b0: null, b1: null, b2: null, b3: null, b4: null, b5: null, tO: null, bloom: 0.5, expo: 1, sat: 1, con: 1, vig: 0.35, grain: 0.035, frame: 0, flash: 0, fade: 0, chroma: 0.3, zoom: 1, shake: new THREE.Vector2(), px: new THREE.Vector2(2 * scale, 1), flashCol: new THREE.Color(1, 0.96, 0.86), tint: new THREE.Color(1, 1, 1) });
    this.tex = {}; this.shots = []; this.trans = []; this.fx = [];
  }
  // 全屏着色器
  fs(frag, uni, opt = {}) { const u = {}; for (const k in uni) u[k] = { value: uni[k] }; return new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: 'precision highp float; varying vec2 vUv;\n' + frag, uniforms: u, depthTest: false, depthWrite: false, ...opt }); }
  pass(mat, target, set) { if (set) for (const k in set) mat.uniforms[k].value = set[k]; this.quad.material = mat; this.r.setRenderTarget(target); this.r.render(this.quadScene, this.quadCam); }
  async load(map, base = '图/') { // 名字 → 贴图（sRGB 原样读入，着色器里自己转线性）
    await Promise.all(Object.entries(map).map(([k, f]) => new Promise((ok) => new THREE.TextureLoader().load(encodeURI(base + f), (t) => { t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.name = k; this.tex[k] = t; ok(); }, undefined, () => { console.warn('缺图 ' + f); this.tex[k] = this.blank(); ok(); }))));
  }
  blank() { const d = new THREE.DataTexture(new Uint8Array([90, 90, 100, 0]), 1, 1); d.needsUpdate = true; return d; }
  setTimeline({ shots, trans = [], fx = [] }) { this.shots = shots; this.trans = trans; this.fx = fx; for (const s of shots) if (s.init) s.init(this); }
  drawShot(s, t, target) {
    const r = this.r; s.frame(t - s.start, t, this);
    r.setRenderTarget(target); r.setClearColor(s.clear ? new THREE.Color(...s.clear) : 0x000000, 1); r.clear(true, true, false);
    for (const L of s.layers) { if (L.off) continue; L.camera.aspect = W / H; L.camera.updateProjectionMatrix(); if (L.clearDepth) r.clearDepth(); r.render(L.scene, L.camera); }
    if (!s.layers.length) r.render(this.quadScene0 ??= new THREE.Scene(), this.quadCam);
    if (s.post) { this.blit(target, this.tmp); s.post(this, target, t - s.start); }
    return target;
  }
  blit(a, b) { this.r.setRenderTarget(b); this.r.setClearColor(0, 1); this.r.clear(true, false, false); this.pass(this.mCopy, b, { tA: a.texture, k: 1 }); }
  compose(t, keep) { // 一个时刻的画面（线性），画到 this.mix。keep：转场里两边的场景沿用上一次画好的，只重画转场本身
    const S = this.shots; let a = null; for (const s of S) if (t >= s.start && t < s.end) a = s; a ||= S[S.length - 1];
    const tr = this.trans.find((x) => t >= x.t0 && t < x.t1);
    if (tr) { const A = S.find((s) => s.name === tr.a), B = S.find((s) => s.name === tr.b); const p = (t - tr.t0) / (tr.t1 - tr.t0); if (!keep) { this.drawShot(A, t, this.scn[0]); if (p >= (tr.bAt || 0)) this.drawShot(B, t, this.scn[1]); } tr.draw(this, this.scn[0].texture, this.scn[1].texture, p, t, this.mix); this.cur = p < 0.5 ? A : B; }
    else { this.drawShot(a, t, this.scn[0]); this.blit(this.scn[0], this.mix); this.cur = a; }
  }
  fxAt(t) {
    const o = { sx: 0, sy: 0, zoom: 1, chroma: 0, flash: 0, fade: 0, col: null };
    for (const f of this.fx) { const d = t - f.t; if (d < 0 || d > (f.dur || 1.2)) continue; const a = f.amp ?? 1, e = Math.exp(-d * (f.decay || 8));
      if (f.k === 'hit') { o.sx += Math.sin(d * 71 + f.t * 13) * 0.0075 * a * e; o.sy += Math.cos(d * 83 + f.t * 7) * 0.0085 * a * e; o.zoom *= 1 + 0.045 * a * Math.exp(-d * 7); o.chroma += 3 * a * e; }
      else if (f.k === 'flash') { const v = a * (f.rise && d < f.rise ? d / f.rise : Math.exp(-(d - (f.rise || 0)) * (f.decay || 8))); if (v > o.flash) { o.flash = Math.min(1, v); o.col = f.col; } }
      else if (f.k === 'rumble') { const k = Math.min(1, d / (f.rise || 0.4)) * a; o.sx += Math.sin(t * 97) * 0.0022 * k; o.sy += Math.cos(t * 113) * 0.0026 * k; }
      else if (f.k === 'fade') { o.fade = Math.max(o.fade, f.from + (f.to - f.from) * clamp(d / f.dur)); } }
    return o;
  }
  render(t, frame = Math.round(t * this.fps)) {
    const r = this.r; let src = this.mix; const s0 = this.shots.find((s) => t >= s.start && t < s.end) || this.shots[this.shots.length - 1];
    const tr = this.trans.find((x) => t >= x.t0 && t < x.t1); const n = Math.max(1, Math.round(this.mbOff ? 1 : (tr && tr.mb ? tr.mb(t) : s0.mb ? s0.mb(t - s0.start, t) : 1)));
    if (n > 1) { r.setRenderTarget(this.acc); r.setClearColor(0, 1); r.clear(true, false, false); const lo = tr ? 0 : s0.start, hi = tr ? 1e9 : s0.end - 1e-4; /* 硬切那一帧别把上一个镜头也叠进来 */ const ev = tr && tr.every ? tr.every(t) : 1; for (let i = 0; i < n; i++) { this.compose(Math.min(hi, Math.max(lo, t + ((i + 0.5) / n - 0.5) * 0.55 / this.fps)), i % ev > 0); this.pass(this.mCopy, this.acc, { tA: this.mix.texture, k: 1 / n }); } src = this.acc; } else this.compose(t);
    const g = Object.assign({ bloom: 0.5, th: 0.9, expo: 1, sat: 1.04, con: 1.04, vig: 0.35, grain: 0.035, chroma: 0.25, tint: [1, 1, 1] }, this.cur.grade || {});
    // 辉光：一级级缩小再糊
    this.pass(this.mBright, this.bl[0][0], { tA: src.texture, th: g.th });
    for (let i = 0; i < this.bl.length; i++) { const [A, B] = this.bl[i]; if (i) { this.r.setRenderTarget(A); this.r.setClearColor(0, 1); this.r.clear(true, false, false); this.pass(this.mCopy, A, { tA: this.bl[i - 1][0].texture, k: 1 }); }
      for (let k = 0; k < 2; k++) { this.pass(this.mBlur, B, { tA: A.texture, d: new THREE.Vector2(1 / A.width, 0) }); this.pass(this.mBlur, A, { tA: B.texture, d: new THREE.Vector2(0, 1 / A.height) }); } }
    const c = this.ovc; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, this.w, this.h); c.setTransform(this.scale, 0, 0, this.scale, 0, 0); if (this.overlay) this.overlay(c, t); this.ovT.needsUpdate = true;
    const f = this.fxAt(t), u = this.mFinal.uniforms; u.tA.value = src.texture; this.bl.forEach((b, i) => (u['b' + i].value = b[0].texture)); u.tO.value = this.ovT;
    u.bloom.value = g.bloom; u.expo.value = g.expo; u.sat.value = g.sat; u.con.value = g.con; u.vig.value = g.vig; u.grain.value = g.grain; u.chroma.value = g.chroma + f.chroma; u.tint.value.setRGB(...g.tint); u.frame.value = frame;
    u.flash.value = f.flash; u.fade.value = f.fade; u.zoom.value = f.zoom; u.shake.value.set(f.sx, f.sy); if (f.col) u.flashCol.value.setRGB(...f.col); else u.flashCol.value.setRGB(1, 0.96, 0.86);
    this.pass(this.mFinal, null);
  }
  grab() { const gl = this.r.getContext(), w = this.w, h = this.h, px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); const o = new Uint8Array(w * h * 3); for (let y = 0; y < h; y++) { let s = (h - 1 - y) * w * 4, d = y * w * 3; for (let x = 0; x < w; x++, s += 4, d += 3) { o[d] = px[s]; o[d + 1] = px[s + 1]; o[d + 2] = px[s + 2]; } } return o; }
}
