// 매일 자동 점검: 실제 사이트와 Apps Script가 잘 되는지 봐요. (.github/workflows/check.yml 이 매일 아침 돌려요)
// 읽기만 해요 — 저장·노션 맞추기는 부르지 않아요. 문제가 있으면 끝날 때 실패(1)로 끝나서 GitHub이 메일을 보내요.
// 저장소가 공개라 기록도 공개돼요: 사람 이름·일정 내용은 찍지 않고 개수만 찍어요.
// 내 컴퓨터에서:  node tools/check.js        (가짜 서버로 시험: CHECK_LOCAL=kinkyboots node tools/check.js)
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.join(__dirname, '..'), LOCAL = process.env.CHECK_LOCAL || '';
const SITE = LOCAL ? 'http://localhost:8765/' : 'https://hyeonggyuk.github.io/if-musical/';
const WAIT = LOCAL ? 50 : 8000;
const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const lines = [], bad = [];
const ok = m => { lines.push('✅ ' + m); console.log('  ✅ ' + m); };
const no = m => { lines.push('❌ ' + m); bad.push(m); console.log('  ❌ ' + m); };

// 잠깐 느린 건 문제로 보지 않게 세 번까지 다시 해요
async function get(url, json) {
  let last;
  for (let n = 0; n < 3; n++) {
    if (n) await sleep(WAIT * n);
    try {
      const r = await fetch(url, { signal: AbortSignal.timeout(90000), cache: 'no-store' });
      if (!r.ok) { last = new Error('응답 ' + r.status); continue; }
      const t = await r.text(); if (!json) return t;
      let j; try { j = JSON.parse(t); } catch (e) { last = new Error('응답이 데이터가 아니에요 (배포 설정이나 구글 한도 확인)'); continue; }
      if (j && j.error && j.retry) { last = new Error(j.error); continue; }
      return j;
    } catch (e) { last = e; }
  }
  throw last;
}
// 공연 설정과 음원 규칙은 사이트와 똑같은 파일(show.js · config.js · hublib.js)로 읽어요
function load(dir) {
  const w = { localStorage: { getItem: () => null, setItem() {} }, navigator: {} }; w.window = w; w.self = w; vm.createContext(w);
  for (const f of [`shows/${dir}/show.js`, `shows/${dir}/config.js`, 'core/hublib.js']) vm.runInContext(read(f), w, { filename: f });
  return { SHOW: w.SHOW, API: LOCAL ? SITE + 'api' : w.HUB_CONFIG.scriptUrl, lib: w.HubLib };
}

