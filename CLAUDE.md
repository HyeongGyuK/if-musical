# CLAUDE.md — 이 저장소에서 이어서 작업하는 Claude에게

사람용 기록은 [docs/작업 기록.md](docs/작업%20기록.md), 사용법은 [README.md](README.md). 이 파일은 **코드를 고치는 AI가 알아야 할 것**만 모았어요.

## 0. 사용자와 일하는 방식

- **답은 한국어로.** (영어로 답했다가 "한국어로 다시 알려줘"를 들은 적이 있어요.) 설명은 짧게, 단계는 번호로.
- 사용자: 극단 IF Musical에서 킹키부츠 10기·썸데이 8차의 대본·동선을 정리하고 이 허브를 운영. 본업은 리눅스 C 백엔드 개발자라 git·cmd는 익숙해요.
- **Claude는 GitHub에 직접 push하지 않아요.** 바꾼 파일을 zip으로 주고, 정확한 `git add 파일…`·commit·push 명령을 같이 줘요. 사용자가 Windows cmd에서 올려요: `C:\Users\김형규\kinky\if-musical`.
  - `git add .` 금지 — 파일 이름을 하나씩. 띄어쓰기 있는 경로는 따옴표.
  - 사용자가 "다 했어"라고 하면 **실제 사이트에서 확인**하고 다음으로. GitHub Actions 빌드에 1~2분 걸려요(Actions 탭에서 "사이트 만들기" 진행 중인지 확인). 브라우저가 파일을 10분 캐시해요(`max-age=600`) — 확인은 `fetch(url+'?x='+Date.now(), {cache:'no-store'})`로.
  - 허브 페이지(index.html)는 서비스워커 업데이트로 저절로 새로고침될 때가 있어, 오래 걸리는 확인 스크립트는 `…/manifest.webmanifest` 같은 정적 페이지에서 돌리면 안 끊겨요.
- 공연: **썸데이 2027-01-16~17**(리허설 01-09), **킹키부츠 2027-01-30~31**. 공연 직전엔 큰 구조 변경을 피하고, 기존 기능을 깨지 않는 게 최우선.

## 1. 절대 규칙

1. 악보·음원(mp3·pdf 등)은 저장소에 올리지 않기 — 저작권 자료. 구글 드라이브에만, Apps Script가 꺼내 줘요. (`tools/build.js`가 막아요)
2. 노션 토큰(ntn_…)은 Apps Script **스크립트 속성 NOTION_TOKEN**에만. 채팅·코드·저장소 어디에도 쓰지 않게, 사용자가 붙여넣으려 하면 말리기.
3. `shows/*/show.js`의 **`store` 값은 절대 바꾸지 않기.** 킹키부츠 `''`, 썸데이 `'sd-'`. 같은 오리진(hyeonggyuk.github.io)이라 이 값으로 localStorage·IndexedDB·캐시를 나눠요. 바꾸면 팀원 기록이 사라져요.
4. 킹키부츠 **대사 연습 대본 글자가 바뀌면 안 돼요** — 녹음·바뀐 줄 표시가 대사 글자로 묶여 있어요. `stateToScript`를 고치면 예전과 같은 결과인지 비교.
5. `core/apps-script/Code.template.gs`는 **틀**(`@@NAME@@` 등 빈칸). Apps Script에 붙일 건 빌드된 `_site/<공연>/apps-script/Code.gs` — 사용자에겐 항상 허브의 `apps-script-update.html` 📋 버튼으로 복사하라고 안내. (2026-12-28 틀을 붙여넣는 사고가 있었어요.)
6. Apps Script 재배포는 **배포 관리 → ✏️ → 새 버전**. "새 배포"는 웹 앱 주소가 바뀌어 config.js가 깨져요.
7. 저장소는 Public. 진짜 시트 데이터(배우 이름, 비공개 탭)를 올리지 않기. `tests/sample-data.json`은 가짜 데이터.
8. 사이트는 비밀번호 없이 열린 편집. 테스트로 실제 시트·드라이브에 저장하지 않기(실사이트에서 저장 버튼 누르지 않기). 읽기·`action=version`·`action=notionSync`(트리거가 5분마다 하는 일)는 괜찮아요.

## 2. 구조

