# 내 컴퓨터에서 확인하기 (테스트)

구글 서버 없이, 가짜 Apps Script로 허브를 띄워서 고친 게 잘 도는지 확인해요.

```
node tools/build.js                                              # _site/ 만들기
node tests/gas-server.js _site/kinkyboots tests/sample-data.json  # http://localhost:8765/
python3 tests/smoke.py                                           # 다른 창에서
```

썸데이: `SEED=someday node tests/gas-server.js _site/someday tests/sample-data.json`
(SEED=someday → 노션 일정표 '장소'가 rich_text인 썸데이식 가짜 노션)

새 기능(이어듣기·모두 받아두기·큐시트 MR·내 등장 큐)과 오프라인 확인: `python3 tests/features.py` — 서버를 스스로 켜고 꺼요 (위의 서버는 먼저 끄기).

노션 연동 확인: `python3 tests/notion_sync.py` (서버를 스스로 켜고 꺼요).

큐시트 고치기 확인: `python3 tests/cue_edit.py` (서버를 스스로 켜고 꺼요).

사고 막는 장치 확인: `python3 tests/safety.py` (서버를 스스로 켜고 꺼요).

## gas-server.js

- `_site/<공연>/apps-script/Code.gs`(진짜 코드)를 가짜 SpreadsheetApp · DriveApp · PropertiesService · LockService · UrlFetchApp(노션) 위에서 돌려요.
- 사이트 파일도 같이 보여주고, `config.js`의 scriptUrl을 `http://localhost:8765/api`로 바꿔서 줘요.
- 환경 변수
  - `SEED=someday` — 썸데이식 가짜 노션 (기본은 킹키부츠식)
  - `NOTION=1` — 스크립트 속성 NOTION_TOKEN을 넣은 상태 (노션 연동 테스트)
  - `TRACKS=폴더` — 그 폴더 안의 하위 폴더(MR, AR …)의 파일을 드라이브 음원 폴더처럼 보여줘요
- 가짜 노션 상태 보기: `GET /__notiondb`, 노션 쪽에서 고치기: `POST /__notiondb_edit`
- 저장은 메모리에만 — 끄면 사라져요.

## sample-data.json

진짜 시트와 같은 탭·칸 구조의 **가짜** 데이터예요 (배우 이름은 "찰리 배우A"처럼 바꿔 둠).
진짜 시트 데이터(배우 이름, 비공개 탭, 영상 링크)는 이 저장소에 올리지 않아요 — 저장소가 공개예요.

## 바뀐 걸 확인할 때 꼭 볼 것

- 킹키부츠는 `store: ''` → 기기 저장 이름이 `lp-…`, `hub-…` 그대로인지 (바뀌면 팀원 기록이 사라져요)
- 대사 연습 대본이 예전과 같은 글자인지 (녹음·바뀐 줄 표시가 대사 글자로 묶여 있어요)
- 썸데이 저장 이름은 `sd-…`

무대전환표 확인: `python3 tests/shift.py` (서버를 스스로 켜고 꺼요).

공연본 MR 확인: `python3 tests/showcut.py` (서버를 스스로 켜고 꺼요).

구간 선택 확인: `python3 tests/section.py` (서버를 스스로 켜고 꺼요).

팀별 MR·연습 구간·무대전환표 내 것만 확인: `python3 tests/teams.py` (서버를 스스로 켜고 꺼요).