async function checkShow(dir) {
  const { SHOW, API, lib } = load(dir), base = LOCAL ? SITE : SITE + dir + '/', name = SHOW.name;
  console.log(`\n== ${name}`); lines.push(`\n**${name}**`);
  const part = async (label, fn) => { try { await fn(); } catch (e) { no(`${name}: ${label} — ${e.message}`); } };

  await part('사이트가 열리지 않아요', async () => {
    for (const f of ['index.html', 'app.js', 'hublib.js', 'music.html', 'cuesheet.html', 'mycue.html', 'offline.html', 'practice.html', 'staging.html']) {
      try { if ((await get(base + f)).length < 500) throw new Error('내용이 비어 있어요'); } catch (e) { throw new Error(`${f} ${e.message}`); }
    }
    ok('사이트 화면 9개');
  });
  let up = true;
  await part('Apps Script가 응답하지 않아요', async () => {
    up = false;
    const info = await get(API + '?action=version', true), have = info.version, want = (await get(base + 'apps-script/version.json', true)).version; up = true;
    if (have !== want) no(`${name}: Apps Script가 예전 버전이에요 (지금 ${have || '?'}, 최신 ${want}) — 허브의 Apps Script 업데이트 안내를 따라 주세요`); else ok(`Apps Script ${have}`);
    // 노션 연동: 마지막 결과만 봐요 (점검 때문에 연동을 돌리지는 않아요)
    const n = info.notion;
    if (n && n.quota) no(`${name}: 구글의 하루 요청 한도를 다 써서 노션 연동이 쉬고 있어요 — 24시간 안에 저절로 풀려요. 자꾸 나오면 확인이 필요해요`);
    else if (n && Date.now() - n.at > 3 * 36e5) no(`${name}: 노션 연동이 ${n.at ? Math.round((Date.now() - n.at) / 36e5) + '시간째' : ''} 돌지 않았어요 — Apps Script의 트리거를 확인해 주세요`);
    else if (n && n.errors) no(`${name}: 노션 연동에 문제가 ${n.errors}개 있어요 — 허브 연습영상의 "노션과 맞추기"를 눌러 내용을 확인해 주세요`);
    else if (n) ok(`노션 연동 (마지막 ${Math.round((Date.now() - n.at) / 6e4)}분 전, 요청 ${n.calls}번)`);
  });
  if (!up) return;
  await part('시트를 읽지 못했어요', async () => {
    const items = (await get(API, true)).items || [], n = k => items.filter(i => i.section === k).length;
    const need = { schedule: '일정', cast: '캐스팅', shows: '공연일정', videos: '연습영상', showday: '공연 당일' };
    const empty = Object.keys(need).filter(k => !n(k));
    if (empty.length) no(`${name}: ${empty.map(k => need[k]).join(', ')} 목록이 비어 있어요 — 시트의 탭 이름이나 내용이 지워졌는지 확인해 주세요`);
    else ok(Object.keys(need).map(k => `${need[k]} ${n(k)}`).join(' · '));
  });
  await part('음원 목록을 읽지 못했어요', async () => {
    const j = await get(API + '?action=tracks&fresh=1', true); if (j.error) throw new Error(j.error);
    const L = (j.tracks || []).filter(t => t.kind), mr = L.filter(t => t.kind === 'mr');
    const big = L.filter(lib.files.tooBig);
    if (big.length) no(`${name}: 50MB가 넘어 재생할 수 없는 음원 — ${big.map(t => `${t.name} (${Math.round(t.size / 1048576)}MB)`).join(', ')} → MP3로 바꿔 올려 주세요`);
    const miss = lib.NUMS.filter(x => !mr.some(t => lib.trackNum(t.name) === x.n));
    if (miss.length) no(`${name}: MR이 없는 넘버 — ${miss.map(x => `${lib.code(x.n)} ${x.t}`).join(', ')}`);
    if (!big.length && !miss.length) ok(`음원 ${L.length}개, 모든 넘버에 MR 있음`);
    // 가장 작은 MR 하나를 실제로 받아 봐요
    const t = mr.filter(x => +x.size > 0).sort((a, b) => a.size - b.size)[0]; if (!t) return;
    const g = await get(API + '?action=trackGet&id=' + encodeURIComponent(t.id), true);
    const got = g.data ? Buffer.from(g.data, 'base64').length : 0;
    if (got !== +t.size) no(`${name}: 음원 받기가 안 돼요 — ${g.error || '크기가 달라요'}`); else ok('음원 받기');
  });
  await part('정리본 공유본을 확인하지 못했어요', async () => { const j = await get(API + '?action=stagingMeta', true); if (j.error) throw new Error(j.error); ok(j.meta ? '정리본 팀 공유본 있음' : '정리본은 사이트 파일 사용 (팀 공유본 없음)'); });
}

(async () => {
  const dirs = LOCAL ? [LOCAL] : fs.readdirSync(path.join(ROOT, 'shows')).filter(d => fs.existsSync(path.join(ROOT, 'shows', d, 'show.js')));
  if (!LOCAL) try { const n = (await get(SITE + 'shows.json', true)).length; ok(`첫 화면 공연 목록 ${n}개`); } catch (e) { no('첫 화면 공연 목록이 열리지 않아요 — ' + e.message); }
  for (const d of dirs) { if (load(d).SHOW.ended) { console.log(`\n== ${d}: 끝난 공연이라 건너뛰어요`); continue; } await checkShow(d); }
  const head = bad.length ? `## ❌ 문제 ${bad.length}개\n${bad.map(x => '- ' + x).join('\n')}\n` : '## ✅ 모두 괜찮아요\n';
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, head + '\n' + lines.join('  \n') + '\n');
  console.log(bad.length ? `\n문제 ${bad.length}개` : '\n모두 괜찮아요');
  if (process.env.GITHUB_ACTIONS) bad.forEach(x => console.log('::error::' + x));
  process.exit(bad.length ? 1 : 0);
})();
