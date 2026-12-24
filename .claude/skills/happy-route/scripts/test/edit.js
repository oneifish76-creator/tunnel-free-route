// 경유지 고치기: 옮기기·지우기·더하기·처음대로, 크게 보기에서 정밀 이동, 상세 지도 그리기 속도
const { check, open, find, cards, overflow, main, SHOT, PHONE, DESK } = require('./lib');
main(b => Promise.all([['phone', PHONE], ['desk', DESK]].map(async ([n, o]) => {
  const p = await open(b, o); await find(p, '고양시청', '홍천군청'); const m = p.locator('#map'), see = () => m.scrollIntoViewIfNeeded();
  const count = () => p.evaluate(() => curV().length), st = async t => { await p.waitForFunction(() => !/다시 찾는/.test(document.querySelector('#edt').textContent)); await see(); const k = await count(); console.log('     ', n, t, '| 경유지', k, '|', await p.textContent('#edt')); return k; };
  const xy = () => p.evaluate(() => { const q = document.querySelector('#map').getBoundingClientRect(); return curV().map(v => { const a = pxx(v); return [a[0] + q.left, a[1] + q.top, v.x, v.y]; }); });
  await p.click('#edo'); const n0 = await st('시작'); let v = await xy(), i = v.length >> 1; const was = v[i].slice(2);
  await p.mouse.move(v[i][0], v[i][1]); await p.mouse.down(); await p.mouse.move(v[i][0] + 15, v[i][1] + 20, { steps: 4 }); await p.mouse.move(v[i][0] + 12, v[i][1] + 45, { steps: 4 }); await p.mouse.up();
  const n1 = await st('옮김'); v = await xy(); check(n + ' 옮기기', n1 === n0 && Math.hypot(v[i][2] - was[0], v[i][3] - was[1]) > 1e-4);
  await p.click('#edd'); const n2 = await st('지움'); check(n + ' 지우기', n2 === n0 - 1);
  // 길 위에서 다른 경유지·출발·도착과 가장 멀고 단추에 가리지 않는 곳
  const a = await p.evaluate(() => { const c = document.querySelector('#map'), q = c.getBoundingClientRect(), V = [...curV(), ...endsNow()].map(pxx); let b = null, m = 0; for (const [x, y] of lineNow()) { const [X, Y] = pxx({ x, y }); if (document.elementFromPoint(X + q.left, Y + q.top) !== c) continue; const d = Math.min(...V.map(z => Math.hypot(z[0] - X, z[1] - Y))); if (d > m) { m = d; b = [X + q.left, Y + q.top]; } } return [...b, m]; }); console.log('     ', n, '누를 곳과 가장 가까운 경유지', a[2].toFixed(0) + 'px'); a.length = 2; if (o.hasTouch) await p.touchscreen.tap(...a); else await p.mouse.click(...a); const n3 = await st('더함'); check(n + ' 더하기', n3 === n2 + 1);
  await p.click('#edr'); check(n + ' 처음대로', await st('처음대로') === n0);
  // 크게 보기: 손가락으로 놓은 곳과 실제 놓인 곳의 차이
  v = await xy(); if (o.hasTouch) await p.touchscreen.tap(v[i][0], v[i][1]); else await p.mouse.click(v[i][0], v[i][1]); await p.click('#edz'); await p.waitForTimeout(1200); v = await xy(); check(n + ' 크게 보기', await p.evaluate(() => getk()) >= 12000);
  await p.mouse.move(v[i][0], v[i][1]); await p.mouse.down(); await p.mouse.move(v[i][0] + 50, v[i][1] - 50, { steps: 6 }); await p.mouse.up(); await p.waitForTimeout(1200); await st('정밀 이동'); await p.locator('#mapbox').screenshot({ path: `${SHOT}/edit-${n}.png` });
  const ms = await p.evaluate(() => { const t = performance.now(); for (let i = 0; i < 10; i++) paint(); return (performance.now() - t) / 10; }); check(n + ' 상세 지도 그리기', ms < 30, ms.toFixed(1) + 'ms');
  await p.click('#edx'); check(n + ' 마침', await p.isVisible('#edo')); check(n + ' 옆으로 넘치지 않음', await overflow(p) <= 0);
})));