```
core/        공통 (모든 공연) — index.html app.js music.html practice.html cuesheet.html mycue.html offline.html scriptlib.js hublib.js sw.js apps-script-update.html
core/apps-script/Code.template.gs
shows/<dir>/ show.js config.js staging.html manifest.webmanifest icon-192/512.png apple-touch-icon.png hub-guide.html practice-guide.html README.md
site/        index.html(공연 목록, shows.json 읽음) new-show.html(새 공연 zip 만들기)
tools/build.js   core → _site/<dir>/, 그 위에 shows/<dir>/ 덮어쓰기, apps-script/Code.gs·version.json 생성, shows.json
tools/check.js   매일 자동 점검 (.github/workflows/check.yml, 한국 08:17). 읽기만. 기록이 공개되니 이름·일정 내용은 찍지 않기
tests/       gas-server.js(가짜 Apps Script) sample-data.json smoke.py features.py(이어듣기·오프라인·큐시트 MR·내 등장 큐)
docs/        사람용 기록 (사이트엔 안 올라감)
```

- GitHub Pages Source = **GitHub Actions** (`.github/workflows/pages.yml`).
- 예전 저장소 `kinkyboots-hub`, `someday-hub`: 2026-12-28부터 `index.html` 맨 위 한 줄(`location.replace`)로 새 주소에 넘김(#탭 유지, 같은 오리진이라 기기 기록도 그대로). 나머지 파일은 옛 버전 그대로라 `music.html` 같은 걸 직접 열면 예전 화면. 되돌리려면 그 줄만 지우기. 같은 시트·Apps Script를 써요.

### show.js (`self.SHOW`)
`period, ended`(첫 화면), `appsScript:{notionVideoPage, notionSchedDb}`(Code.gs에 채워짐), `store`, `name, en, slug, themeColor`, `theme`(킹키부츠 기본색 hex 18개 → 이 공연 색; index.html이 `var(--tXXXXXX,#XXXXXX)`로 씀), 화면 글자(`stagingLabel/Sub, musicLabel/Sub/Meta/Tag/H, notionSched, castCols, ex`), `nums`(번호→제목), `numRe`(일정·영상 제목에서 넘버 찾기), `music:{trackMatch:'number'|'title', pad, nums:[{n,t,k,act}], find, vre, trackRe:[[n,re]], cues:{n:[[구분,큐]]}, etcCues:[[re,종류,큐,이름]]}`, `practice:{scriptFormat:'kinky'|'someday', songNumFirst, trackMatch, sampleAction, songs:[[n,re,title]]}`.

### 정리본 (staging.html)
동선·대본 편집기 HTML 한 파일. 상태는 `window.__EMBEDDED_STATE__`(압축 형식) — `tabs[].{tabName, blocks[].lines[].{type, role, text}}`, `lastSavedAt`. 팀 공유본(☁️ 모두에게 저장)은 Apps Script 드라이브 "(공연) 동선 공유" 폴더에 저장, 사이트는 파일과 공유본 중 `lastSavedAt`이 최신인 것을 써요. 정리본을 바꾸면 `core/app.js`의 `STAGING_V` +1.
- 킹키부츠식: `type:'box'` "🎵 SONG 4. 제목 (대본 p.…)" = 노래 시작.
- 썸데이식: 배역 칸 "M3. 동물처럼" = 노래 시작, 노래 안의 "(연수)" = 가사, 밖이면 대사. `<span class="hl-…">` 큐 메모는 `noCue`로 제거.

### scriptlib.js
대본 해석 공통(대사 연습·큐시트·홈 장면 목록·연습 리포트): `stagingState(html)`, `htmlToText`, `stateToScript(state)→{text,title}`, `parseScript(text)→{lines,scenes,roles}`, `songSegments(lines)`, `songOf/songTitle/trackNum`, `tokens(role)`, `GROUP`(ALL·모두·앙상블…). IIFE에서 `window`로 내보냄. practice.html 본문은 `{ … }` 블록이라 그 안의 변수는 콘솔에서 안 보여요.

### hublib.js · 음원과 공연장 기능 (2026-12-28)
- `HubLib`: `files`(드라이브 음원 목록 `load/cached/of(n,kind)/stored/blob/url`), `loadState()`(정리본: 공유본·파일 중 최신, 오프라인이면 기기에 받아둔 공유본), `sharedGet/sharedPut`, `gasJSON`, `trackNum`, `code`. music·cuesheet·mycue·offline이 `hublib.js?v=N`으로 불러요 — 고치면 **네 파일의 N을 같이** 올리기. practice.html은 자기 코드를 따로 써요(음원 저장소 `kb-tracks`는 공유).
- **50MB 넘는 음원은 Apps Script가 못 내줘요**(100MB대 WAV에서 확인, 40MB는 됨). `files.tooBig()`로 걸러 안내만 함 → 드라이브에 MP3로 바꿔 올리게 하기.
- `files.flow()`: 전체 파일이 있으면 `8-1` 같은 조각은 이어듣기에서 뺌.
- 이어듣기 버전 고르기: `mSkip`(기기 저장, `종류|파일이름`)에 있는 파일은 이어듣기에서 뺌. 파일이 여럿인 넘버만 목록에 나옴(`multi()`).
- music.html 이어듣기: `Q`(on, kind, act, list, i, loop), `queueStart/queuePlay/queueStep/queueFollow`. 다음 곡은 미리 받고, 못 받은 곡은 건너뜀. BGM·효과음(넘버 0)은 이어듣기에 안 들어감.
- cuesheet.html 진행 모드 재생: `PL`, `plCue/plPlay/plStop/plFade`. **자동 재생은 일부러 안 함**(▶를 눌러야 나옴), 다음 큐로 넘겨도 계속 재생. 큐마다 고른 음원은 `cue-pick`. 아이폰은 volume을 못 바꿔 "서서히 끄기"를 숨김. 진행 모드 동안 `fullFrame()`이 허브 iframe을 화면 전체로.
- offline.html 모두 받아두기: index.html·app.js에서 `?v=`와 `*_V` 숫자를 읽어 같은 주소로 Cache(`SP+'kb-hub-v1'`, sw.js와 같은 이름)에 저장 + 공유본(`kb-staging`) + 음원(`kb-tracks`). 그래서 **`const XXX_V = 숫자` 형식을 바꾸면 안 돼요.** 새 화면을 만들면 `pageList()`에도 추가.
- mycue.html 내 등장 큐: 정리본 글에서 등장·퇴장·첫 대사·노래를 규칙으로 찾음(`flatten → moves/subjects → build`). 추정이라 빠지거나 틀릴 수 있다고 화면에 적어 둠.

### app.js 요점
- `S` = 탭 정의(fields, sort, hidden, custom, hideTab). `RENDER`, `EMBED`(iframe 탭: staging, practice, cues), `renderPage`, `renderHome`, `acts`(편집 버튼), `SETTINGS`(기본정보 탭: venue, director, map, folder, m_label, m_date, **archived**).
- 기록 보관: `isArch()`(기본정보 archived === '보관 중'), `canEdit(sec)`, `ARCH_OPEN=['archive','feedback']`.
- 장면 목록: `stgState()`(공유본/파일 중 최신), `loadScenes()`, `sceneIdx/sceneName/sceneNo` — 공연 당일 `scene` 칸, 장면 순서 보기 `sdScene`.
- 연습 리포트 `renderReport()` — `?action=progress` + 정리본 배역.
- Apps Script 버전 확인 `checkCodeVersion()` — `apps-script/version.json` vs `?action=version` → 홈 `#gsWarn`.
- 고친 파일을 폰이 새로 받게: `index.html`의 `app.js?v=`·`show.js?v=`·`scriptlib.js?v=`·`config.js?v=`, app.js의 `MUSIC_V / PRACTICE_V / CUES_V / STAGING_V / MYCUE_V / OFFLINE_V`(iframe 주소 버전). sw.js는 네트워크 우선 + 오프라인 캐시(`SP+'kb-hub-v1'`, 자기 store 앞말 것만 정리).
- **함정**: 저장 이름 앞말을 일괄 치환하다 CSS 클래스(`sd-grp` 등)까지 바뀐 적 있어요. `SP + '…'`는 저장 이름에만.

### Code.gs (Apps Script 웹 앱, 시트에 붙어 있음)
- 탭: `TABS = {schedule:'일정', score:'악보·음악', videos:'연습영상', cast:'캐스팅', shows:'공연일정', info:'정보·링크', settings:'기본정보', private:'비공개', notes:'연습노트', showday:'공연당일', feedback:'건의함', archive:'공연기록'}`. 머리글은 "이름 (key)" — 새 key는 저장할 때 칸이 자동으로 생겨요. 휴지통·변경 기록·녹음·진도 탭도 있어요.
- GET: (기본) 전체 목록 `{items:[{id,section,data}]}`, `version, voiceList, voiceGet, tracks, trackGet, syncList, trash, stagingMeta, stagingGet, notionSync, progress, changelog`.
- POST: `save, delete, restore, login, progressSave, voiceSave, voiceDelete, syncSave, stagingSave`. 기록 보관 중이면 save/delete(공연기록·건의함·기본정보 제외), restore, syncSave, stagingSave 거절, notionSync 건너뜀.
- 스크립트 속성: `NOTION_TOKEN`, `TRACK_FOLDER_ID`(썸데이: 1oB8jSF9EPJ8_Skj6OfTCmtNm9Bz1Lyck), `VOICE_FOLDER_ID`, `STAGING_META`, `NOTION_SCHED_DEL`(지운 일정 → 노션 보관 대기열).
- 드라이브 폴더 이름은 `SHOW_NAME + ' 음원/녹음/백업/동선 공유'`. 음원 AR/MR은 가장 안쪽 폴더 이름으로 판단.
- 노션 연동(5분 트리거 `notionSync`, 설치 `setupNotionSync`; 백업 `setupBackup`):
  - 영상: 노션 "링크 목록" 아래 YYMMDD 토글의 표(제목|링크) + "바로 재생" ↔ 연습영상 탭. 유튜브 ID로 중복 확인. 서로 추가만.
  - 일정: 칸 단위 3방향 병합 — `nid`(노션 페이지), `nsig`(마지막으로 맞춘 값), `mt`(사이트 수정 시각). 칸 종류는 `GET databases/{id}`로 읽어 맞춤(썸데이 장소 rich_text, 킹키 select). 여러 날 일정은 `x`로 보존. 종류=공연/제목 "공연"은 건너뜀. 한 번에 5개 넘게 사라지면 멈춤(안전장치). `mt` 없는 사이트 항목은 노션으로 안 보냄.
- `CODE_VERSION` = 틀의 sha1 앞 8자 (build.js가 채움). 현재 **75f832fc** (2026-12-28, 두 공연 모두 배포 확인).

## 3. 테스트

`tests/README.md` 참고. 요약:
```
node tools/build.js
node tests/gas-server.js _site/kinkyboots tests/sample-data.json      # :8765
SEED=someday node tests/gas-server.js _site/someday tests/sample-data.json
python3 tests/smoke.py
python3 tests/features.py      # 새 기능 + 오프라인. 서버를 스스로 켜고 꺼요 (8765가 비어 있어야 함)
```
- 같은 줄에 `pkill -f gas-server.js`를 넣으면 그 셸까지 죽어요 — 따로 실행.
- 바깥 주소(cdnjs 등)는 막혀 있을 수 있어요. new-show.html 테스트 땐 jszip·xlsx를 npm으로 받아 playwright `route`로 대신 주기.
- 고친 뒤 확인할 것: JS 오류 없음, 킹키 저장 이름 무접두어 그대로, 킹키 대본 텍스트 동일, 썸데이 `sd-`, 두 공연 smoke 통과.

## 4. 남은 일 / 제안 (사용자와 합의 전)

2026-12-28에 만듦: 모두 받아두기, 큐시트 MR 재생, 내 등장 큐, MR·AR 전곡 이어듣기, 새 주소 공지 문구.
공연 전에 할 일은 실제 기기 확인(아이폰·공연장 노트북에서 받기 → 비행기 모드 → 재생)과 버그 수정만. 썸데이 리허설(01-09) 뒤로는 새 기능을 넣지 않기.
매일 자동 점검도 만듦(노션 연동은 부르면 실제로 맞추기가 돌아서 점검에 안 넣음). 공연이 끝나 `ended:true`면 건너뜀.
공연 뒤: 예전 저장소의 서비스워커·남은 파일 정리, 두 공연 기록 보관 모드·`ended:true`, (선택) Apps Script 공통 라이브러리 — 요청 지연·PropertiesService 분리 문제로 공연 뒤로 미뤘어요.
