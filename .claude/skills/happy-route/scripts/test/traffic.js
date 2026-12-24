// 실제 내비는 교통에 따라 다른 길을 고른다. 계산에 쓰지 않은 가상 교통 40가지에서 경유지 사이를 다시 달려
// 피할 터널로 들어가는 횟수와 화면 경로와의 일치율을 잰다.  node traffic.js [구간 이름]
const { check, engine, done } = require('./lib'); const E = engine();
const T = { 고양홍천: [[126.832, 37.6584], [127.8886, 37.697]], 서울강릉: [[126.9707, 37.5547], [128.8994, 37.7637]], 서울속초: [[126.9707, 37.5547], [128.5918, 38.207]], 부산대구: [[129.04, 35.115], [128.628, 35.88]] };
for (const n of process.argv[2] ? [process.argv[2]] : Object.keys(T)) {
  const [from, to] = T[n], o = { from, to, min: 2000, allow: [], ban: [] }, d = E.route(o).routes.filter(r => r.same === undefined).pop(), ban = E.banned(o), s = E.snap(...from), t = E.snap(...to), P = [s, ...d.vias, t];
  const base = E.path(s, t, E.weights(o, ban, 2, 0)), own = new Set(base.arcs.map(a => E.T[a >> 1])); let tot = 0, bad = 0, sum = 0, worst = 1; const where = {}; for (const a of base.arcs) tot += E.L[a >> 1];
  for (let k = 1; k <= 40; k++) { let q = k * 7919, hit = 0, on = 0; const rnd = () => (q = (q * 48271) % 2147483647) / 2147483647, by = {}, got = new Set(), W = E.weights({ min: 1e9 }, ban, 0, (rnd() - .5) * .2);
    for (let i = 0; i < E.m; i++) { const z = E.N[i] + '|' + Math.floor(E.X[E.U[i]] * 8); W[i] *= by[z] ?? (by[z] = .75 + rnd() * .6); }
    for (const v of P) got.add(v.e * 2).add(v.e * 2 + 1);
    for (let i = 1; i < P.length; i++) for (const a of E.path(P[i - 1], P[i], W).arcs) { got.add(a); const b = E.T[a >> 1]; if (ban[b] && !own.has(b)) { hit = 1; const z = i + '번째 구간 ' + (E.tun[b - 1][0] || '이름 없음') + ' ' + E.tun[b - 1][1] + 'm'; where[z] = (where[z] || 0) + 1; } }
    for (const a of base.arcs) if (got.has(a)) on += E.L[a >> 1]; on /= tot; sum += on; worst = Math.min(worst, on); bad += hit; }
  check(n, bad <= 4 && d.vias.length <= 5, `경유지 ${d.vias.length}개, 터널로 들어간 상황 ${bad}/40, 일치 평균 ${(sum / 40 * 100).toFixed(0)}% 최저 ${(worst * 100).toFixed(0)}% ${bad ? JSON.stringify(where) : ''}`); }
done();
