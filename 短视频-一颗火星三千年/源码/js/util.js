// 小工具：缓动、确定性随机数、噪声
export const TAU = Math.PI * 2;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const inv = (a, b, x) => clamp((x - a) / (b - a));
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const easeIn = (t, p = 2) => Math.pow(clamp(t), p);
export const easeOut = (t, p = 3) => 1 - Math.pow(1 - clamp(t), p);
export const easeInOut = (t, p = 3) => { t = clamp(t); return t < 0.5 ? Math.pow(2 * t, p) / 2 : 1 - Math.pow(2 - 2 * t, p) / 2; };
export const backOut = (t, s = 1.9) => { t = clamp(t) - 1; return t * t * ((s + 1) * t + s) + 1; };
export const elastic = (t, f = 3, d = 5) => (t <= 0 ? 0 : 1 - Math.exp(-d * t) * Math.cos(TAU * f * t)); // 0→1，带回弹
export const pulse = (t, at, dur) => { const k = (t - at) / dur; return k <= 0 || k >= 1 ? 0 : Math.sin(Math.PI * k); };
export const hit = (t, at, decay = 8) => (t < at ? 0 : Math.exp(-(t - at) * decay)); // 打一下再衰减
export function rng(seed) { // mulberry32：同一个种子永远同一串
  let a = seed >>> 0;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
export function noise1(x, seed = 0) { // 平滑一维噪声，-1..1
  const h = (n) => { const s = Math.sin(n * 127.1 + seed * 311.7) * 43758.5453; return (s - Math.floor(s)) * 2 - 1; };
  const i = Math.floor(x), f = x - i, u = f * f * f * (f * (f * 6 - 15) + 10);
  return h(i) * (1 - u) + h(i + 1) * u;
}
// 关键帧曲线：keys = [[t, v, ease?], …]，v 可以是数或数组；ease 是“到这一帧”用的缓动
export function track(keys, t) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, v1, e] = keys[i], [t0, v0] = keys[i - 1];
    if (t <= t1) {
      const k = (e || ((x) => easeInOut(x, 2)))((t - t0) / (t1 - t0));
      return Array.isArray(v0) ? v0.map((a, j) => lerp(a, v1[j], k)) : lerp(v0, v1, k);
    }
  }
  return keys[keys.length - 1][1];
}
export const lin = (x) => x;

// 按时间走的样条：K=[[t,[x,y,z]],…]，过每个点，速度连续
export const spline = (K, t) => {
  const n = K.length; if (t <= K[0][0]) return [...K[0][1]]; if (t >= K[n - 1][0]) return [...K[n - 1][1]]; let i = 0; while (t > K[i + 1][0]) i++;
  const tan = (j, c) => { const a = Math.max(0, j - 1), b = Math.min(n - 1, j + 1); return (K[b][1][c] - K[a][1][c]) / (K[b][0] - K[a][0]); };
  const [t0, a] = K[i], [t1, b] = K[i + 1], h = t1 - t0, s = (t - t0) / h, s2 = s * s, s3 = s2 * s;
  return a.map((v, c) => (2 * s3 - 3 * s2 + 1) * v + (s3 - 2 * s2 + s) * h * tan(i, c) + (-2 * s3 + 3 * s2) * b[c] + (s3 - s2) * h * tan(i + 1, c));
};
