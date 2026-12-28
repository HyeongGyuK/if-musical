"""허브 한 공연을 브라우저로 열어 주요 화면이 오류 없이 뜨는지 확인해요.

먼저 가짜 Apps Script 서버를 띄워요 (tests/README.md 참고):
    node tools/build.js
    node tests/gas-server.js _site/kinkyboots tests/sample-data.json
그다음:
    python3 tests/smoke.py            # 기본 http://localhost:8765/
필요: pip install playwright && python3 -m playwright install chromium
"""
import sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
fails = []

def check(name, ok, info=''):
    print(('✅' if ok else '❌'), name, info)
    if not ok:
        fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 420, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    # 바깥 주소(유튜브·노션·CDN)는 막아요 — 내 컴퓨터 안에서만 확인
    host = urlparse(BASE).netloc
    pg.route(lambda u: urlparse(u).netloc != host, lambda r: r.abort())

    pg.goto(BASE); pg.wait_for_timeout(4000)
    check('홈', pg.locator('#index a').count() >= 10, f"카드 {pg.locator('#index a').count()}개 · {pg.title()}")
    check('홈 다음 연습', pg.locator('#hero').inner_text().strip() != '')

    for sec in ['schedule', 'cast', 'showday', 'report', 'info']:
        pg.goto(BASE + '#' + sec); pg.wait_for_timeout(1500)
        check(f'탭 #{sec}', pg.locator('#page').inner_text().strip() != '')

    pg.goto(BASE + 'practice.html'); pg.wait_for_timeout(5000)
    lines = pg.evaluate("(()=>{try{return parseScript(document.getElementById('script').value).lines.length}catch(e){return -1}})()")
    segs = pg.evaluate("(()=>{try{const S=parseScript(document.getElementById('script').value);return songSegments(S.lines).length}catch(e){return -1}})()")
    check('대사 연습 대본', lines > 100, f'{lines}줄')
    check('대사 연습 노래 구간', segs > 5, f'{segs}곡')

    pg.goto(BASE + 'music.html'); pg.wait_for_timeout(4000)
    check('음악 넘버', pg.locator('.num').count() >= 5, f"{pg.locator('.num').count()}개")

    pg.goto(BASE + 'cuesheet.html'); pg.wait_for_timeout(4000)
    check('큐시트', pg.locator('.row').count() >= 5, pg.locator('#src').inner_text())

    pg.goto(BASE + 'apps-script-update.html'); pg.wait_for_timeout(2500)
    check('Apps Script 버전', '최신' in pg.locator('#st').inner_text(), pg.locator('#st').inner_text())

    check('자바스크립트 오류 없음', not errs, ' / '.join(errs))
    b.close()

print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails)))
sys.exit(1 if fails else 0)
