// 공통: 저장소 파일을 실제 웹 주소인 것처럼 띄운다(github.io 에서만 켜지는 기능까지 시험하려고). 바깥 접속은 모두 막는다.
const fs = require('fs'), os = require('os'), path = require('path');
const REPO = process.env.HR_REPO || path.resolve(__dirname, '../../../../..'), D = REPO + '/', O = 'https://oneifish76-creator.github.io/tunnel-free-route/';
const SHOT = process.env.HR_SHOTS || path.join(os.tmpdir(), 'happy-route-shots'); fs.mkdirSync(SHOT, { recursive: true });
const PHONE = { viewport: { width: 390, height: 800 }, hasTouch: true, isMobile: true }, DESK = { viewport: { width: 1280, height: 850 } };
const ANDROID = 'Mozilla/5.0 (Linux; Android 15) Chrome/140 Mobile';
let failed = 0; const check = (name, ok, more = '') => { if (!ok) failed++; console.log(ok ? '통과' : '실패', '|', name, more === '' ? '' : '| ' + more); };
// 화면 안쪽 함수를 시험에서 부를 수 있게 덧붙이는 부분. index.html 에서 curV·px·view·draw 이름이 바뀌면 함께 고친다
const HOOK = 'function pxx(v){return px(v.x,v.y)}function setv(v){view=v;draw()}function getk(){return view.k}function lineNow(){return R.routes[sel].line}function endsNow(){return[S.from,S.to]}\n';
async function open(browser, opt = PHONE) {
  const c = await browser.newContext(opt), p = await c.newPage(); p.on('pageerror', e => check('페이지 오류', false, e.message));
  await c.route('**/*', r => { const u = r.request().url(); if (u.includes('docs.google')) return r.fulfill({ body: 'form' }); if (!u.startsWith(O)) return r.abort();
    const f = D + (u.slice(O.length).split('?')[0] || 'index.html'); if (!fs.existsSync(f)) return r.fulfill({ status: 404 });
    if (!f.endsWith('index.html')) return r.fulfill({ path: f });
    const s = fs.readFileSync(f, 'utf8'); if (!s.includes('function curV(')) throw Error('index.html 에 curV 가 없다. lib.js 의 HOOK 을 고칠 것');
    return r.fulfill({ contentType: 'text/html', body: s.replace('function curV(', HOOK + 'function curV(') }); });
  await p.goto(O); await p.waitForSelector('.card', { timeout: 40000 }); await p.waitForTimeout(2500); return p;
}
const idle = async p => { await p.waitForTimeout(700); await p.waitForFunction(() => document.querySelector('#run').textContent === '길 찾기'); };
async function find(p, from, to) { for (const [k, v] of [['from', from], ['to', to]]) { await p.fill('#' + k, v); await p.waitForTimeout(400); await p.click(`#l${k[0]} li`); } await p.click('#run'); await idle(p); }
const cards = p => p.$$eval('.card', a => a.map(x => x.innerText.replace(/\n+/g, ' ')));
const overflow = p => p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
const done = () => { console.log(failed ? `실패 ${failed}건` : '모두 통과'); process.exit(failed ? 1 : 0); };
const main = f => { const { chromium } = require('playwright'); chromium.launch().then(async b => { await f(b); await b.close(); done(); }).catch(e => { console.log('실패 | 멈춤 |', e.message.slice(0, 600)); process.exit(1); }); };
const engine = () => { const { Engine } = require(D + 'worker.js'); return new Engine(JSON.parse(fs.readFileSync(D + 'roads.json'))); };
module.exports = { fs, REPO, D, O, SHOT, PHONE, DESK, ANDROID, check, open, idle, find, cards, overflow, done, main, engine };
