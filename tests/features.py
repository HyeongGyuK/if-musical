"""이어듣기 · 큐시트 MR 재생 · 모두 받아두기(오프라인) · 내 등장 큐를 진짜 브라우저로 확인해요.

가짜 음원(짧은 소리)을 스스로 만들고, 가짜 Apps Script 서버도 스스로 켜고 꺼요:
    node tools/build.js
    python3 tests/features.py            # 두 공연 모두
"""
import math, os, struct, subprocess, sys, tempfile, time, wave
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'http://localhost:8765/'
SEC = 1.0
fails = []

def check(name, ok, info=''):
    print('  ' + ('✅' if ok else '❌'), name, info)
    if not ok: fails.append(name)

def beep(path, hz):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        w.writeframes(b''.join(struct.pack('<h', int(3000 * math.sin(6.283 * hz * i / 8000))) for i in range(int(8000 * SEC))))

TRACKS = {
    'kinkyboots': {'MR': ['1-1. a.wav', '1-2. b.wav', '4. Land.wav', '4-1. piece.wav', '12. Corner.wav'], 'AR': ['1. a.wav', '5. s.wav', '16. r.wav']},
    'someday': {'MR': ['M1.스물이 되면_MR.wav', 'M3.동물처럼_MR.wav', 'M9.보드카 지해연수_MR.wav', 'M9.보드카 지해이암_MR.wav', 'Time BGM(임신).wav', '핸드폰 진동.wav'], 'AR': ['스물이 되면_AR.wav', '커튼콜_AR.wav']},
}
WANT = {   # 이어듣기 순서 (넘버)
    'kinkyboots': {'mr': [1, 1, 4, 12], 'ar': [1, 5, 16], 'mr2': [12], 'song': 'M04', 'offline': 5, 'role': '롤라'},
    'someday': {'mr': [1, 3, 9, 9], 'ar': [1, 16], 'mr2': [9, 9], 'song': 'M3.', 'offline': 6, 'role': '연수'},
}
HOOK = """(()=>{window.__log=[];const o=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.__a=this;return o.call(this)};})()"""

