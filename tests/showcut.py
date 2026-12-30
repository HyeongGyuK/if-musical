"""공연본 MR 확인: 공연 순서대로 이어듣기(전환 음악 포함), 버전 고르기, 예전 MR과 같은 파일 합치기, 큐시트 기본 음원, 대사 연습은 전체 MR 그대로, 노션용 화면.

    node tools/build.js
    python3 tests/showcut.py        # 킹키부츠 (서버를 스스로 켜고 꺼요, 8765가 비어 있어야 함)
"""
import os, subprocess, sys, tempfile, time, wave
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'http://localhost:8765/'
fails = []
def check(name, ok, info=''):
    print('  ' + ('✅' if ok else '❌'), name, info)
    if not ok: fails.append(name)
OLD = {'1. Price.wav': 9000, '6. Step One.wav': 1010, '8. wrong guys (전체).wav': 920, '12. corner.wav': 5000}   # 이름: 크기
NEW = {'1. 공연본 01-1 Theme.wav': 1001, '1. 공연본 01-2 Price 2.wav': 1002, '0. 공연본 03 Reprise.wav': 1003, '4. 공연본 05 Lola.wav': 1004, '6. 공연본 08 Step One (가).wav': 1015, '6. 공연본 08 Step One (나).wav': 3000,
       '0. 공연본 10 전환.wav': 1012, '0. 공연본 14 Overture.wav': 1013, '12. 공연본 16 Corner.wav': 1014}
with sync_playwright() as pw:
    tmp = tempfile.mkdtemp()
    for d, L in (('킹키mr', OLD), ('공연본 MR', NEW), ('AR', {'1. price.wav': 700})):
        os.makedirs(f'{tmp}/{d}')
        for n, size in L.items():
            with wave.open(f'{tmp}/{d}/{n}', 'wb') as w: w.setnchannels(1); w.setsampwidth(1); w.setframerate(8000); w.writeframes(bytes([128]) * size * 5)
    srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/kinkyboots', f'{ROOT}/tests/sample-data.json'], env={**os.environ, 'TRACKS': tmp}, stdout=subprocess.DEVNULL)
    time.sleep(1.5); b = pw.chromium.launch(); errs = []
    def page(url, w=420):
        p = b.new_context(viewport={'width': w, 'height': 900}).new_page(); p.route(lambda u: not u.startswith(BASE) and not u.startswith('blob:'), lambda r: r.abort()); p.on('pageerror', lambda e: errs.append(str(e)[:200])); p.goto(BASE + url); p.wait_for_timeout(2500); return p
    try:
        p = page('music.html')
        check('이어듣기 수 (버전은 하나만)', '(8)' in p.inner_text('#qMr'), p.inner_text('#qMr')); check('AR은 그대로', '(1)' in p.inner_text('#qAr'))
        p.click('#showSet summary'); rows = p.locator('.srow .no').all_inner_texts()
        check('공연 순서', rows == ['1-1', '1-2', '3', '5', '8', '8', '10', '14', '16'], rows)
        p.click('#qMr'); p.wait_for_function("document.getElementById('qInfo').textContent"); seen = []; end = time.time() + 25
        while time.time() < end:
            t = p.inner_text('#miniT') if p.is_visible('#mini') else ''
            if t and (not seen or seen[-1] != t): seen.append(t)
            if seen and not p.inner_text('#qInfo'): break
            time.sleep(.04)
        check('끝까지 순서대로', [s.split(' ', 1)[-1] if s.startswith('M') else s for s in seen] == ['Theme', 'Price 2', 'Reprise', 'Lola', 'Step One (가)', '전환', 'Overture', 'Corner'], seen)
        check('버튼 이름', '공연본 MR 전체' in p.inner_text('#qMr') and '기존 MR 전체 이어듣기 (4)' in p.inner_text('#qOld'), p.inner_text('#qOld'))
        p.click('#qOld'); p.wait_for_function("document.getElementById('qInfo').textContent"); old = []; end = time.time() + 30
        while time.time() < end:
            t = p.inner_text('#miniT') if p.is_visible('#mini') else ''
            if t and (not old or old[-1] != t): old.append(t)
            if old and not p.inner_text('#qInfo'): break
            time.sleep(.04)
        check('기존 MR만 끝까지 (합쳐진 곡 포함)', [x.split(' ')[0] for x in old] == ['M01', 'M06', 'M08', 'M12'], old)
        p.locator('[data-ver]').nth(1).click(); check('버전 바꾸기', p.evaluate("queueList('mr',0).map(x=>x.f.title)")[4] == 'Step One (나)' if p.evaluate("typeof queueList!=='undefined'") else p.locator('.srow.off .ti').inner_text() == 'Step One (가)')
        p.click('#actSeg [data-act="2"]'); check('2막만', '(2)' in p.inner_text('#qMr'), p.inner_text('#qMr'))
        by = p.evaluate("HubLib.files.by"); check('똑같은 예전 파일은 하나로', len([x for x in [by['6']['mr'], *by['6']['parts']] if x]) == 2 and p.evaluate("(()=>{const f=HubLib.files;return f.show.find(x=>x.title==='Step One (가)').id===f.list.find(x=>x.name==='6. Step One.wav').id})()"))
        check('다른 예전 파일은 남아 있음', any(x['name'].startswith('12. corner') for x in by['12']['parts'])); check('곡의 기본 MR은 공연본', '공연본 16' in by['12']['mr']['name'])
        p.screenshot(path='/tmp/showcut.png')
        n = page('music.html?view=show', 700); check('노션용: 공연본만', n.is_visible('#showList .srow') and not n.is_visible('#list') and not n.is_visible('#q')); n.screenshot(path='/tmp/showcut_n.png')
        c = page('cuesheet.html'); check('큐시트 기본 음원', c.evaluate("HubLib.files.of(12,'mr')[0].name").startswith('12. 공연본'))
        r = b.new_context().new_page(); src = open(f'{ROOT}/_site/kinkyboots/practice.html', encoding='utf8').read(); mark = 'const mb = n =>'; assert src.count(mark) == 1
        r.route('**/practice.html', lambda x: x.fulfill(content_type='text/html; charset=utf-8', body=src.replace(mark, 'window.__music = music; ' + mark)))
        r.goto(BASE + 'practice.html'); r.wait_for_function('window.__music'); by = r.evaluate("(async()=>{const b=await __music.byNum();return [1,4,8,12].map(n=>b[n].mr&&b[n].mr.name)})()")
        check('대사 연습은 전체 MR 그대로 (없으면 공연본)', by == ['1. Price.wav', '4. 공연본 05 Lola.wav', '8. wrong guys (전체).wav', '12. corner.wav'], by)
        check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
    finally: b.close(); srv.kill(); srv.wait()
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
