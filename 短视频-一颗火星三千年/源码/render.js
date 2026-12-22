// 逐帧渲染：本地静态服务 → 无头 Chromium（软件 WebGL）→ 每帧 renderAt(t) → 读回 RGB → ffmpeg
// node render.js --out 片段.mp4 --from 0 --to 10 [--scale 1] [--crf 10]
// node render.js --stills 1.5,3,8.2 --dir 检查 [--scale 0.5] [--query test=monster]
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const { chromium } = require('playwright');
const A = {}; process.argv.slice(2).forEach((a, i, v) => { if (a.startsWith('--')) A[a.slice(2)] = v[i + 1] && !v[i + 1].startsWith('--') ? v[i + 1] : '1'; });
const ROOT = __dirname, scale = +(A.scale || 1), fps = +(A.fps || 30), W = 2 * Math.round(960 * scale), H = 2 * Math.round(540 * scale);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.ttf': 'font/ttf', '.bin': 'application/octet-stream' };
const srv = http.createServer((q, r) => { const p = decodeURIComponent(q.url.split('?')[0]), f = path.join(ROOT, p === '/' ? 'index.html' : p); if (!f.startsWith(ROOT)) { r.writeHead(403); return r.end(); } fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); });
const write = (s, b) => new Promise((ok) => (s.write(b) ? ok() : s.once('drain', ok)));
const png = (buf, out) => new Promise((ok, no) => { const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', `${W}x${H}`, '-i', '-', '-frames:v', '1', ...(out.endsWith('.jpg') ? ['-q:v', '2'] : []), out]); ff.on('close', (c) => (c ? no(new Error('ffmpeg ' + c)) : ok())); ff.stdin.end(buf); });
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--js-flags=--max-old-space-size=4096', ...(A.threads ? [] : [])] });
  const page = await b.newPage({ viewport: { width: W, height: H } });
  page.on('console', (m) => { if (['error', 'warning', 'log'].includes(m.type())) { const s = m.text(); if (!/GPU stall|GL Driver Message/.test(s)) console.log('[页面]', s.slice(0, 1500)); } });
  page.on('pageerror', (e) => console.log('[页面出错]', e.message));
  await page.goto(`http://127.0.0.1:${srv.address().port}/index.html?scale=${scale}&fps=${fps}&${A.query || ''}`);
  await page.waitForFunction('window.ready===true||window.bootError', null, { timeout: 240000 });
  const err = await page.evaluate('window.bootError'); if (err) { console.error('启动失败', err); process.exit(1); }
  const grab = async (t, i) => Buffer.from(await page.evaluate(([t, i]) => { window.renderAt(t, i); return window.grabB64(); }, [t, i]), 'base64');
  const t0 = Date.now();
  if (A.stills) { const dir = A.dir || 'out/stills'; fs.mkdirSync(dir, { recursive: true }); for (const s of A.stills.split(',')) { const t = +s, t1 = Date.now(), buf = await grab(t, Math.round(t * fps)); const o = path.join(dir, `${A.name || 't'}${t.toFixed(2).padStart(5, '0')}.${A.ext || 'png'}`); await png(buf, o); console.log(o, `${((Date.now() - t1) / 1000).toFixed(2)}s`); } }
  else { const f0 = Math.round(+(A.from || 0) * fps), f1 = Math.round(+(A.to || (await page.evaluate('window.duration'))) * fps), out = A.out || 'out/out.mp4';
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', `${W}x${H}`, '-r', String(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', A.preset || 'veryfast', '-crf', A.crf || '10', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    let dead = null; ff.on('exit', (c) => { dead = c; if (c) { console.error('ffmpeg 出错', c); process.exit(1); } }); ff.stdin.on('error', () => {});
    for (let i = f0; i < f1; i++) { await write(ff.stdin, await grab(i / fps, i)); if ((i - f0) % 30 === 29) { const p = (Date.now() - t0) / 1000 / (i - f0 + 1); console.log(`${i + 1 - f0}/${f1 - f0} 帧，${p.toFixed(2)} 秒/帧，还要 ${Math.round(p * (f1 - i - 1))} 秒`); } }
    ff.stdin.end(); await new Promise((r) => ff.on('close', r)); console.log('写出', out, ((Date.now() - t0) / 1000).toFixed(0) + ' 秒'); }
  await b.close(); srv.close();
})().catch((e) => { console.error(e); process.exit(1); });
