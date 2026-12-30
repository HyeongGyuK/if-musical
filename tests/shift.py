"""무대전환표 확인: 추가·편집·순서·막 구분, ??? 모아 보기, 노션용 화면(?view=shift), Apps Script가 예전 버전일 때.

    node tools/build.js
    python3 tests/shift.py          # 두 공연 모두 (서버를 스스로 켜고 꺼요, 8765가 비어 있어야 함)
"""
import json, os, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'http://localhost:8765/'
fails = []
def check(name, ok, info=''):
    print('  ' + ('✅' if ok else '❌'), name, info)
    if not ok: fails.append(name)
ROWS = [dict(no='10', act='2막', title='#10. 공장', props='간판', out='간판 - ???'),
        dict(no='2', act='1막', title='#02. 대기실\n(노래)', props='행거\n부츠', note='- <i>그대로</i>', **{'in': '[시작]\n행거 - 조2'}),
        dict(no='1', act='1막', title='#01. 공장', props='잔', **{'in': '돈 - 잔'})]
def post(d): return json.load(urllib.request.urlopen(urllib.request.Request(BASE + 'api', json.dumps(d).encode())))

with sync_playwright() as pw:
    for show in ('kinkyboots', 'someday'):
        print('==', show)
        srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/{show}', f'{ROOT}/tests/sample-data.json'], env={**os.environ, 'SEED': 'someday' if show == 'someday' else ''}, stdout=subprocess.DEVNULL)
        time.sleep(1.5); b = pw.chromium.launch(); errs = []
        def page(w, url):
            p = b.new_context(viewport={'width': w, 'height': 900}).new_page(); p.route(lambda u: not u.startswith(BASE), lambda r: r.abort()); p.on('pageerror', lambda e: errs.append(str(e)[:200])); p.goto(BASE + url); p.wait_for_timeout(2000); return p
        try:
            p = page(1100, '#shift'); check('빈 표 안내', '아직 내용이 없어요' in p.locator('#page').inner_text())
            for r in ROWS: assert post({'action': 'save', 'section': 'shift', 'data': r, 'who': '시험'}).get('ok')
            p.reload(); p.wait_for_timeout(2000)
            check('순서·막 구분', [x.split('\n')[0] for x in p.locator('table.shift tbody tr td:first-child').all_inner_texts()] == ['1막', '#01. 공장', '#02. 대기실', '2막', '#10. 공장'])
            check('굵게·빨갛게·글자 그대로', p.locator('.shift td b', has_text='[시작]').count() == 1 and p.locator('.shift .ask').count() == 1 and p.locator('.shift i').count() == 0)
            p.screenshot(path=f'/tmp/{show}_shift.png')
            p.click('[data-act=shAsk]'); check('확인할 장면만', p.locator('.shift .sc').count() == 1); p.click('[data-act=shAsk]')
            p.locator('.shift [data-act=edit]').first.click()
            if p.locator('[name=__who]').count(): p.fill('[name=__who]', '시험')
            p.fill('#dlg [name=out]', '[퇴장시]\n돈 - 잔'); p.click('#dlg button[value=ok]'); p.wait_for_timeout(1500)
            check('편집 저장', '돈 - 잔' in p.locator('.shift tbody tr').nth(1).locator('td').nth(3).inner_text())
            m = page(390, '#shift'); check('휴대폰 폭에 맞음', m.evaluate('document.documentElement.scrollWidth <= innerWidth')); m.screenshot(path=f'/tmp/{show}_shift_m.png')
            n = page(700, '?view=shift'); check('노션용: 표만, 편집 없음', n.locator('.shift .sc').count() == 3 and not n.locator('header').is_visible() and not n.locator('#tabs').is_visible() and n.locator('[data-act=edit]').count() == 0)
            check('노션용: 허브로 가는 링크', n.locator('.teams a').get_attribute('href') == BASE + '#shift'); n.screenshot(path=f'/tmp/{show}_shift_n.png')
            check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
        finally: b.close(); srv.kill(); srv.wait()
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
