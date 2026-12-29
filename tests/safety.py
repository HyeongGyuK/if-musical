"""공연 사고 막는 장치 확인: 화면 켜 두기 · 공유본 덮어쓰기 경고 · 받아둔 뒤 바뀐 것 알림 · ❓만 보기.

    node tools/build.js
    python3 tests/safety.py            # 두 공연 모두 (서버를 스스로 켜고 꺼요, 8765가 비어 있어야 함)
"""
import json, os, subprocess, sys, tempfile, time, wave
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'http://localhost:8765/'
fails = []
def check(name, ok, info=''):
    print('  ' + ('✅' if ok else '❌'), name, info)
    if not ok: fails.append(name)

WAKE = """(()=>{window.__wake=0;Object.defineProperty(navigator,'wakeLock',{value:{request:async()=>{window.__wake++;return {release(){window.__rel=(window.__rel||0)+1}}}}});
window.__hide=h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}})()"""

def run(pw, show):
    print('==', show)
    tmp = tempfile.mkdtemp(); os.makedirs(tmp + '/MR')
    for n in (['1. a.wav', '4. b.wav'] if show == 'kinkyboots' else ['M1.스물이 되면_MR.wav', 'M3.동물처럼_MR.wav']):
        with wave.open(f'{tmp}/MR/{n}', 'wb') as w: w.setnchannels(1); w.setsampwidth(1); w.setframerate(4000); w.writeframes(bytes([128]) * 2000)
    d = json.load(open(f'{ROOT}/tests/sample-data.json'))
    H = ['구분 (kind)', '내용 (title)', '배역·담당 (who)', '메모 (note)']
    d['공연당일'] = [H, ['소품', '잔', '', '❓ 개수 확인'], ['소품', '노트', '', ''], ['의상', '코트', '❓', '']]
    data = tmp + '.json'; json.dump(d, open(data, 'w'), ensure_ascii=False)
    srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/{show}', data], env={**os.environ, 'TRACKS': tmp, 'SEED': 'someday' if show == 'someday' else ''}, stdout=subprocess.DEVNULL)
    time.sleep(1.5); b = pw.chromium.launch(); errs = []
    def user():
        c = b.new_context(viewport={'width': 390, 'height': 844}); c.add_init_script(WAKE); c.route(lambda u: not u.startswith(BASE) and not u.startswith('blob:'), lambda r: r.abort())
        p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e)[:200])); p.on('dialog', lambda x: x.accept()); return c, p
    def staging(p):
        p.goto('about:blank'); p.goto(BASE + '#staging'); p.wait_for_function("(()=>{const f=document.querySelector('iframe[data-sec=staging]');return f&&f.contentWindow.appState&&f.contentDocument.readyState==='complete'})()", timeout=30000); p.wait_for_timeout(500)
    def publish(p, who, note=''):
        p.click('[data-act=stgPublish]'); p.wait_for_selector('dialog[open] input[name=who]'); clash = p.locator('.stg-clash').count() and p.inner_text('.stg-clash')
        p.fill('dialog input[name=who]', who); p.fill('dialog input[name=note]', note); return clash
    def submit(p): p.click('dialog button[value=ok]'); p.wait_for_timeout(1500); return p.locator('dialog[open]').count() == 0
    try:
        ca, a = user(); cb, z = user()
        # ── 공유본 덮어쓰기 ──
        staging(a); staging(z)
        c0 = publish(a, '가영', '1장'); check('첫 저장은 경고 없음', not c0 and submit(a))
        c1 = publish(a, '가영', '1장 다시'); check('내가 올린 뒤 또 올려도 경고 없음', not c1 and submit(a))
        c2 = publish(z, '나래'); check('다른 사람이 먼저 올렸으면 경고', bool(c2) and '가영' in c2 and '1장 다시' in c2, str(c2)[:60]); z.screenshot(path=f'/tmp/{show}_clash.png')
        z.click('dialog button[value=cancel]'); staging(z)
        c3 = publish(z, '나래', '2장'); check('새로 연 뒤에는 경고 없음', not c3)
        publish_a = publish(a, '가영', '3장')           # 나래의 창이 떠 있는 사이 가영이 올림
        submit(a); ok = submit(z); check('창을 띄워 둔 사이 올라온 것도 막음', not ok and '가영' in z.inner_text('#err'), z.inner_text('#err'))
        # ── 받아둔 뒤 바뀐 것 ──
        z.goto(BASE + 'offline.html'); z.wait_for_selector('#go:not([disabled])'); z.wait_for_timeout(800); z.click('#go'); z.wait_for_selector('#head.ok', timeout=60000); check('받으면 준비 끝', z.inner_text('#news') == '')
        z.reload(); z.wait_for_timeout(2500); check('다시 열어도 준비 끝', '준비 끝' in z.inner_text('#head'), z.inner_text('#head'))
        staging(a); publish(a, '가영', '엔딩 바꿈'); submit(a)
        z.reload(); z.wait_for_timeout(2500); check('동선이 바뀌면 다시 받으라고 알림', '다시 받아' in z.inner_text('#head') and '엔딩 바꿈' in z.inner_text('#news'), z.inner_text('#news')); z.screenshot(path=f'/tmp/{show}_news.png')
        z.click('#go'); z.wait_for_selector('#head.ok', timeout=60000); check('다시 받으면 준비 끝', True)
        # ── 큐시트 준비 상태 · 화면 켜 두기 ──
        a.goto(BASE + 'cuesheet.html'); a.wait_for_selector('.row'); a.wait_for_timeout(1500); check('안 받은 기기는 경고', '2개를 아직' in a.inner_text('#ready'), a.inner_text('#ready'))
        z.goto(BASE + 'cuesheet.html'); z.wait_for_selector('.row'); z.wait_for_timeout(1500); check('받은 기기는 준비됨', '2/2' in z.inner_text('#ready') and '마지막' in z.inner_text('#ready'), z.inner_text('#ready'))
        z.evaluate('__hide(true);__hide(false)'); check('목록 화면에서는 안 켬', z.evaluate('__wake') == 0)
        z.click('#runBtn'); z.wait_for_timeout(300); check('진행 모드 위쪽 표시', '2/2' in z.inner_text('#rReady')); z.screenshot(path=f'/tmp/{show}_run2.png')
        z.evaluate('__hide(true);__hide(false)'); z.wait_for_timeout(100); check('돌아오면 다시 켬', z.evaluate('__wake') == 2)
        z.click('#rClose'); z.evaluate('__hide(true);__hide(false)'); check('닫으면 안 켬', z.evaluate('__wake') == 2 and z.evaluate('__rel') >= 1)
        # ── ❓ · 공연 모드 ──
        a.goto(BASE + '#showday'); a.wait_for_selector('[data-act=sdAsk]', timeout=15000); n = a.locator('.row.sd').count(); a.click('[data-act=sdAsk]')
        check('❓만 보기', n == 3 and a.locator('.row.sd').count() == 2 and '(2)' in a.inner_text('[data-act=sdAsk]'), a.inner_text('[data-act=sdAsk]')); a.screenshot(path=f'/tmp/{show}_ask.png')
        a.click('[data-act=sdAsk]'); check('다시 전체', a.locator('.row.sd').count() == 3)
        a.evaluate('__wake=0'); a.click('[data-act=showMode]'); a.wait_for_timeout(200); a.evaluate('__hide(true);__hide(false)'); a.wait_for_timeout(100); check('공연 모드도 다시 켬', a.evaluate('__wake') == 2)
        check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
    finally: srv.kill(); b.close()

with sync_playwright() as pw:
    for s in (sys.argv[1:] or ['kinkyboots', 'someday']): run(pw, s)
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
