import { Engine } from './engine.js';
const Q = new URLSearchParams(location.search);
const E = (window.E = new Engine(document.getElementById('c'), { scale: +(Q.get('scale') || 1), fps: +(Q.get('fps') || 30) }));
window.renderAt = (t, i) => E.render(t, i);
window.grabB64 = () => { const a = E.grab(); let s = ''; for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode.apply(null, a.subarray(i, i + 32768)); return btoa(s); };
(async () => {
  if (Q.get('mb') === '0') E.mbOff = true;
  const m = await import(Q.get('test') ? `./test_${Q.get('test')}.js` : './timeline.js');
  await m.setup(E, Q); window.duration = m.DURATION || 10; await document.fonts.ready; window.ready = true;
})().catch((e) => { window.bootError = String(e.stack || e); });
