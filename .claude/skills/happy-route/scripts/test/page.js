// 화면: 길 찾기, 현재 위치(허용·거부·나라 밖), 내비 연결 주소, 터널 목록과 지도 연결, '지나도 됨', 설문 버튼, 넘침
const { check, open, find, cards, overflow, idle, main, SHOT, PHONE, DESK, ANDROID, D, fs } = require('./lib');
main(b => Promise.all([...[['허용', 129.0403, 35.1151, 1], ['나라 밖', 139.7, 35.6, 1], ['거부', 129.0403, 35.1151, 0]].map(async ([n, longitude, latitude, ok]) => {
  const p = await open(b, { ...PHONE, geolocation: { longitude, latitude, accuracy: 30 }, permissions: ok ? ['geolocation'] : [] }), old = await p.inputValue('#from'); await p.click('#here'); await p.waitForTimeout(1500); await idle(p);
  const f = await p.inputValue('#from'), m = await p.textContent('#hmsg'); check('현재 위치 ' + n, n === '허용' ? f === '현재 위치' && m.includes('부산') : f === old && m.length > 10, f + ' | ' + m);
}), ...[['phone', { ...PHONE, userAgent: ANDROID }], ['desk', DESK]].map(async ([n, o]) => {
  const p = await open(b, o); await find(p, '고양시청', '홍천군청'); const c = await cards(p); check(n + ' 경로 카드', c.length > 0, c.join(' || '));
  const L = await p.$$eval('.links a', a => a.map(x => x.getAttribute('href')).filter(Boolean)), k = await p.getAttribute('a.btn.k', 'href'), dec = decodeURIComponent(k);
  check(n + ' 카카오맵 주소', /^https:\/\/map\.kakao\.com\/link\/by\/car\//.test(k), '경유 ' + (dec.split('/').length - 8) + '개'); check(n + ' 카카오맵 경유지 5개 이하', dec.split('/').length - 8 <= 5);
  check(n + ' 네이버지도 주소', L.some(u => /nmap|naver/.test(u)));
  if (n === 'phone') { const t = L.filter(u => u.startsWith('tmap://') && u.includes('vialist')); let ok = t.length > 0; for (const u of t) try { ok = ok && Array.isArray(JSON.parse(new URL(u).searchParams.get('vialist'))); } catch (e) { ok = false; } check('티맵 경유지 목록이 JSON', ok, t.length + '개'); }
  const [w] = await Promise.all([p.context().waitForEvent('page'), p.click('#bug')]); check(n + ' 설문 버튼', w.url().includes('docs.google.com/forms')); await w.close();
  if (await p.locator('ul.t .pin').count()) { await p.click('ul.t .pin'); await p.waitForTimeout(900); check(n + ' 목록 → 지도', await p.isVisible('#tip'), (await p.innerText('#tip p')).replace(/\n/g, ' '));
    await p.click('#tip button[data-b="1"]').then(async () => { await idle(p); check(n + ' 지나도 됨', await p.isVisible('#okbox'), (await p.innerText('#oks')).replace(/\n/g, ' / ')); }); }
  check(n + ' 옆으로 넘치지 않음', await overflow(p) <= 0); await p.screenshot({ path: `${SHOT}/${n}.png`, fullPage: true });
})]));
