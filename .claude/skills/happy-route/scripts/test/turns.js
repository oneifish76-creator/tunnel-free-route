// 회전 금지.  node turns.js 0~3   전국 역·시설을 무작위로(늘 같은 순서) 이어, 길에 금지된 회전과 제자리 되돌기가 있는지 센다
// 금지 목록은 worker.js 를 거치지 않고 roads.json 에서 따로 읽어 견준다
const { fs, D, check, engine, done } = require('./lib'); const E = engine(), off = +process.argv[2] || 0;
const b = Buffer.from(JSON.parse(fs.readFileSync(D + 'roads.json')).turn || '', 'base64'), no = new Set(); let i = 0, a = 0;
const u = () => { let v = 0, k = 1, c; do { c = b[i++]; v += (c & 127) * k; k *= 128; } while (c > 127); return v; }, z = () => { const v = u(); return v % 2 ? -(v + 1) / 2 : v / 2; };
while (i < b.length) { a += u(); no.add(a + '_' + (a + z())); }
const P = JSON.parse(fs.readFileSync(D + 'places.json')).filter(p => p[4] === 2); let s = off * 7919 + 77; const rnd = () => (s = s * 48271 % 2147483647) / 2147483647;
const o = { min: 2000, allow: [], ban: [] }, W = E.weights(o, E.banned(o), 2, 0), t0 = Date.now(); let n = 0, bad = 0, back = 0, none = 0;
while (Date.now() - t0 < 15000) { const p = P[rnd() * P.length | 0], q = P[rnd() * P.length | 0]; if (Math.hypot(p[1] - q[1], p[2] - q[2]) < .2) continue;
  const x = E.snap(p[1], p[2]), y = E.snap(q[1], q[2]); if (!x || !y || x.comp !== y.comp) continue; const r = E.path(x, y, W); n++; if (!r) { none++; continue; }
  let f = 0, g = 0; r.arcs.forEach((c, j) => { if (j) { f |= no.has(r.arcs[j - 1] + '_' + c); g |= (c ^ 1) === r.arcs[j - 1]; } }); bad += f; back += g; }
check('회전 금지 목록', no.size > 4000, no.size + '개'); check('금지된 회전', n > 100 && !bad && !none, `구간 ${n}개, 금지된 회전이 든 길 ${bad}, 길 없음 ${none}`); check('제자리 되돌기', back <= n * .003, `${back}개 (0.3% 이하)`); done();
