// 도로망 해독, 최단시간 탐색, 경유지 자동 선택. 웹 워커와 Node 양쪽에서 동작한다.
(function (root) {
  const M = 111320, SCALE = 1e5;
  function b64(s) {
    if (typeof Buffer !== 'undefined') return new Uint8Array(Buffer.from(s, 'base64'));
    const t = atob(s), a = new Uint8Array(t.length);
    for (let i = 0; i < t.length; i++) a[i] = t.charCodeAt(i);
    return a;
  }
  function reader(a) {
    let p = 0;
    const u = () => { let v = 0, m = 1, b; do { b = a[p++]; v += (b & 127) * m; m *= 128; } while (b > 127); return v; };
    return { u, z: () => { const v = u(); return v % 2 ? -(v + 1) / 2 : v / 2; } };
  }
  function dist(x1, y1, x2, y2) {
    const k = Math.cos((y1 + y2) * Math.PI / 360);
    return Math.hypot((x1 - x2) * k, y1 - y2) * M;
  }
  class Engine {
    constructor(d) {
      const n = this.n = d.nn, m = this.m = d.ne;
      this.names = d.names; this.tun = d.tun; this.cty = d.cty;
      this.X = new Float64Array(n); this.Y = new Float64Array(n);
      let r = reader(b64(d.nodes)), x = 0, y = 0;
      for (let i = 0; i < n; i++) { x += r.z(); y += r.z(); this.X[i] = x / SCALE; this.Y[i] = y / SCALE; }
      const U = this.U = new Int32Array(m), V = this.V = new Int32Array(m);
      this.F = new Uint8Array(m); this.T = new Uint16Array(m); this.L = new Uint32Array(m);
      this.S = new Float32Array(m); this.N = new Uint16Array(m); this.G = new Uint32Array(m + 1);
      r = reader(b64(d.edges)); let u = 0;
      for (let i = 0; i < m; i++) {
        u += r.u(); U[i] = u; V[i] = u + r.z(); this.F[i] = r.u(); this.T[i] = r.u();
        this.L[i] = r.u(); this.S[i] = r.u() / 10; this.N[i] = r.u();
      }
      r = reader(b64(d.geom)); const g = [];
      for (let i = 0; i < m; i++) {
        this.G[i] = g.length; const c = r.u(); x = Math.round(this.X[U[i]] * SCALE); y = Math.round(this.Y[U[i]] * SCALE);
        for (let j = 0; j < c; j++) { x += r.z(); y += r.z(); g.push(x / SCALE, y / SCALE); }
      }
      this.G[m] = g.length; this.P = new Float64Array(g);
      // 인접 목록 (아크 = 간선*2 + 역방향)
      const deg = new Int32Array(n + 1), rdeg = new Int32Array(n + 1), all = new Int32Array(n);
      for (let i = 0; i < m; i++) {
        const f = this.F[i]; all[U[i]]++; all[V[i]]++;
        if (f & 16) { deg[U[i] + 1]++; rdeg[V[i] + 1]++; }
        if (f & 32) { deg[V[i] + 1]++; rdeg[U[i] + 1]++; }
      }
      for (let i = 0; i < n; i++) { deg[i + 1] += deg[i]; rdeg[i + 1] += rdeg[i]; }
      this.H = deg; this.RH = rdeg; this.A = new Int32Array(deg[n]); this.RA = new Int32Array(rdeg[n]);
      const c = deg.slice(), rc = rdeg.slice();
      for (let i = 0; i < m; i++) {
        const f = this.F[i];
        if (f & 16) { this.A[c[U[i]]++] = i * 2; this.RA[rc[V[i]]++] = i * 2; }
        if (f & 32) { this.A[c[V[i]]++] = i * 2 + 1; this.RA[rc[U[i]]++] = i * 2 + 1; }
      }
      // 교차로 지체 (고속도로·연결로 제외)
      for (let i = 0; i < m; i++) {
        const k = this.F[i] & 7;
        if (k > 0 && !(this.F[i] & 8)) this.S[i] += (all[V[i]] > 2 ? 2.2 : 0) + (all[U[i]] > 2 ? 2.2 : 0);
      }
      this.scc();
      this.grid = new Map();
      for (let i = 0; i < m; i++) this.pts(i * 2).forEach((p, j, q) => {
        const o = q[Math.max(0, j - 1)], st = Math.max(1, Math.ceil(dist(o[0], o[1], p[0], p[1]) / 700));
        for (let s = 1; s <= st; s++) {
          const k = Math.floor((o[0] + (p[0] - o[0]) * s / st) * 100) * 10000 + Math.floor((o[1] + (p[1] - o[1]) * s / st) * 100);
          let a = this.grid.get(k); if (!a) this.grid.set(k, a = []); if (a[a.length - 1] !== i) a.push(i);
        }
      });
      this.D = new Float64Array(n); this.B = new Int32Array(n);
      this.hk = new Float64Array(this.A.length + 16); this.hv = new Int32Array(this.A.length + 16);
    }
    from(a) { return a & 1 ? this.V[a >> 1] : this.U[a >> 1]; }
    to(a) { return a & 1 ? this.U[a >> 1] : this.V[a >> 1]; }
    // 되돌아올 수 없는 막다른 일방통행을 출발·도착지로 잡지 않도록 강한 연결 성분을 구한다
    scc() {
      const reach = (s, H, A, end) => {
        const v = new Uint8Array(this.n), q = [s]; v[s] = 1;
        while (q.length) { const x = q.pop(); for (let i = H[x]; i < H[x + 1]; i++) { const y = end(A[i]); if (!v[y]) { v[y] = 1; q.push(y); } } }
        return v;
      };
      this.C = new Uint8Array(this.n); let id = 0;
      for (let t = 0, s = 0; t < 400 && s < this.n && id < 3; t++, s = (s + 7919) % this.n) {
        if (this.C[s]) continue;
        const a = reach(s, this.H, this.A, e => this.to(e)), b = reach(s, this.RH, this.RA, e => this.from(e));
        let k = 0; for (let i = 0; i < this.n; i++) k += a[i] & b[i];
        if (k < 1500) continue; id++;
        for (let i = 0; i < this.n; i++) if (a[i] && b[i]) this.C[i] = id;
      }
    }
    pts(a) {
      const e = a >> 1, o = [[this.X[this.U[e]], this.Y[this.U[e]]]];
      for (let j = this.G[e]; j < this.G[e + 1]; j += 2) o.push([this.P[j], this.P[j + 1]]);
      o.push([this.X[this.V[e]], this.Y[this.V[e]]]);
      return a & 1 ? o.reverse() : o;
    }
    // 좌표에서 가장 가까운 도로 위의 점
    snap(x, y, comp, avoidMotorway) {
      let best = null; const cx = Math.floor(x * 100), cy = Math.floor(y * 100), k = Math.cos(y * Math.PI / 180);
      for (let r = 0; r <= 14; r++) {
        for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) {
          if (Math.max(Math.abs(i), Math.abs(j)) !== r) continue;
          for (const e of this.grid.get((cx + i) * 10000 + cy + j) || []) {
            if (this.T[e] || (avoidMotorway && ((this.F[e] & 7) === 0 || this.F[e] & 8))) continue;
            const c = this.C[this.U[e]]; if (!c || c !== this.C[this.V[e]] || (comp && c !== comp)) continue;
            const q = this.pts(e * 2); let run = 0;
            for (let s = 1; s < q.length; s++) {
              const [ax, ay] = q[s - 1], [bx, by] = q[s], dx = (bx - ax) * k, dy = by - ay, L = dx * dx + dy * dy;
              const t = L ? Math.min(1, Math.max(0, ((x - ax) * k * dx + (y - ay) * dy) / L)) : 0;
              const px = ax + (bx - ax) * t, py = ay + (by - ay) * t, d = dist(x, y, px, py), sl = Math.sqrt(L) * M;
              if (!best || d < best.d) best = { d, e, x: px, y: py, seg: s, at: run + sl * t, len: 0, comp: c };
              run += sl;
            }
            if (best && best.e === e) best.len = run;
          }
        }
        if (best && best.d < (r) * 850) break;
      }
      if (best) best.f = best.len ? best.at / best.len : 0;
      return best;
    }
    // starts: [[node, cost]]; 비용 함수 배열 W(간선별)로 다익스트라
    run(starts, W, ends) {
      const { D, B, hk, hv, H, A, U, V } = this; D.fill(Infinity); B.fill(-1); let n = 0;
      const push = (k, v) => { let i = n++; while (i) { const p = (i - 1) >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hv[i] = hv[p]; i = p; } hk[i] = k; hv[i] = v; };
      for (const [s, c] of starts) if (c < D[s]) { D[s] = c; push(c, s); }
      const left = new Set(ends || []);
      while (n) {
        const k = hk[0], x = hv[0], lk = hk[--n], lv = hv[n]; let i = 0;
        if (n) { for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && hk[c + 1] < hk[c]) c++; if (hk[c] >= lk) break; hk[i] = hk[c]; hv[i] = hv[c]; i = c; } hk[i] = lk; hv[i] = lv; }
        if (k > D[x]) continue;
        if (ends && left.delete(x) && !left.size) break;
        for (let j = H[x]; j < H[x + 1]; j++) {
          const a = A[j], e = a >> 1, y = a & 1 ? U[e] : V[e], c = k + W[e];
          if (c < D[y]) { D[y] = c; B[y] = a; push(c, y); }
        }
      }
    }
    startArcs(s, W) { const f = this.F[s.e], o = []; if (f & 16) o.push([this.V[s.e], W[s.e] * (1 - s.f)]); if (f & 32) o.push([this.U[s.e], W[s.e] * s.f]); return o; }
    endArcs(t, W) { const f = this.F[t.e], o = []; if (f & 16) o.push([this.U[t.e], W[t.e] * t.f, t.e * 2]); if (f & 32) o.push([this.V[t.e], W[t.e] * (1 - t.f), t.e * 2 + 1]); return o; }
    path(s, t, W) {
      if (s.e === t.e && ((t.f >= s.f && this.F[s.e] & 16) || (t.f <= s.f && this.F[s.e] & 32))) return { arcs: [], same: t.f >= s.f };
      const en = this.endArcs(t, W); this.run(this.startArcs(s, W), W, en.map(z => z[0]));
      let b = null; for (const z of en) { const c = this.D[z[0]] + z[1]; if (c < Infinity && (!b || c < b.c)) b = { c, n: z[0] }; }
      if (!b) return null;
      const arcs = []; let x = b.n; while (this.B[x] >= 0) { arcs.push(this.B[x]); x = this.from(this.B[x]); }
      return { arcs: arcs.reverse(), start: x, end: b.n };
    }
    // 선택한 조건에서 "피할 터널"인지 표시
    banned(o) {
      const b = new Uint8Array(this.tun.length + 1);
      this.tun.forEach((t, i) => { b[i + 1] = o.allow && o.allow.includes(i + 1) ? 0 : (o.ban && o.ban.includes(i + 1)) || t[1] >= o.min ? 1 : 0; });
      return b;
    }
    weights(o, ban, mode, tilt) {
      const W = new Float64Array(this.m);
      for (let i = 0; i < this.m; i++) {
        const k = this.F[i] & 7; let w = this.S[i];
        if (tilt) { if (k === 0) w *= 1 - tilt; else if (k === 1) w *= 1 - tilt * .6; if (this.T[i]) w *= 1 - tilt; }
        if (o.noMotorway && k === 0) w = w * 4 + 60;
        const t = this.T[i];
        if (t && ban[t] && mode) {
          const share = this.L[i] / Math.max(this.tun[t - 1][1], this.L[i]);
          w += mode === 2 ? 36000 * share + this.L[i] * 4 : (240 + this.tun[t - 1][1] * .45) * share;
        }
        W[i] = w;
      }
      return W;
    }
    clip(q, a, b) { // 선형 위 비율 a~b 구간
      const L = [0]; for (let i = 1; i < q.length; i++) L.push(L[i - 1] + dist(q[i - 1][0], q[i - 1][1], q[i][0], q[i][1]));
      const T = L[L.length - 1], at = f => { const d = f * T; let i = 1; while (i < q.length - 1 && L[i] < d) i++; const s = L[i] - L[i - 1], t = s ? (d - L[i - 1]) / s : 0; return [q[i - 1][0] + (q[i][0] - q[i - 1][0]) * t, q[i - 1][1] + (q[i][1] - q[i - 1][1]) * t]; };
      return [at(a), ...q.filter((_, i) => L[i] > a * T && L[i] < b * T), at(b)];
    }
    describe(s, t, r, ban) {
      const line = [], roads = [], tunnels = []; let len = 0, sec = 0;
      const add = (a, f, g) => {
        const e = a >> 1; let q = this.pts(a); if (f > 0 || g < 1) q = this.clip(q, f, g);
        const l = this.L[e] * (g - f), w = this.S[e] * (g - f), i0 = Math.max(0, line.length - 1);
        for (const p of q) { const z = line[line.length - 1]; if (!z || z[0] !== p[0] || z[1] !== p[1]) line.push(p); }
        const tn = this.T[e], nm = this.names[this.N[e]];
        if (tn) {
          const z = tunnels[tunnels.length - 1];
          if (z && z.id === tn && len - z.end < 5) { z.len += l; z.end = len + l; z.sec += w; z.i1 = line.length - 1; }
          else { const T = this.tun[tn - 1]; tunnels.push({ id: tn, name: T[0], where: this.cty[T[4]] || '', len: l, sec: w, at: len, end: len + l, i0, i1: line.length - 1, banned: !!ban[tn] }); }
        }
        const z = roads[roads.length - 1]; if (z && z.name === nm) z.len += l; else roads.push({ name: nm, len: l });
        len += l; sec += w;
      };
      if (!r.arcs.length && r.same !== undefined) { const f = s.f, g = t.f; r.same ? add(s.e * 2, f, g) : add(s.e * 2 + 1, 1 - f, 1 - g); }
      else {
        r.start === this.V[s.e] && this.F[s.e] & 16 ? add(s.e * 2, s.f, 1) : add(s.e * 2 + 1, 1 - s.f, 1);
        for (const a of r.arcs) add(a, 0, 1);
        r.end === this.U[t.e] && this.F[t.e] & 16 ? add(t.e * 2, 0, t.f) : add(t.e * 2 + 1, 0, 1 - t.f);
      }
      return { line, roads, tunnels, len, sec };
    }
    // 일반 내비(가장 빠른 길)가 경유지 사이를 달려도 피할 터널로 들어가지 않는 최소 경유지.
    // 내비마다 속도 가정이 다르므로 기본 속도와, 큰길·터널을 tilt만큼 더 선호하는 속도 양쪽에서 안전해야 한다.
    vias(s, t, r, ban, o, tilt, greedy) {
      const arcs = r.arcs, m = arcs.length, WS = (tilt ? [0, tilt] : [0]).map(x => this.weights({ ...o, noMotorway: false }, ban, 0, x));
      ban = ban.slice(); for (const a of arcs) ban[this.T[a >> 1]] = 0; // 이 경로가 어쩔 수 없이 지나는 터널은 제외
      const out = [], hit = new Int8Array(this.n); let cur = s, i = -1;
      const clean = v => { const st = []; let x = v; while (!hit[x] && this.B[x] >= 0) { st.push(x); const b = this.B[x]; if (ban[this.T[b >> 1]]) { hit[x] = 2; break; } x = this.from(b); } const h = hit[x] || 1; hit[x] = h; for (const z of st) hit[z] = h; return h === 1; };
      const same = z => z.e === t.e;
      for (let g = 0; g < 40; g++) {
        const good = new Uint8Array(m).fill(1); let done = true;
        for (const W of WS) {
          this.run(this.startArcs(cur, W), W); hit.fill(0);
          let e = null; for (const z of this.endArcs(t, W)) { const c = this.D[z[0]] + z[1]; if (!e || c < e.c) e = { c, n: z[0] }; }
          if (!same(cur) && !(e && clean(e.n))) done = false;
          for (let j = i + 1; j < m; j++) {
            const a = arcs[j], u = this.from(a);
            // 간선 한가운데를 찍으므로 시작점 쪽에서 먼저 도달하면 된다
            if (this.T[a >> 1] || !clean(u) || this.D[u] > this.D[this.to(a)]) good[j] = 0;
          }
        }
        if (done) return out;
        const ok = []; for (let j = i + 1; j < m; j++) if (good[j]) ok.push(j);
        if (!ok.length) return null;
        const far = ok[ok.length - 1], pre = [0]; for (let j = i + 1; j <= far; j++) pre.push(pre[pre.length - 1] + this.S[arcs[j] >> 1]);
        const tot = pre[pre.length - 1] || 1; let best = null;
        for (const j of ok) {
          const e = arcs[j] >> 1, f = this.F[e], k = f & 7, reach = pre[j - i] / tot;
          // 양방향 도로일수록 반대편 차로로 잘못 잡힐 위험이 적다
          const sc = reach * (greedy ? 60 : 12) + ((f & 48) === 48 ? 2.5 : 0) + (k === 0 ? -4 : 0) + (f & 8 ? -4 : 0) + Math.min(this.L[e], 1500) / 1000;
          if (!best || sc > best.sc) best = { sc, j };
        }
        const a = arcs[best.j], q = this.clip(this.pts(a), 0, .5), p = q[q.length - 1], e = a >> 1;
        cur = { x: p[0], y: p[1], e, f: .5, road: this.names[this.N[e]], fast: (this.F[e] & 7) < 2 || (this.F[e] & 8) > 0 };
        out.push(cur); i = best.j;
      }
      return null;
    }
    route(o) {
      const s0 = this.snap(o.from[0], o.from[1]); if (!s0) return { error: '출발지 주변에서 도로를 찾지 못했습니다.' };
      let t0 = this.snap(o.to[0], o.to[1]); if (!t0) return { error: '도착지 주변에서 도로를 찾지 못했습니다.' };
      if (s0.comp !== t0.comp) return { error: '두 지점이 도로로 이어져 있지 않습니다. (제주·섬은 같은 섬 안에서만 계산됩니다)' };
      const ban = this.banned(o), res = [];
      for (const mode of [0, 1, 2]) {
        const W = this.weights(mode ? o : { ...o, noMotorway: false }, ban, mode, 0), r = this.path(s0, t0, W);
        if (!r) return { error: '경로를 찾지 못했습니다.' };
        const d = this.describe(s0, t0, r, ban); d.mode = mode; d.key = r.arcs.join(); d.r = r; res.push(d);
      }
      for (const d of res) {
        if (!d.mode) { d.vias = []; delete d.r; continue; }
        const twin = res.find(z => z.mode < d.mode && z.key === d.key); if (twin) { d.same = twin.mode; delete d.r; continue; }
        let v = null, tl = 0;
        if (d.r.arcs.length) for (const [x, g] of [[.12, 0], [.12, 1], [.05, 1], [0, 1]]) {
          const z = this.vias(s0, t0, d.r, ban, o, x, g);
          if (z && (!v || (v.length > 5 && z.length < v.length))) { v = z; tl = x; }
          if (v && v.length <= 5) break;
        } else v = [];
        d.margin = tl; d.vias = v || []; d.viaFail = !v;
        // 검증: 경유지 사이를 "가장 빠른 길"로만 이었을 때 지나는 터널
        const W0 = this.weights({ min: 1e9 }, ban, 0, 0), P = [s0, ...d.vias, t0]; let sec = 0; const tn = [];
        for (let i = 1; i < P.length; i++) { const r = this.path(P[i - 1], P[i], W0); if (!r) continue; const q = this.describe(P[i - 1], P[i], r, ban); sec += q.sec; tn.push(...q.tunnels.filter(z => z.banned)); }
        d.check = { sec, tunnels: tn.map(z => ({ name: z.name, len: z.len, id: z.id, where: z.where })) };
        delete d.r;
      }
      return { routes: res, snap: [s0.d, t0.d] };
    }
  }
  root.Engine = Engine; root.geoDist = dist;
  if (typeof module !== 'undefined') module.exports = { Engine, dist };
})(typeof self !== 'undefined' ? self : globalThis);
let E;
onmessage = ev => {
  const q = ev.data;
  try {
    if (q.type === 'load') {
      const d = JSON.parse(q.text); E = new Engine(d);
      const lines = [[], [], []];
      for (let i = 0; i < E.m; i++) {
        const f = E.F[i], k = f & 7; if (k > 2 || f & 8) continue;
        const p = E.pts(i * 2); lines[k].push(p.length); for (const z of p) lines[k].push(z[0], z[1]);
      }
      postMessage({ type: 'ready', land: d.land, cty: d.cty, tun: d.tun, base: lines.map(l => new Float32Array(l)) });
    } else postMessage({ type: 'route', id: q.id, ...E.route(q.o) });
  } catch (e) { postMessage({ type: 'route', id: q.id, error: '계산 중 오류가 났습니다: ' + e.message }); }
};