def run(pw, show):
    print('==', show); W = WANT[show]
    tmp = tempfile.mkdtemp()
    for k, names in TRACKS[show].items():
        os.makedirs(f'{tmp}/{k}')
        for i, n in enumerate(names): beep(f'{tmp}/{k}/{n}', 300 + 60 * i)
    env = {**os.environ, 'TRACKS': tmp, 'SEED': 'someday' if show == 'someday' else ''}
    srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/{show}', f'{ROOT}/tests/sample-data.json'], env=env, stdout=subprocess.DEVNULL)
    time.sleep(1.5)
    b = pw.chromium.launch(args=['--autoplay-policy=user-gesture-required'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}); ctx.add_init_script(HOOK)
    ctx.route(lambda u: not u.startswith(BASE), lambda r: r.abort())
    errs = []; ctx.on('page', lambda p: p.on('pageerror', lambda e: errs.append(str(e)[:200])))
    try:
        pg = ctx.new_page()
        # ── 이어듣기 ──
        pg.goto(BASE + 'music.html'); pg.wait_for_function("document.getElementById('qMr').textContent.includes('(')", timeout=15000)
        def listen(btn):
            pg.click(btn); seen = []; last = None; end = time.time() + 25
            while time.time() < end:
                t = pg.inner_text('#qInfo').split(' ·')[0]; n = pg.inner_text('#miniT') if pg.is_visible('#mini') else ''
                if t and t != last: seen.append(int(''.join(c for c in n.split(' ')[0] if c.isdigit()) or 0)); last = t
                if seen and not t: break
                time.sleep(0.05)
            return seen
        got = listen('#qMr'); check('MR 처음부터 끝까지', got == W['mr'], got)
        got = listen('#qAr'); check('AR 처음부터 끝까지', got == W['ar'], got)
        pg.click('#actSeg button[data-act="2"]'); got = listen('#qMr'); check('2막만 이어듣기', got == W['mr2'], got)
        pg.click('#actSeg button[data-act="0"]'); pg.click('#qMr'); pg.wait_for_timeout(300); pg.click('#qNext'); pg.wait_for_timeout(300)
        check('다음 곡 버튼', pg.inner_text('#qInfo').startswith('2 /'), pg.inner_text('#qInfo'))
        pg.click('#qLoop'); pg.click('#qNext'); pg.click('#qNext'); pg.wait_for_timeout(200); pg.wait_for_timeout(int(SEC * 1000) + 500)
        check('전체 반복', pg.inner_text('#qInfo').startswith('1 /'), pg.inner_text('#qInfo'))
        big = pg.evaluate("(async()=>{const t0=Date.now();try{await HubLib.files.blob({id:'zz',name:'z.wav',size:160e6});return 'x'}catch(e){return e.message+(Date.now()-t0<1500?'':' 느림')}})()")
        check('너무 큰 파일은 바로 안내', '너무 커요' in big and '느림' not in big, big)
        pg.click('#qLoop'); pg.click('#miniX'); check('닫으면 이어듣기 끝', pg.inner_text('#qInfo') == '' and pg.evaluate('__a.paused'))
        if show == 'someday':
            pg.click('#qPickBtn'); pg.click('#qPick label:has-text("이암")'); pg.reload()
            pg.wait_for_function("document.getElementById('qMr').textContent.includes('(')", timeout=15000)
            got = listen('#qMr'); check('버전 고르기 (새로고침 뒤에도)', got == [1, 3, 9], f"{got} {pg.inner_text('#qPickBtn')}")
            pg.click('#qPickBtn'); pg.screenshot(path='/tmp/pick.png')
        pg.close()

        # ── 모두 받아두기 → 오프라인 ──
        ctx2 = b.new_context(viewport={'width': 390, 'height': 844}); ctx2.add_init_script(HOOK)
        ctx2.route(lambda u: not u.startswith(BASE), lambda r: r.abort())
        ctx2.on('page', lambda p: p.on('pageerror', lambda e: errs.append(str(e)[:200])))
        pg = ctx2.new_page(); pg.goto(BASE + '#offline'); fr = pg.frame_locator('iframe[data-sec=offline]')
        fr.locator('#go:not([disabled])').wait_for(timeout=15000); pg.wait_for_timeout(1500)
        check('받기 전에는 준비 안 됨', '준비 끝' not in fr.locator('#head').inner_text(), fr.locator('#go').inner_text())
        fr.locator('#go').click(); fr.locator('#head.ok').wait_for(timeout=60000)
        check('모두 받기', f"{W['offline']} / {W['offline']}" in fr.locator('#items').inner_text(), fr.locator('#err').inner_text())
        pg.screenshot(path=f'/tmp/{show}_offline.png')
        pg.close(); srv.terminate(); srv.wait(); ctx2.set_offline(True)   # 서버까지 꺼서 정말 인터넷이 없는 상태로
        pg = ctx2.new_page(); pg.goto(BASE + '#cues'); fr = pg.frame_locator('iframe[data-sec=cues]')
        fr.locator('.row').first.wait_for(timeout=20000); check('오프라인: 큐시트', fr.locator('.row').count() > 5)
        fr.locator('.row.song', has_text=W['song']).first.click(); fr.locator('#runBtn').click(); pg.wait_for_timeout(1200)
        check('오프라인: 받아둔 MR 표시', '받아둔 곡' in fr.locator('#plSt').inner_text(), fr.locator('#plSt').inner_text())
        pg.screenshot(path=f'/tmp/{show}_run.png')
        fr.locator('#plGo').click(); pg.wait_for_timeout(350); f = next(x for x in pg.frames if 'cuesheet' in x.url)
        check('오프라인: MR 재생', f.evaluate('!__a.paused && __a.currentTime > 0'), fr.locator('#plSt').inner_text())
        n0 = fr.locator('#rPos').inner_text(); fr.locator('#rNextBtn').click()
        check('다음 큐로 넘겨도 계속 재생', f.evaluate('!__a.paused') and fr.locator('#rPos').inner_text() != n0)
        fr.locator('#plStop').click(); check('정지', f.evaluate('__a.paused'))
        pg.goto(BASE + 'music.html'); pg.wait_for_function("document.getElementById('qMr').textContent.includes('(')", timeout=15000)
        pg.click('#qMr'); pg.wait_for_timeout(400); check('오프라인: 이어듣기', pg.evaluate('!__a.paused')); pg.click('#miniX')
        for u, sel in [('mycue.html?r=' + W['role'], '.row'), ('#staging', 'iframe[data-sec=staging]')]:
            pg.goto('about:blank'); pg.goto(BASE + u); pg.locator(sel).first.wait_for(timeout=20000)
        ok = pg.frame_locator('iframe[data-sec=staging]').locator('#searchInput').count() == 1 or pg.wait_for_timeout(3000) or pg.frame_locator('iframe[data-sec=staging]').locator('#searchInput').count() == 1
        check('오프라인: 내 등장 큐·정리본', ok)
        # ── 내 등장 큐 ──
        pg.goto(BASE + 'mycue.html?r=' + W['role']); pg.locator('.row').first.wait_for()
        c = {k: pg.locator('.row.' + k).count() for k in ['in', 'out', 'talk', 'song']}
        check('내 등장 큐 종류별', all(c.values()), c); pg.screenshot(path=f'/tmp/{show}_mycue.png')
        check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
    finally:
        srv.kill(); b.close()

with sync_playwright() as pw:
    for s in (sys.argv[1:] or ['kinkyboots', 'someday']): run(pw, s)
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
