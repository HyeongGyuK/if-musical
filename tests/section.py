"""구간 선택 확인: 끌어서 옮기기, 구간 반복, 1초씩 다듬기, 풀면 이어듣기 계속, 이어듣기에서 곡 고르기, 상세 화면, AR.

    node tools/build.js
    python3 tests/section.py        # 두 공연 모두 (서버를 스스로 켜고 꺼요, 8765가 비어 있어야 함)
"""
import os, subprocess, sys, tempfile, time, wave
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 'http://localhost:8765/'
fails = []
def check(name, ok, info=''):
    print('  ' + ('✅' if ok else '❌'), name, info)
    if not ok: fails.append(name)
HOOK = "(()=>{const o=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.__a=this;return o.call(this)};})()"
SETS = {'kinkyboots': {'MR': ['1. a.wav', '4. b.wav', '4. 공연본 05 Lola.wav', '0. 공연본 10 전환.wav'], 'AR': ['1. a.wav', '4. b.wav']}, 'someday': {'MR': ['M1.스물이 되면_MR.wav', 'M3.동물처럼_MR.wav'], 'AR': ['스물이 되면_AR.wav', '커튼콜_AR.wav']}}
with sync_playwright() as pw:
    for show, S in SETS.items():
        print('==', show); tmp = tempfile.mkdtemp()
        for d, L in S.items():
            os.makedirs(f'{tmp}/{d}')
            for i, n in enumerate(L):
                with wave.open(f'{tmp}/{d}/{n}', 'wb') as w: w.setnchannels(1); w.setsampwidth(1); w.setframerate(8000); w.writeframes(bytes([128]) * 8000 * (12 + 2 * i))
        srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/{show}', f'{ROOT}/tests/sample-data.json'], env={**os.environ, 'TRACKS': tmp, 'SEED': 'someday' if show == 'someday' else ''}, stdout=subprocess.DEVNULL)
        time.sleep(1.5); b = pw.chromium.launch(); errs = []
        c = b.new_context(viewport={'width': 390, 'height': 844}); c.add_init_script(HOOK); c.route(lambda u: not u.startswith(BASE) and not u.startswith('blob:'), lambda r: r.abort())
        p = c.new_page(); p.on('pageerror', lambda e: errs.append(str(e)[:200]))
        T = lambda: p.evaluate('__a.currentTime'); seek = lambda s: (p.evaluate("s=>{const x=document.getElementById('sSeek');x.value=s/__a.duration*1000;x.dispatchEvent(new Event('input'));x.dispatchEvent(new Event('change'))}", s), p.wait_for_timeout(150))
        info = lambda: p.inner_text('#qInfo').split(' ·')[0]
        try:
            p.goto(BASE + 'music.html'); p.wait_for_function("document.getElementById('qAr').textContent.includes('(')"); p.wait_for_timeout(800)
            for btn in ['#qMr', '#qAr'] + (['#qOld'] if show == 'kinkyboots' else []):
                p.click(btn); p.wait_for_timeout(900); seek(4); check(f'{btn} 끌어서 옮기기', 4 <= T() < 5, round(T(), 2))
                p.click('#secA'); seek(6.5); p.click('#secB'); p.wait_for_timeout(150); check(f'{btn} 끝을 찍으면 시작으로', 3.9 <= T() < 4.8, round(T(), 2))
                seen = []
                for _ in range(32): seen.append(T()); p.wait_for_timeout(100)
                check(f'{btn} 구간만 반복', min(seen) >= 3.9 and max(seen) < 7 and any(y < x - 1 for x, y in zip(seen, seen[1:])), (round(min(seen), 2), round(max(seen), 2)))
                p.click('[data-fine="b,-1"]'); p.wait_for_timeout(100); check(f'{btn} 1초 다듬기', '0:05' in p.inner_text('#secB'), p.inner_text('#secB'))
                if btn == '#qMr': p.screenshot(path=f'/tmp/{show}_sec.png')
                p.click('#secX'); dur = p.evaluate('__a.duration'); was = info(); seek(dur - .6); p.wait_for_timeout(1800)
                check(f'{btn} 풀면 다음 곡으로', info() != was and info().startswith('2'), info()); check(f'{btn} 다음 곡에서는 구간 없음', '구간 시작' in p.inner_text('#secA'))
                p.select_option('#qSel', '0'); p.wait_for_timeout(700); check(f'{btn} 곡 고르기', info().startswith('1'), info()); p.click('#miniX')
            p.goto(BASE + 'music.html#m=1'); p.wait_for_timeout(1200); p.click('#pp'); p.wait_for_timeout(700); check('한 곡 화면에서도 구간 선택', p.is_visible('#secA')); seek(1); p.click('#secA'); seek(1.5); p.click('#secB'); check('너무 짧은 구간은 안 됨', p.inner_text('#secB') == '구간 끝')
            check('화면 폭에 맞음', p.evaluate('document.documentElement.scrollWidth <= innerWidth')); check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
        finally: b.close(); srv.kill(); srv.wait()
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
