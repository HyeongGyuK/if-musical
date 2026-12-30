// 허브 공통 — 드라이브 음원 목록·기기 저장소·정리본 읽기 (음악, 큐시트, 내 등장 큐, 모두 받아두기가 같이 써요)
// 넘버 목록과 음원 찾는 규칙은 show.js(SHOW.music)에서 읽어요. 고치면 이 파일을 부르는 곳의 hublib.js?v= 숫자를 올려주세요.
(function () {
'use strict';
const SHOW = window.SHOW || {}, SM = SHOW.music || {}, SP = SHOW.store || '';
const CLOUD = (window.HUB_CONFIG && HUB_CONFIG.scriptUrl) || '';
const store = { get(k, d) { try { const v = localStorage.getItem(SP + 'lp-' + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(SP + 'lp-' + k, JSON.stringify(v)); } catch (e) {} } };
const NUMS = SM.nums || [], TRACK_RE = SM.trackRe || [];
const numOf = n => NUMS.find(x => x.n === n);
// 음원 파일 → 넘버. trackMatch 'number' = 파일 앞 번호("4. Land of Lola.mp3"), 'title' = 곡 이름
function trackNum(name) {
  const base = String(name).replace(/\.\w+$/, '').normalize('NFC');
  if (SM.trackMatch === 'number') { const m = base.match(/^\s*(\d+)(?:\s*-\s*(\d+))?\s*[.)_ -]/); return m && numOf(+m[1]) ? +m[1] : 0; }
  for (const [n, re] of TRACK_RE) if (re.test(base)) return n;
  return 0;   // 앞 번호는 예전 순서일 수 있어 믿지 않아요 → BGM·효과음은 "기타 음원"으로
}
const trackPart = name => SM.trackMatch === 'number' ? +((String(name).match(/^\s*\d+\s*-\s*(\d+)/) || [])[1] || 0) : 0;
// 공연본: 파일 이름에 "공연본 08" "공연본 11-2"처럼 적힌 공연용 MR. 앞의 넘버와 따로 공연 순서를 나타내요
const showNo = name => { const m = String(name).normalize('NFC').match(/공연본\s*(\d+)(?:-(\d+))?/); return m ? [+m[1], +(m[2] || 0)] : null; };
const showLast = SM.showAct2 || Infinity;   // 이 번호부터 2막
const shortName = name => String(name).normalize('NFC').replace(/\.\w+$/, '').replace(/^\s*M?\d+(-\d+)?\s*[._ -]*/i, '').replace(/_/g, ' ').replace(/\s*\b(MR|AR)\b\s*/gi, ' ').trim();

// ── 서버 요청 (바쁘면 다시 시도) ──
async function gasJSON(url, readText) {
  let last;
  if (navigator.onLine === false) throw new Error('인터넷이 연결되어 있지 않아요');   // 기다리지 않고 바로 저장본으로
  for (let n = 0; n < 4; n++) {
    if (n) await new Promise(r => setTimeout(r, 1200 * 2 ** (n - 1) + Math.random() * 1500));
    let text;
    try { const r = await fetch(url); text = readText ? await readText(r) : await r.text(); } catch (e) { last = e; continue; }
    let j; try { j = JSON.parse(text); } catch (e) { last = new Error('서버가 바빠요. 잠시 후 다시 시도해 주세요.'); continue; }
    if (j && j.error && j.retry) { last = new Error(j.error); continue; }
    return j;
  }
  throw last || new Error('연결 문제');
}
// 저장 요청. 같은 줄을 다시 보내도 겹치지 않게 id를 정해서 보내는 곳에서만 써요
async function gasPost(body) {
  if (navigator.onLine === false) throw new Error('인터넷이 연결되어 있지 않아서 저장할 수 없어요');
  let last;
  for (let n = 0; n < 4; n++) {
    if (n) await new Promise(r => setTimeout(r, 1200 * 2 ** (n - 1) + Math.random() * 1000));
    let j; try { j = JSON.parse(await (await fetch(CLOUD, { method: 'POST', body: JSON.stringify(body) })).text()); } catch (e) { last = new Error('저장하지 못했어요. 인터넷을 확인해 주세요.'); continue; }
    if (j.error && j.retry) { last = new Error(j.error); continue; }
    if (j.error) throw new Error(j.error);
    return j;
  }
  throw last;
}
// 큐시트에서 고친 내용 (시트 "큐시트수정" 탭). 받을 때마다 기기에도 저장해서 인터넷이 없어도 보여요
const cueEdits = {
  cached() { try { return JSON.parse(localStorage.getItem(SP + 'cue-edits')) || []; } catch (e) { return []; } },
  // null = Apps Script가 아직 예전 버전 (고치기 기능 없음)
  async fetch() { const j = await gasJSON(CLOUD + '?action=cues'); return Array.isArray(j.cues) ? j.cues : null; },
  keep(list) { localStorage.setItem(SP + 'cue-edits', JSON.stringify(list)); }
};
// ── 기기 저장소 (대사 연습과 같은 저장소를 같이 써요: 한 번 받은 음원은 양쪽에서 바로 나와요) ──
function idbOpen(name, stores) {
  return new Promise((res, rej) => {
    if (!window.indexedDB) return rej(new Error('no idb'));
    let done = false; const fin = (f, v) => { if (!done) { done = true; clearTimeout(tm); f(v); } };
    const tm = setTimeout(() => fin(rej, new Error('idb blocked')), 3500);
    const go = ver => {
      const r = ver ? indexedDB.open(name, ver) : indexedDB.open(name);
      r.onupgradeneeded = () => { const db = r.result; stores.forEach(s => { if (!db.objectStoreNames.contains(s)) db.createObjectStore(s, { keyPath: 'id' }); }); };
      r.onsuccess = () => { const db = r.result; if (stores.some(s => !db.objectStoreNames.contains(s))) { const v = db.version + 1; db.close(); return go(v); } db.onversionchange = () => db.close(); fin(res, db); };
      r.onerror = () => fin(rej, r.error); r.onblocked = () => {};
    };
    go();
  });
}
let tdbP = null;
const tdb = () => tdbP || (tdbP = idbOpen(SP + 'kb-tracks', ['tracks']).catch(e => { tdbP = null; throw e; }));
const tx = async (mode, fn) => { const db = await tdb(); return new Promise((res, rej) => { const t = db.transaction('tracks', mode), s = t.objectStore('tracks'); const r = fn(s); t.oncomplete = () => res(r && r.result); t.onerror = () => rej(t.error); }); };
const tget = id => tx('readonly', s => s.get(id));
const tput = rec => tx('readwrite', s => s.put(rec));
const tdel = id => tx('readwrite', s => s.delete(id));
const unb64 = str => { const bin = atob(str), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; };

// ── 오늘 공연 팀 (이 기기에 저장, 날짜도 같이 — 지난번에 고른 팀으로 잘못 트는 걸 막아요) ──
const verKey = f => 'mr|' + String(f.name).normalize('NFC').replace(/\.\w+$/, '');
const today = () => { const d = new Date(); return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`; };
let castRows = null;
const isTeamRow = i => i.section === 'clips' && i.data && i.data.type === '팀';
const team = {
  get() { const v = store.get('mTeam', null); return v && /^[ABC]$/.test(v.t) ? v.t : ''; },
  set(t) { store.set('mTeam', { t, on: today() }); },
  old() { const v = store.get('mTeam', null); return v && v.t && v.on !== today() ? String(v.on).split('-').slice(1).join('/') : ''; },
  cast() {
    if (castRows) return castRows;
    let L = []; try { L = JSON.parse(localStorage.getItem(SP + 'hub-cache') || '[]').filter(i => i.section === 'cast').map(i => i.data); } catch (e) {}
    if (!L.length) L = store.get('mCast', []) || [];
    return L.length ? castRows = L : [];
  },
  // 허브에서 정한 "이 팀은 이 버전" (팀 모두에게 적용). 시트 "연습구간" 탭에 type='팀'인 줄로 저장해요
  assign: null, auto: true,
  assigned(key, t) {
    if (!this.assign) { let L = []; try { L = JSON.parse(localStorage.getItem(SP + 'hub-cache') || '[]').filter(isTeamRow).map(i => i.data); } catch (e) {} this.assign = L.length ? L : store.get('mAssign', []) || []; }
    return this.assign.find(d => d.key === key && d.team === t) || null;
  },
  take(items) {   // 새로 받은 허브 목록에서 캐스팅 표와 팀 버전을 챙겨요
    if (!Array.isArray(items) || !items.length) return;
    const L = items.filter(i => i.section === 'cast').map(i => i.data); if (L.length) { castRows = L; store.set('mCast', L); }
    this.assign = items.filter(isTeamRow).map(i => i.data); store.set('mAssign', this.assign);
    window.dispatchEvent(new Event('hub-team'));
  },
  async load() { if (!CLOUD) return; try { this.take((await gasJSON(CLOUD)).items); } catch (e) {} },
  // f = null이면 정한 걸 지워요 (이름으로 자동 찾기로 돌아감)
  async setVer(key, t, f, title, who) {
    const id = `clips:team-${key}-${t}`, data = f && { type: '팀', title: `${title} · ${t}팀 버전`, key, team: t, ver: verKey(f), fid: f.id, who };
    try { await gasPost(f ? { action: 'save', section: 'clips', id, data, who } : { action: 'delete', section: 'clips', id, who }); } catch (e) { if (f || !/이미 지워졌/.test(e.message)) throw e; }
    this.assigned(key, t); this.assign = [...this.assign.filter(d => !(d.key === key && d.team === t)), ...(f ? [data] : [])]; store.set('mAssign', this.assign);
    try { const c = JSON.parse(localStorage.getItem(SP + 'hub-cache') || '[]').filter(i => i.id !== id); localStorage.setItem(SP + 'hub-cache', JSON.stringify(f ? [...c, { id, section: 'clips', data }] : c)); } catch (e) {}
  },
  // 파일 이름의 배우 이름 → 팀. "롤라 더블(문경구)" 같은 더블 표기는 빼고 이름만 적힌 칸으로 찾아요
  of(name) {
    const w = (String(name).normalize('NFC').match(/\(([^)]*)\)/g) || []).join(' ').match(/[가-힣]{2,4}/g) || [], out = new Set();
    w.forEach(x => { for (const d of this.cast()) { const hit = ['a', 'b', 'c'].filter(k => String(d[k] || '').split(/[\/,]/).map(s => s.trim()).some(s => /^[가-힣]{2,4}$/.test(s) && s.endsWith(x))); if (hit.length) { hit.forEach(k => out.add(k.toUpperCase())); break; } } });
    return [...out].sort();
  }
};
// ── 드라이브 파일 목록 ──
const BIG = 50 * 1048576;   // Apps Script가 이보다 큰 파일은 내주지 못해요 (구글 제한)
const files = {
  list: [], by: {}, show: [], ok: null, err: '',
  async load(force) {
    if (!CLOUD) { this.ok = false; this.err = '드라이브 주소가 설정되지 않았어요.'; return; }
    try {
      const j = await gasJSON(CLOUD + '?action=tracks' + (force ? '&fresh=1' : ''));
      this.list = j.tracks || []; this.err = j.error || ''; this.ok = !j.error;
      if (this.ok) store.set('mTracks', this.list); else if (!this.list.length) this.list = store.get('mTracks', []) || [];
    } catch (e) { this.ok = false; this.err = '인터넷 연결을 확인해 주세요. (기기에 받아둔 곡은 들을 수 있어요)'; this.list = store.get('mTracks', []) || []; }
    this.index(); if (this.hasVers() && team.auto) team.load();   // 기다리지 않아요. 받으면 'hub-team' 이벤트로 알려요
  },
  // 저장해 둔 목록으로 먼저 보여주기 (새 목록은 load()가 이어서 받아요)
  cached() { this.list = store.get('mTracks', []) || []; this.index(); return this.list.length > 0; },
  // 넘버 하나의 음원: 기본 음원 먼저, 그다음 추가 음원(1-1, 느린·빠른 …). kind를 주면 그 종류만
  of(n, kind) { const o = this.by[n]; return o ? [o.ar, o.mr, ...o.parts].filter(f => f && f.kind !== 'score' && (!kind || f.kind === kind)) : []; },
  tooBig: t => +t.size > BIG,
  // 이어듣기용: 한 곡 전체 파일("8. …")이 있으면 그 곡의 조각 파일("8-1", "8-2" …)은 빼요
  flow(n, kind) { const L = this.of(n, kind); return L.some(f => !trackPart(f.name)) ? L.filter(f => !trackPart(f.name)) : L; },
  // 버전이 여럿인 공연본에서 틀 것 하나. sure=false면 어느 팀 버전인지 몰라서 그냥 첫 번째
  // 팀을 고르면 파일 이름 괄호 안의 배우 이름을 캐스팅 표와 맞춰요: "Step One (창훈, 동영)" → B팀·C팀. 이름 없는 파일이 딱 하나면 나머지 팀 것
  teamsOf(f) { return ['A', 'B', 'C'].filter(t => { const v = this.ver(f.key, t); return v.sure && !v.picked && v.f.id === f.id; }); },
  ver(key, T = team.get()) {
    const L = this.show.filter(x => x.key === key), k = (store.get('mShowPick', {}) || {})[key + (T ? '@' + T : '')];
    if (L.length < 2) return { f: L[0] || null, sure: true, many: false };
    if (T) {
      const s = team.assigned(key, T), set = s && (L.find(x => x.id === s.fid) || L.find(x => verKey(x) === s.ver)); if (set) return { f: set, sure: true, many: true, set: true };
      const mine = L.filter(x => team.of(x.name).includes(T)), un = L.filter(x => !team.of(x.name).length);
      if (mine.length === 1) return { f: mine[0], sure: true, many: true };
      if (!mine.length && un.length === 1) return { f: un[0], sure: true, many: true };
    }
    const hit = L.find(x => verKey(x) === k); if (hit) return { f: hit, sure: true, many: true, picked: true };
    return { f: L[0], sure: false, many: true };
  },
  pickVer(f) { const T = team.get(), m = store.get('mShowPick', {}) || {}; m[f.key + (T ? '@' + T : '')] = verKey(f); store.set('mShowPick', m); },
  hasVers() { return this.show.some(f => this.show.some(x => x !== f && x.key === f.key)); },
  unsure() { return [...new Set(this.show.map(f => f.key))].map(k => this.ver(k)).filter(v => v.many && !v.sure).map(v => v.f); },
  // 공연본이 아닌 기존 MR (공연본과 합쳐진 곡도 포함, 기존 파일 이름 그대로). 조각은 flow()처럼 빼요
  old(n) {
    const L = this.list.filter(t => t.kind === 'mr' && !showNo(t.name) && trackNum(t.name) === n).sort((a, b) => String(a.name).localeCompare(String(b.name), 'ko', { numeric: true })).map(t => ({ ...t, part: trackPart(t.name), label: shortName(t.name), note: '' }));
    return L.some(f => !f.part) ? L.filter(f => !f.part) : L;
  },
  // 이 기기에 제대로 받아둔 음원 id
  async stored() {
    const have = new Map();
    try {
      const db = await tdb();
      await new Promise((res, rej) => { const r = db.transaction('tracks').objectStore('tracks').openCursor(); r.onsuccess = () => { const c = r.result; if (!c) return res(); if (c.value.blob) have.set(c.value.id, c.value.blob.size); c.continue(); }; r.onerror = () => rej(r.error); });
    } catch (e) {}
    return new Set(this.list.filter(t => have.get(t.id) > 0 && (!t.size || have.get(t.id) === +t.size)).map(t => t.id));
  },
  index() {
    const by = {}, no = t => t.kind === 'mr' ? showNo(t.name) : null, bare = t => String(t.name).normalize('NFC').replace(/\.\w+$/, '');
    // 공연본이 있으면 그 곡의 기본 MR은 공연본. 예전 MR과 똑같은 소리면 하나만 보여요 (전달할 때 붙는 출처 정보 때문에 5KB쯤 클 수 있어요. 받아둔 음원·악보 타이밍이 이어지게 예전 id를 써요)
    const same = (a, b) => b.kind === 'mr' && !no(b) && trackNum(a.name) && trackNum(a.name) === trackNum(b.name) && +b.size > 0 && +a.size >= +b.size && +a.size - +b.size < 8192, gone = new Set();
    const all = this.list.map(t => { if (!no(t)) return t; const o = this.list.find(b => same(t, b) && !gone.has(b.id)); if (!o) return t; gone.add(o.id); return { ...t, id: o.id, size: o.size }; }).filter(t => no(t) || !gone.has(t.id));
    const order = (a, b) => { const x = no(a), y = no(b); return x && y ? x[0] - y[0] || x[1] - y[1] || bare(a).localeCompare(bare(b), 'ko', { numeric: true }) : x ? -1 : y ? 1 : 0; };
    // 같은 넘버에 파일이 여럿이면(보드카 두 버전, 칵테일 사랑 느린·빠른 …) 첫 번째가 기본, 나머지는 추가 버튼
    all.sort((a, b) => order(a, b) || String(a.name).localeCompare(String(b.name), 'ko', { numeric: true })).forEach(t => {
      if (!t.kind) return;
      const n = t.kind === 'score' ? (trackNum(t.name) || -1) : trackNum(t.name);   // 0 = 곡 이름이 없는 BGM·효과음
      if (n < 0) return;
      const o = by[n] || (by[n] = { ar: null, mr: null, score: null, parts: [] });
      if (n === 0) { by[0].parts.push({ ...t, part: by[0].parts.length + 1, label: shortName(t.name), note: '' }); return; }
      const start = (t.name.match(/(\d+)\s*초\s*부터/) || [])[1];
      const f = { ...t, part: 0, label: shortName(t.name), note: start ? `노래는 ${start}초부터 시작해요` : '' };
      const pt = trackPart(t.name);
      if (pt) { f.part = pt; f.label = `${n}-${pt}`; o.parts.push(f); }
      else if (!o[t.kind]) o[t.kind] = f; else { f.part = o.parts.length + 1; o.parts.push(f); }
    });
    this.by = by;
    // 공연 순서 목록: key가 같은 파일이 여럿이면 버전(배우별·키별)
    this.show = all.filter(no).map(t => { const x = no(t), n = trackNum(t.name); return { ...t, n, no: x, key: x[0] + '-' + x[1], act: x[0] < showLast ? 1 : 2, title: shortName(t.name).replace(/^공연본\s*\d+(-\d+)?\s*[._ -]*/, '') }; });
  },
  urls: new Map(),
  async blob(t, onProgress, fresh, keep) {
    // 휴대폰에 저장해 둔 파일: 크기가 맞고 실제로 읽히는지 확인해요 (아이폰에서 저장본이 깨져 안 열리는 경우가 있어요)
    if (!fresh) try {
      const c = await tget(t.id);
      if (c && c.blob) {
        if (c.blob.size > 0 && (!t.size || c.blob.size === +t.size)) { try { await c.blob.slice(0, 16).arrayBuffer(); return c.blob; } catch (e) {} }
        tdel(t.id).catch(() => {});
      }
    } catch (e) {}
    else tdel(t.id).catch(() => {});
    if (this.tooBig(t)) throw new Error(`파일이 너무 커요(${Math.round(t.size / 1048576)}MB). 드라이브에 MP3로 바꿔 올려 주세요`);
    const j = await gasJSON(CLOUD + '?action=trackGet&id=' + encodeURIComponent(t.id), async r => {
      if (!(r.body && r.body.getReader)) return r.text();
      let text = ''; const rd = r.body.getReader(), dec = new TextDecoder(); let got = 0;
      for (;;) { const { done, value } = await rd.read(); if (done) break; got += value.length; text += dec.decode(value, { stream: true }); onProgress && onProgress(Math.min(1, got * 0.75 / (t.size || 1))); }
      return text + dec.decode();
    });
    if (j.error) throw new Error(j.error);
    const blob = new Blob([unb64(j.data)], { type: j.mime || 'audio/mpeg' });
    const put = tput({ id: t.id, name: t.name, blob, at: Date.now() });
    if (keep) await put; else put.catch(() => {});   // keep: 기기에 정말 저장됐는지까지 확인 (모두 받아두기)
    return blob;
  },
  pend: new Map(),
  url(t, onProgress) {   // 미리 받는 중인 곡을 누르면 두 번 받지 않고 그걸 기다려요
    if (this.urls.has(t.id)) return Promise.resolve(this.urls.get(t.id));
    if (!this.pend.has(t.id)) this.pend.set(t.id, (async () => { try { const u = URL.createObjectURL(await this.blob(t, onProgress)); this.urls.set(t.id, u); return u; } finally { this.pend.delete(t.id); } })());
    return this.pend.get(t.id);
  }
};

// ── 동선·대본 정리본: 팀 공유본(☁️)이 더 최신이면 그걸로. 인터넷이 없으면 기기에 받아둔 공유본으로 ──
const sdb = () => new Promise((res, rej) => { const r = indexedDB.open(SP + 'kb-staging', 1); r.onupgradeneeded = () => r.result.createObjectStore('s'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
const sharedGet = async () => { try { const db = await sdb(); return await new Promise(r => { const q = db.transaction('s').objectStore('s').get('shared'); q.onsuccess = () => r(q.result || null); q.onerror = () => r(null); }); } catch (e) { return null; } };
const sharedPut = async v => { const db = await sdb(); return new Promise((res, rej) => { const t = db.transaction('s', 'readwrite'); t.objectStore('s').put(v, 'shared'); t.oncomplete = () => res(); t.onerror = () => rej(t.error); }); };
async function loadState() {
  let file = null, shared = null;
  try { file = stagingState(await (await fetch('staging.html', { cache: 'no-cache' })).text()); } catch (e) {}
  try {
    const host = parent !== window ? parent : opener;
    if (host && host.hubStagingShared) { const t = await host.hubStagingShared(); if (t) shared = JSON.parse(t); }
  } catch (e) {}
  if (!shared && CLOUD && navigator.onLine !== false) {
    try { const j = await (await fetch(CLOUD + '?action=stagingGet')).json(); if (j.state) shared = JSON.parse(j.state); } catch (e) {}
  }
  if (!shared) { try { const c = await sharedGet(); if (c && c.text) shared = JSON.parse(c.text); } catch (e) {} }
  if (shared && (!file || (+shared.lastSavedAt || 0) > (+file.lastSavedAt || 0))) return [shared, '☁️ 팀 공유본'];
  return [file, '정리본 파일'];
}
const code = n => 'M' + (SM.pad ? String(n).padStart(2, '0') : n);

window.HubLib = { team, CLOUD, NUMS, numOf, code, trackNum, trackPart, shortName, gasJSON, files, loadState, sharedGet, sharedPut, gasPost, cueEdits };
})();
