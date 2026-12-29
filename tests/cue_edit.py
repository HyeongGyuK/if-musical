"""큐시트 고치기 확인: 수정·메모·음원·숨기기·새 큐·되돌리기, 두 명이 같이 고칠 때, 진행 모드, 오프라인, Apps Script가 예전 버전일 때.

    node tools/build.js
    python3 tests/cue_edit.py          # 두 공연 모두 (서버를 스스로 켜고 꺼요, 8765가 비어 있어야 함)
"""
import json, os, subprocess, sys, tempfile, time, wave
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'http://localhost:8765/'
fails = []
def check(name, ok, info=''):
    print('  ' + ('✅' if ok else '❌'), name, info)
    if not ok: fails.append(name)

def run(pw, show):
    print('==', show); tmp = tempfile.mkdtemp(); os.makedirs(tmp + '/MR')
    for n in (['1. a.wav', '4. b.wav'] if show == 'kinkyboots' else ['M1.스물이 되면_MR.wav', 'M3.동물처럼_MR.wav']):
        with wave.open(f'{tmp}/MR/{n}', 'wb') as w: w.setnchannels(1); w.setsampwidth(1); w.setframerate(4000); w.writeframes(bytes([128]) * 2000)
    srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/{show}', f'{ROOT}/tests/sample-data.json'], env={**os.environ, 'TRACKS': tmp, 'SEED': 'someday' if show == 'someday' else ''}, stdout=subprocess.DEVNULL)
    time.sleep(1.5); b = pw.chromium.launch(); errs = []; msgs = []
    def user(name):
        c = b.new_context(viewport={'width': 390, 'height': 844}); c.route(lambda u: not u.startswith(BASE) and not u.startswith('blob:'), lambda r: r.abort())
        p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e)[:200])); p.on('dialog', lambda x: (msgs.append(x.message), x.accept()))
        opened(p); p.evaluate(f"n=>localStorage.setItem((window.SHOW.store||'')+'lp-myName',JSON.stringify(n))", name); return c, p
    def opened(p): p.goto(BASE + 'cuesheet.html'); p.wait_for_selector('.row'); p.wait_for_timeout(1200)
    texts = lambda p: p.evaluate("[...document.querySelectorAll('.row')].map(r=>{const c=r.cloneNode(true);c.querySelector('.ed').remove();return [...c.children].map(x=>x.innerText||x.textContent).join('\\n')})")
    keys = lambda p: p.evaluate("[...document.querySelectorAll('.row')].map(r=>r.dataset.key)")
    def edit(p, k): p.locator(f'.row[data-key="{k}"] [data-ed]').click(); p.wait_for_selector('#dlg[open]')
    def fill(p, **f):
        for k, v in f.items(): p.fill(f'#dlg [name={k}]', v)
    def do(p, what): p.click(f'#dlg [data-do={what}]'); p.wait_for_timeout(900); return not p.evaluate("document.getElementById('dlg').open")
    try:
        ca, a = user('가영'); cb, z = user('나래'); K = keys(a); N = len(K); orig = texts(a)
        check('이름표가 겹치지 않음', len(set(K)) == N, N)
        check('평소에는 고치기 버튼이 안 보임', not a.locator('[data-ed]').first.is_visible())
        a.click('#editBtn'); light = next(k for k in K if k.startswith('act|')); i = K.index(light)
        # 수정
        edit(a, light); check('아무것도 안 바꾸면 저장 안 함', do(a, 'save') and texts(a) == orig)
        edit(a, light); fill(a, cue='노래 끝나고 2초 뒤', act='암전 (천천히)', note='3초에 걸쳐'); a.screenshot(path=f'/tmp/{show}_form.png'); check('저장', do(a, 'save'))
        t = texts(a)[i]; check('고친 내용·메모·사람 표시', all(x in t for x in ['노래 끝나고 2초 뒤', '암전 (천천히)', '3초에 걸쳐', '가영']), t.replace('\n', ' ')[:80]); check('다른 큐는 그대로', [x for j, x in enumerate(texts(a)) if j != i] == [x for j, x in enumerate(orig) if j != i])
        # 새 큐 (사이에 여러 개)
        def add(p, after, act): p.locator(f'[data-ins="{after}"]').click(); p.wait_for_selector('#dlg[open]'); fill(p, act=act); assert do(p, 'save'), p.inner_text('#derr')
        add(a, light, '새 B'); kb = keys(a)[i + 1]; add(a, light, '새 A'); add(a, kb, '새 C'); add(a, '', '맨 앞')
        acts = a.evaluate("[...document.querySelectorAll('.row .act')].map(r=>r.innerText)"); at = next(j for j, x in enumerate(acts) if '새 A' in x)
        check('새 큐 순서', '맨 앞' in acts[0] and '새 B' in acts[at + 1] and '새 C' in acts[at + 2] and at == i + 2 and len(acts) == N + 4)
        # 다른 사람에게 보임 + 보던 자리 유지
        z.locator(f'.row[data-key="{K[i + 1]}"]').click(); pos = z.evaluate("document.querySelector('.row.cur').dataset.key"); opened(z)
        check('다른 사람에게도 보임', len(texts(z)) == N + 4 and '암전 (천천히)' in ' '.join(texts(z))); check('큐가 늘어도 보던 자리 유지', z.evaluate("document.querySelector('.row.cur').dataset.key") == pos)
        # 같이 고칠 때
        z.click('#editBtn'); edit(z, light); edit(a, light); fill(a, note='5초로'); do(a, 'save'); fill(z, note='나래 메모')
        ok = do(z, 'save'); e = z.inner_text('#derr'); check('먼저 고친 사람 알려줌', not ok and '가영' in e and '5초로' in e, e[:60]); check('한 번 더 누르면 저장', do(z, 'save') and '나래 메모' in ' '.join(texts(z)))
        # 진행 모드에서는 저절로 안 바뀜
        z.locator(f'.row[data-key="{light}"]').click(); z.click('#runBtn'); check('진행 모드에 메모', '나래 메모' in z.inner_text('#rNote')); before = z.inner_text('#rPos')
        a.evaluate('location.reload()'); a.wait_for_selector('.row'); a.wait_for_timeout(1200); a.click('#editBtn'); add(a, '', '맨 앞 둘째')
        z.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); z.wait_for_timeout(1000)
        check('진행 중엔 알림만', z.is_visible('#rNew') and z.inner_text('#rPos') == before); z.screenshot(path=f'/tmp/{show}_runedit.png'); z.click('#rNew'); check('누르면 반영, 큐는 그대로', z.inner_text('#rPos') != before and '나래 메모' in z.inner_text('#rNote'))
        z.click('#rEdit'); z.wait_for_selector('#dlg[open]'); p0 = z.inner_text('#rPos'); z.click('#dlg [name=note]'); z.keyboard.type(' p 1'); check('메모 칸의 스페이스·P가 큐를 넘기지 않음', z.inner_text('#rPos') == p0); do(z, 'close'); z.click('#rClose')
        # 음원
        opened(a); a.click('#editBtn'); edit(a, light); v = a.evaluate("document.querySelector('#dlg [name=track]').options[1].value"); a.select_option('#dlg [name=track]', v); do(a, 'save'); a.locator(f'.row[data-key="{light}"]').click(); a.click('#runBtn'); a.wait_for_timeout(300)
        check('정한 음원이 진행 모드에', not a.is_disabled('#plGo') and a.locator('#plChips button[aria-pressed=true]').count() == 1); a.click('#rClose')
        # 숨기기 · 되돌리기
        song = next(k for k in K if k.startswith('song|')); n = len(texts(a)); edit(a, song); do(a, 'hide'); check('숨기기', len(texts(a)) == n - 1 and '숨긴 큐 1개' in a.inner_text('#edInfo')); a.locator('[data-show]').click(); a.wait_for_timeout(900); check('다시 보이기', keys(a).count(song) == 1 and '고침' not in a.inner_text(f'.row[data-key="{song}"]'))
        edit(a, light); do(a, 'reset'); check('원래대로', texts(a)[keys(a).index(light)].split('\n')[1:] == orig[i].split('\n')[1:])
        first = keys(a)[0]; edit(a, first); do(a, 'del'); check('새 큐 지우기', first not in keys(a))
        # 대본이 바뀌어 자리를 잃은 수정
        a.evaluate("""async()=>{for(const [id,d] of [['cues:x1',{type:'수정',key:'act|없는장면|없는지문|1',title:'없는 지문',scene:'옛 장면',note:'잃은 메모',at:'1'}],['cues:x2',{type:'추가',after:'act|없는장면|없는지문|1',scene:document.querySelector('.scene').textContent,act:'자리 잃은 큐',kind:'조명',at:'1'}]]) await HubLib.gasPost({action:'save',section:'cues',id,data:d})}"""); opened(a)
        check('자리 잃은 수정도 보여줌', '잃은 메모' in a.inner_text('#edInfo') and any('자리 잃은 큐' in x and '위치 확인' in x for x in texts(a))); a.locator('[data-lost]').click(); a.wait_for_timeout(900); check('자리 잃은 수정 지우기', '잃은 메모' not in a.inner_text('#edInfo'))
        # 받아두기 → 오프라인
        z.goto(BASE + 'offline.html'); z.wait_for_selector('#go:not([disabled])'); z.wait_for_timeout(800); z.click('#go'); z.wait_for_selector('#head.ok', timeout=60000)
        a.click('#editBtn'); add(a, light, '받은 뒤 추가'); z.reload(); z.wait_for_timeout(2500); check('큐가 바뀌면 다시 받으라고 알림', '새로 고친 큐' in z.inner_text('#news'), z.inner_text('#head')); z.click('#go'); z.wait_for_selector('#head.ok', timeout=60000)
        full = texts(a); cb.set_offline(True); opened(z); check('오프라인에서도 고친 큐', texts(z) == full, f'{len(texts(z))}/{len(full)}'); z.click('#editBtn'); msgs.clear(); z.locator('[data-ed]').first.click(); z.wait_for_timeout(300); check('오프라인 고치기는 안내', any('인터넷' in m for m in msgs))
        # 허브 안에서 · 변경 기록 · 전체 목록에 안 섞임
        a.goto(BASE + '#cues'); f = a.frame_locator('iframe[data-sec=cues]'); f.locator('.row').first.wait_for(); a.wait_for_timeout(1500); f.locator('#editBtn').click(); f.locator('[data-ed]').nth(6).click(); a.wait_for_timeout(500)
        box = f.locator('#dlg').bounding_box(); check('허브 안에서 창이 화면 안에', box and box['y'] >= 0 and box['y'] + box['height'] <= 844, box); a.screenshot(path=f'/tmp/{show}_hubdlg.png')
        r = a.evaluate("(async()=>{const u=HUB_CONFIG.scriptUrl,j=async q=>(await fetch(u+q)).json();return [(await j('')).items.filter(i=>i.section==='cues').length,(await j('?action=changelog')).log.filter(x=>x.section==='cues').length,(await j('?action=trash')).trash.filter(x=>x.section==='cues').length]})()"); check('목록에 안 섞이고 기록·휴지통에는 남음', r[0] == 0 and r[1] > 5 and r[2] > 0, r)
        # Apps Script가 예전 버전
        cc = b.new_context(); cc.route('**/*', lambda r: r.fulfill(json={'items': [], 'authed': True}) if 'action=cues' in r.request.url else (r.continue_() if r.request.url.startswith(BASE) else r.abort())); p = cc.new_page(); p.on('pageerror', lambda e: errs.append(str(e)[:200])); p.on('dialog', lambda x: (msgs.append(x.message), x.accept())); opened(p); msgs.clear(); p.click('#editBtn'); p.locator('[data-ed]').first.click(); p.wait_for_timeout(300)
        check('업데이트 전에도 큐시트는 그대로, 고치기만 안내', texts(p) and len(texts(p)) == N and any('Apps Script' in m for m in msgs))
        check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
    finally: srv.kill(); b.close()

with sync_playwright() as pw:
    for s in (sys.argv[1:] or ['kinkyboots', 'someday']): run(pw, s)
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
