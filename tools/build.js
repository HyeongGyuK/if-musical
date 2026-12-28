// 사이트 만들기: core/(모든 공연 공통) + shows/<공연>/(그 공연만의 파일) → _site/<공연>/
// GitHub에 올리면 GitHub Actions가 이걸 자동으로 돌려요. 내 컴퓨터에서 미리 보려면: node tools/build.js
// 결과 _site/ 는 저장소에 올리지 않아요 (.gitignore).
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const ROOT = path.join(__dirname, '..'), OUT = path.join(ROOT, '_site');
const CORE = path.join(ROOT, 'core'), SHOWS = path.join(ROOT, 'shows');
const NEED = ['show.js', 'config.js', 'staging.html', 'manifest.webmanifest', 'icon-192.png'];
const BANNED = /\.(mp3|m4a|wav|aac|pdf|zip)$/i;   // 악보·음원은 저작권 자료라 저장소에 두지 않아요 (구글 드라이브에만)

const fail = msg => { console.error('❌ ' + msg); process.exit(1); };
function copyDir(src, dst, skip) {
  fs.mkdirSync(dst, { recursive: true });
  for (const name of fs.readdirSync(src)) {
    if (name.startsWith('.') || (skip && skip(name))) continue;
    const s = path.join(src, name), d = path.join(dst, name);
    if (fs.statSync(s).isDirectory()) copyDir(s, d);
    else { if (BANNED.test(name)) fail(`${path.relative(ROOT, s)} — 악보·음원 파일은 저장소에 올리면 안 돼요. 구글 드라이브에 두세요.`); fs.copyFileSync(s, d); }
  }
}
function readShow(file) {
  const ctx = { self: {} }; ctx.window = ctx.self;
  try { vm.runInNewContext(fs.readFileSync(file, 'utf8'), ctx, { filename: file }); }
  catch (e) { fail(`${path.relative(ROOT, file)} 에 문법 오류가 있어요: ${e.message}`); }
  if (!ctx.self.SHOW) fail(`${path.relative(ROOT, file)} 에 self.SHOW = { … } 가 없어요.`);
  return ctx.self.SHOW;
}

fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
const template = fs.readFileSync(path.join(CORE, 'apps-script', 'Code.template.gs'), 'utf8');
// Apps Script 버전 = 공통 Code.gs 내용으로 만든 짧은 값 (공통 Code.gs가 바뀌면 바뀌어요)
const CODEVER = require('crypto').createHash('sha1').update(template).digest('hex').slice(0, 8);
const list = [], stores = {};
for (const dir of fs.readdirSync(SHOWS).sort()) {
  const src = path.join(SHOWS, dir);
  if (!fs.statSync(src).isDirectory() || dir.startsWith('.')) continue;
  if (!/^[a-z0-9-]+$/.test(dir)) fail(`shows/${dir} — 폴더 이름은 영어 소문자·숫자·- 만 써 주세요 (주소에 들어가요).`);
  for (const f of NEED) if (!fs.existsSync(path.join(src, f))) fail(`shows/${dir}/${f} 가 없어요.`);
  const S = readShow(path.join(src, 'show.js'));
  const st = S.store || '';
  if (stores[st] !== undefined) fail(`shows/${dir} 와 shows/${stores[st]} 의 show.js store 값('${st}')이 같아요. 공연마다 달라야 기기 저장소가 섞이지 않아요.`);
  stores[st] = dir;
  const out = path.join(OUT, dir);
  copyDir(CORE, out, n => n === 'apps-script');   // 1) 공통 파일
  copyDir(src, out);                                // 2) 이 공연 파일 (같은 이름이면 이 공연 것이 이겨요)
  // 3) Apps Script: 공통 Code.gs + 이 공연 설정 3줄
  const A = S.appsScript || {};
  const gs = template.replace('@@CODEVER@@', CODEVER).replace('@@NAME@@', S.name || dir).replace('@@VIDEO@@', A.notionVideoPage || '').replace('@@SCHED@@', A.notionSchedDb || '');
  fs.mkdirSync(path.join(out, 'apps-script'), { recursive: true });
  fs.writeFileSync(path.join(out, 'apps-script', 'Code.gs'), gs);
  fs.writeFileSync(path.join(out, 'apps-script', 'version.json'), JSON.stringify({ version: CODEVER }));
  list.push({ dir, name: S.name || dir, en: S.en || '', color: S.themeColor || '#141416', accent: (S.theme || {}).c9a45c || '#c9a45c', period: S.period || '', ended: !!S.ended });
  console.log(`✅ ${dir}  (${S.name || ''})`);
}
if (!list.length) fail('shows/ 안에 공연 폴더가 없어요.');
copyDir(path.join(ROOT, 'site'), OUT);          // 첫 화면 (공연 목록)
fs.writeFileSync(path.join(OUT, 'shows.json'), JSON.stringify(list, null, 1));
fs.writeFileSync(path.join(OUT, '.nojekyll'), '');
console.log(`\n사이트 완성: _site/ (공연 ${list.length}개 · Apps Script 버전 ${CODEVER})`);
