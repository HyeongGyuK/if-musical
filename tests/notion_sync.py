"""노션 연동 확인: 바뀐 게 없으면 요청을 아끼는지, 바뀌면 바로 가져오는지, 하루 한도를 넘었을 때 어떻게 되는지. (브라우저 없이)

    node tools/build.js
    python3 tests/notion_sync.py
"""
import json, os, subprocess, sys, tempfile, time, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = 'http://localhost:8765'; fails = []
def check(n, ok, i=''):
    print('  ' + ('✅' if ok else '❌'), n, i)
    if not ok: fails.append(n)
def get(p): return urllib.request.urlopen(B + p).read().decode()
def sync(full=False): get('/__fetch'); r = json.loads(get('/api?action=notionSync' + ('&full=1' if full else ''))); return r, int(get('/__fetch'))
def post(d): return json.loads(urllib.request.urlopen(urllib.request.Request(B + '/api', data=json.dumps(d).encode())).read())
def videos(): return [i['data'] for i in json.loads(get('/api'))['items'] if i['section'] == 'videos']
def ago(h): v = json.loads(get('/__props?k=NOTION_VSEEN')); v['at'] -= h * 3600e3; get('/__props?k=NOTION_VSEEN&v=' + urllib.parse.quote(json.dumps(v)))
for show in ['kinkyboots', 'someday']:
    print('==', show)
    srv = subprocess.Popen(['node', f'{ROOT}/tests/gas-server.js', f'{ROOT}/_site/{show}', f'{ROOT}/tests/sample-data.json'], env={**os.environ, 'NOTION': '1', 'SEED': 'someday' if show == 'someday' else ''}, stdout=subprocess.DEVNULL); time.sleep(1.5)
    try:
        r, n1 = sync(); check('처음에는 전부 읽음', not r['errors'] and not r.get('same'), f'요청 {n1}번, 추가 {r["added"]}')
        sync(); r, n2 = sync(); check('바뀐 게 없으면 영상은 건너뜀', r.get('same') and n2 < n1 and not r['errors'], f'요청 {n2}번')
        check('일정은 매번 맞춤', 'schedule' in r)
        nb = json.loads(get('/__notion')); before = len(videos())
        r, n = sync(True); check('버튼을 누르면 전부 읽음', not r.get('same') and n > n2, f'요청 {n}번')
        get('/__fetch?et=600'); r, n = sync(); check('노션 페이지가 바뀌면 바로 읽음', not r.get('same')); r, n = sync(); check('그다음엔 다시 건너뜀', r.get('same'))
        get('/__fetch?et=20'); sync(); r, n = sync(); check('방금 고친 페이지는 한 번 더 읽음', not r.get('same'))
        get('/__fetch?et=600'); sync(); ago(4); r, n = sync(); check('3시간이 지나면 전부 읽음', not r.get('same'))
        post({'action': 'save', 'section': 'videos', 'data': {'date': '2026-12-28', 'title': '새 영상', 'url': 'https://youtu.be/abcdefghijk', 'web': '1'}})
        r, n = sync(); v = [x for x in videos() if x['title'] == '새 영상'][0]; check('사이트에서 올린 영상은 바로 노션으로', r['pushed'] == 1 and v.get('notion') == '1' and 'abcdefghijk' in get('/__notion'), r['errors'])
        last = json.loads(get('/api?action=version'))['notion']; check('점검용 마지막 결과', last['at'] > 0 and last['errors'] == 0 and last['calls'] > 0, last)
        S = len([1 for i in json.loads(get('/api'))['items'] if i['section'] == 'schedule']); V = len(videos()); get('/__fetch?quota=1'); r, n = sync()
        check('한도를 넘으면 쉬운 안내 한 줄', r.get('quota') and len(r['errors']) == 1 and '한도' in r['errors'][0], r['errors'])
        it = json.loads(get('/api'))['items']; check('한도를 넘어도 허브 내용은 그대로', len([1 for i in it if i['section'] == 'schedule']) == S and len(videos()) == V); check('점검에 한도 초과가 보임', json.loads(get('/api?action=version'))['notion']['quota'])
        get('/__fetch?quota=0'); r, n = sync(); check('풀리면 저절로 다시', not r['errors'] and not r.get('quota'))
    finally: srv.kill(); srv.wait()
print('\n' + ('모두 통과' if not fails else f'실패 {len(fails)}개: ' + ', '.join(fails))); sys.exit(1 if fails else 0)
