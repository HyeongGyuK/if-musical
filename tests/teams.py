"""팀별 MR 자동 선택 · 연습 구간 저장 · 무대전환표 내 것만 보기 확인.

    node tools/build.js
    python3 tests/teams.py        # 킹키부츠 (서버를 스스로 켜고 꺼요, 8765가 비어 있어야 함)
"""
import json, os, subprocess, sys, tempfile, time, urllib.request, wave
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'http://localhost:8765/'
fails = []
def check(name, ok, info=''):
    print('  ' + ('✅' if ok else '❌'), name, info)
    if not ok: fails.append(name)
def get(q=''): return json.load(urllib.request.urlopen(BASE + 'api' + q))
def post(d): return json.load(urllib.request.urlopen(urllib.request.Request(BASE + 'api', json.dumps(d).encode())))
NEW = ['5. 공연본 07 Sol.wav', '6. 공연본 08 Step One (가온).wav', '6. 공연본 08 Step One (나래, 다솜).wav', '14. 공연본 19 Soul (-1, 나래).wav', '14. 공연본 19 Soul.wav', '15. 공연본 20 Hold (-1).wav', '15. 공연본 20 Hold (-2).wav', '15. 공연본 20 Hold.wav']
with sync_playwright() as pw:
    tmp = tempfile.mkdtemp()
    for d, L in (('공연본 MR', NEW), ('AR', ['5. sol.wav'])):
        os.makedirs(f'{tmp}/{d}')
        for i, n in enumerate(L):
            with wave.open(f'{tmp}/{d}/{n}', 'wb') as w: w.setnchannels(1); w.setsampwidth(1); w.setframerate(8000); w.writeframes(bytes([128]) * (100000 + 9000 * i))
    srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/kinkyboots', f'{ROOT}/tests/sample-data.json'], env={**os.environ, 'TRACKS': tmp}, stdout=subprocess.DEVNULL)
    time.sleep(1.5); b = pw.chromium.launch(); errs = []
    try:
        for i in get()['items']:
            if i['section'] == 'cast': post({'action': 'delete', 'section': 'cast', 'id': i['id'], 'who': '시험'})
        for d in (dict(no='1', role='찰리', a='김가온', b='이나래', c='박다솜'), dict(no='2', role='롤라아빠', a='찰리 더블(이나래)', b='찰리 더블(박다솜)', c='찰리 더블(김가온)')): post({'action': 'save', 'section': 'cast', 'data': d, 'who': '시험'})
        ctx = b.new_context(viewport={'width': 390, 'height': 844}); ctx.route(lambda u: not u.startswith(BASE) and not u.startswith('blob:'), lambda r: r.abort())
        def page(url, c=ctx): p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e)[:200])); p.goto(BASE + url); p.wait_for_timeout(2500); return p
        ver = lambda p: p.evaluate("['8-0','19-0','20-0'].map(k=>{const v=HubLib.files.ver(k);return v.f.title+(v.sure?'':' ?')})")
        p = page('music.html')
        check('팀 안 정함: 확실하지 않음', all(x.endswith('?') for x in ver(p)), ver(p))
        for t, want in (('A', ['Step One (가온)', 'Soul']), ('B', ['Step One (나래, 다솜)', 'Soul (-1, 나래)']), ('C', ['Step One (나래, 다솜)', 'Soul'])):
            p.click(f'[data-team="{t}"]'); v = ver(p); check(f'{t}팀 자동 선택', v[:2] == want and v[2].endswith('?'), v)
        check('모르는 곡 안내', 'Hold' in p.inner_text('#teamRow'), p.inner_text('#teamRow')[-60:])
        p.click('#verBtn'); p.select_option('#clipDlg select[data-k="20-0"][data-t="C"]', label='Hold (-2)'); p.select_option('#clipDlg select[data-k="19-0"][data-t="C"]', label='Soul (-1, 나래)'); p.screenshot(path='/tmp/ver.png'); p.fill('#clipDlg [name=w]', '시험'); p.click('#clipDlg [data-do=ok]'); p.wait_for_timeout(1200)
        check('허브에서 정하기 (이름보다 먼저)', ver(p) == ['Step One (나래, 다솜)', 'Soul (-1, 나래)', 'Hold (-2)'] and '✅' in p.inner_text('#teamRow'), ver(p)); R = [i for i in get()['items'] if i['section'] == 'clips']; check('시트에 두 줄', len(R) == 2, [i['id'] for i in R])
        cx = b.new_context(); cx.route(lambda u: not u.startswith(BASE) and not u.startswith('blob:'), lambda r: r.abort()); o = page('cuesheet.html', cx); o.click('[data-team="C"]'); check('다른 기기 큐시트에도 적용', ver(o)[1:] == ['Soul (-1, 나래)', 'Hold (-2)'], ver(o)); cx.close()
        p.click('#verBtn'); check('다시 열면 정한 값', p.locator('#clipDlg select[data-k="20-0"][data-t="C"] option:checked').inner_text() == 'Hold (-2)'); p.select_option('#clipDlg select[data-k="19-0"][data-t="C"]', ''); p.click('#clipDlg [data-do=ok]'); p.wait_for_timeout(1000); check('자동으로 되돌리기', ver(p)[1] == 'Soul', ver(p))
        p.click('#showSet summary'); p.click('[data-team="A"]'); check('다른 팀에는 안 섞임', ver(p)[2].endswith('?')); p.screenshot(path='/tmp/team.png')
        c = page('cuesheet.html'); check('큐시트도 같은 팀', c.get_attribute('[data-team="A"]', 'aria-pressed') == 'true')
        c.click('#runBtn'); key = lambda n: c.evaluate("n=>+document.querySelector(`.row[data-key='song|${n}|1']`).dataset.no", n)
        sel = lambda: c.locator('#plChips [aria-pressed=true]').inner_text()
        def go(n):
            c.click('#rClose'); c.locator(f".row[data-key='song|{n}|1']").click(); c.click('#runBtn'); c.wait_for_timeout(200)
        go(6); check('큐시트 A팀 Step One', '(가온)' in sel(), sel())
        c.click('#rTeam'); check('진행 모드에서 팀 바꾸기', 'B팀' in c.inner_text('#rTeam') and '나래' in sel(), sel())
        c.locator('#plChips button', has_text='(가온)').click(); check('잠깐 바꿔 고르기', '(가온)' in sel()); go(14); check('B팀 Soul', '나래' in sel(), sel()); go(6); check('다시 오면 팀 버전으로', '나래' in sel(), sel())
        go(15); check('모르는 버전 경고', '아직 안 정했어요' in c.inner_text('#plSt'), c.inner_text('#plSt')); c.screenshot(path='/tmp/team_c.png')
        c.locator('#plChips button', has_text='(-1)').click(); check('큐시트에서 골라도 기억', '아직 안 정했어요' not in c.inner_text('#plSt') and ver(c)[2] == 'Hold (-1)', ver(c)[2])
        c.evaluate("localStorage.setItem('lp-mTeam',JSON.stringify({t:'B',on:'2026-1-2'}))"); c.reload(); c.wait_for_timeout(2500); check('지난번에 고른 팀 경고', '1/2에 고른 팀' in c.inner_text('#teamBar')); c.click('[data-team="B"]'); check('확인하면 경고 사라짐', '고른 팀이에요' not in c.inner_text('#teamBar'))
        # 연습 구간 저장
        seek = lambda s: (p.evaluate("s=>{const x=document.getElementById('sSeek');x.value=s/(+document.getElementById('sEnd').textContent.split(':')[1]||1)*1000;x.dispatchEvent(new Event('input'));x.dispatchEvent(new Event('change'))}", s), p.wait_for_timeout(200))
        p.locator('.srow', has_text='Sol').first.locator('[data-play]').click(); p.wait_for_timeout(900); seek(3); p.click('#secA'); seek(6); p.click('#secB'); p.click('#clipSave'); p.fill('#clipDlg [name=t]', '2절 <후렴>'); p.click('#clipDlg [data-do=ok]'); p.wait_for_timeout(900)
        S = [i for i in get()['items'] if i['section'] == 'clips' and not i['data'].get('type')]; check('구간이 시트에 저장', len(S) == 1 and S[0]['data']['title'] == '2절 <후렴>', S and S[0]['data']); check('버튼으로 보임', '2절 <후렴>' in p.inner_text('#clipRow')); p.screenshot(path='/tmp/clip.png')
        c2 = b.new_context(viewport={'width': 390, 'height': 844}); c2.route(lambda u: not u.startswith(BASE) and not u.startswith('blob:'), lambda r: r.abort()); q = page('music.html', c2); q.click('#showSet summary'); q.locator('.srow', has_text='Sol').first.locator('[data-play]').click(); q.wait_for_timeout(900); q.click('[data-clip]'); q.wait_for_timeout(300)
        check('다른 사람도 눌러서 반복', '0:03' in q.inner_text('#secA') and '0:06' in q.inner_text('#secB') and '이름·삭제' in q.inner_text('#clipSave'), q.inner_text('#secA') + q.inner_text('#secB'))
        q.click('#clipSave'); q.fill('#clipDlg [name=w]', '나'); q.click('#clipDlg [data-do=del]'); q.wait_for_timeout(900); check('지우기', not [i for i in get()['items'] if i['section'] == 'clips' and not i['data'].get('type')] and not q.is_visible('#clipRow'))
        # 무대전환표
        for r in (dict(no='1', act='1막', title='#01. 공장', props='신발\n물건 · 주문서\n돈 휴대폰\n건배 잔', **{'in': '[시작]\n조2 - 신발\n(조심)\n민정 - 물건 (돈2에게 전달)\n\n[중간]\n돈, 돈2 - 건배 잔'}, out='신발 - 조2, 민정\n잔 - ???', note='- 돈이 먼저 나가기\n- 돈2 대기'), dict(no='2', act='1막', title='#02. 방', props='의자', **{'in': '조지아 → 롤라 - 의자'})): post({'action': 'save', 'section': 'shift', 'data': r, 'who': '시험'})
        s = page('#shift'); names = s.locator('#shWho option').all_inner_texts(); check('이름 목록', set(names[1:]) == {'조2', '민정', '돈', '돈2', '조지아', '롤라'}, names)
        def who(n): s.select_option('#shWho', n); return [' / '.join(x.split('\n')) for x in s.locator('.shift tbody tr:not(.act) td[data-l]:not([data-l=소품])').all_inner_texts()]
        check('조2 것만', who('조2') == ['[시작] / 조2 - 신발 / (조심)', '신발 - 조2, 민정', '-'], who('조2')); check('돈2 것만', who('돈2') == ['[시작] / 민정 - 물건 (돈2에게 전달) /  / [중간] / 돈, 돈2 - 건배 잔', '-', '- 돈2 대기'], who('돈2')); check('돈 것만 (돈2와 안 섞임)', who('돈') == ['[중간] / 돈, 돈2 - 건배 잔', '-', '- 돈이 먼저 나가기'], who('돈')); check('건네받는 사람도', len(who('롤라')) == 3); s.screenshot(path='/tmp/who.png')
        check('고친 뒤 원본 그대로', any(i['data'].get('out', '').startswith('신발 - 조2') for i in get()['items'] if i['section'] == 'shift')); check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
    finally: b.close(); srv.kill(); srv.wait()
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
