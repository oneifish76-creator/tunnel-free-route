// 여러 구간·한도에서 경유지 검증.  node routes.js 0~3 (넷으로 나눠 동시에)
// 실패 기준: 계산 오류, 경유지를 정하지 못함, 경유지를 넣으면 새 터널로 들어감
// 경유지가 5개(카카오맵 한도)를 넘는 길은 화면이 1구간·2구간으로 나눠 안내하므로 개수만 알려 준다
const { check, engine, done } = require('./lib'); const E = engine(), off = +process.argv[2] || 0, t0 = Date.now();
const C = [[126.98, 37.57], [129.06, 35.16], [128.6, 35.87], [127.38, 36.35], [126.88, 35.16], [128.88, 37.75], [127.73, 37.88], [127.13, 35.82], [127.66, 34.76], [128.99, 37.16], [126.45, 36.78], [126.83, 37.66]];
let n = 0, max = 0, err = 0, fail = 0, neu = 0, over = 0; const m = [];
for (let i = 0; i < C.length; i++) for (let j = 0; j < C.length; j++) { if (i === j || (i * 12 + j) % 4 !== off || Date.now() - t0 > 45000) continue;
  const min = [1000, 2000, 3000][(i + j) % 3], t = Date.now(), R = E.route({ from: C[i], to: C[j], min, noMotorway: (i * j) % 7 === 3, allow: [], ban: [] }); max = Math.max(max, Date.now() - t); n++;
  if (R.error) { err++; console.log(i, j, R.error); continue; }
  for (const r of R.routes) { if (r.same !== undefined || !r.mode) continue; const left = r.tunnels.filter(z => z.banned).length; if (r.viaFail) { fail++; console.log('경유지 실패', i, j, min); } else if (r.check.tunnels.length > left) { neu++; console.log('새 터널', i, j, min); } if (r.vias.length > 5) over++; if (r.match !== undefined) m.push(r.match); } }
m.sort((a, b) => a - b); check('구간 ' + n + '개', n > 0 && !(err + fail + neu), `오류 ${err}, 경유지 실패 ${fail}, 새 터널 ${neu}, 구간을 나누는 길 ${over}개, 가장 오래 ${max}ms, 일치 가운데값 ${m[m.length >> 1]?.toFixed(3)}, 최저 ${m[0]?.toFixed(2)}`); done();
