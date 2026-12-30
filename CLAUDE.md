# CLAUDE.md — 이 저장소에서 이어서 작업하는 Claude에게

사람용 기록은 [docs/작업 기록.md](docs/작업%20기록.md), 사용법은 [README.md](README.md). 이 파일은 **코드를 고치는 AI가 알아야 할 것**만 모았어요.

## ▶ 지금 상태 (2026-12-29 확인) — 여기부터 읽기

**큰 기능은 다 만들어서 배포했어요. 지금은 실제로 써 보면서 확인하고 버그를 고치는 단계예요.** 새 기능은 사용자가 요청할 때만.

| | 킹키부츠 | 썸데이 |
|---|---|---|
| 음원 (드라이브) | MR 18 · AR 15 · 악보 15 | MR 28 · **AR 0** (`원본` 폴더의 WAV 6개는 일부러 제외) |
| 공연 당일 시트 | 44개 (❓확인 필요 18) | 47개 (❓확인 필요 11) |
| 정리본 | 팀 공유본 12/18 | **공유본 없음** → 파일(11/25) 사용 |
| 공연 시작 시간 · 콜타임 | 비어 있음 | 비어 있음 |

버전: `app.js?v=50`, `hublib.js?v=8`, MUSIC_V 14, CUES_V 10, MYCUE_V 8, OFFLINE_V 9, STAGING_V 3, PRACTICE_V 21, Apps Script **9ac2e3aa** (12/30 연습구간 탭 추가 — 두 공연 재배포 필요. `?action=version`으로 됐는지 확인. 그 전 380f20c0).

**남은 확인 (사용자가 직접 할 일 — 물어보고 이어 가기)**
1. 공연장에서 쓸 실제 기기로: 홈 → 📥 모두 받아두기 → 비행기 모드 → 큐시트 진행 모드에서 MR 재생. 1/9 전까지. *실제 아이폰에서는 아직 확인 못 함* (이어듣기 중 화면을 꺼도 다음 곡으로 넘어가는지도).
2. 01-17: 썸데이 막공과 킹키부츠 런(13~19시)이 같은 날 — 사용자에게 알렸고, 조율 결과는 모름.
3. 공연 시작 시간, 01-09 리허설 시간·장소, 콜타임 채우기. 시간표 틀은 사용자에게 준 `공연 당일 시트 초안.xlsx`의 "…시간" 탭.
4. 공연 당일 시트의 ❓ 정리. 초안은 정리본에서 뽑은 추정이라 연출·소품 담당 확인이 필요해요.
5. 썸데이: 11/25 뒤에 바뀐 동선이 있으면 고치고 ☁️ 모두에게 저장. AR을 구하면 드라이브 `MR & AR/AR` 폴더에.
6. 팀 공지를 보냈는지 (문구는 전달함).

**지켜볼 것**
- 매일 점검(check.yml): 예약 실행도 됨. 다만 12/29 08:17 예약이 **13:39에** 돌았어요(5시간 22분 늦음, 성공) → 새벽 01:37로 앞당김. [Actions](https://github.com/HyeongGyuK/if-musical/actions/workflows/check.yml)에서 아침 전에 도는지 보기.
- 그 실행에 뜬 Node.js 20 경고는 지금은 무시해도 됨 → 공연 뒤 `actions/checkout`·`setup-node` 버전 올리기.

**새 세션 시작 순서**: ① 저장소 연결 → 이 파일 읽기 ② `git log -5`로 이 문서 뒤에 바뀐 게 있는지 보기 ③ 위 숫자는 달라졌을 수 있으니 실제 사이트에서 다시 확인 ④ 작업이 끝나면 이 "지금 상태"를 고쳐서 같이 올리기.

## 0. 사용자와 일하는 방식

- **답은 한국어로.** (영어로 답했다가 "한국어로 다시 알려줘"를 들은 적이 있어요.) 설명은 짧게, 단계는 번호로.
- 사용자: 극단 IF Musical에서 킹키부츠 10기·썸데이 8차의 대본·동선을 정리하고 이 허브를 운영. 본업은 리눅스 C 백엔드 개발자라 git·cmd는 익숙해요.
- **Claude는 GitHub에 직접 push하지 않아요.** 바꾼 파일을 zip으로 주고, 정확한 `git add 파일…`·commit·push 명령을 같이 줘요. 사용자가 Windows cmd에서 올려요: `C:\Users\김형규\kinky\if-musical`.
  - `git add .` 금지 — 파일 이름을 하나씩. 띄어쓰기 있는 경로는 따옴표.
  - 사용자가 "다 했어"라고 하면 **실제 사이트에서 확인**하고 다음으로. GitHub Actions 빌드에 1~2분 걸려요(Actions 탭에서 "사이트 만들기" 진행 중인지 확인). 브라우저가 파일을 10분 캐시해요(`max-age=600`) — 확인은 `fetch(url+'?x='+Date.now(), {cache:'no-store'})`로.
  - 허브 페이지(index.html)는 서비스워커 업데이트로 저절로 새로고침될 때가 있어, 오래 걸리는 확인 스크립트는 `…/manifest.webmanifest` 같은 정적 페이지에서 돌리면 안 끊겨요.
- PC 폴더: `C:\Users\김형규\kinky\` 아래 `if-musical`, `kinkyboots-hub`, `someday-hub`(12/28에 새로 clone). `C:\Users\김형규\somday\somday-hub`는 git 저장소가 아닌 파일 사본이라 쓰지 않기.
- zip은 저장소마다 따로 주기 (예전 저장소 둘 다 `index.html`이라 섞이면 안 됨).
- Claude 작업 환경의 셸(curl)은 사이트·구글에 접속이 막힐 수 있어요 → 데스크톱 앱의 내장 브라우저에서 자바스크립트 `fetch`로 확인하면 돼요. Apps Script는 음원 하나 받는 데 5~60초.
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
tools/check.js   매일 자동 점검 (.github/workflows/check.yml, 한국 01:37 예약 — 몇 시간 늦을 수 있음). 읽기만. 기록이 공개되니 이름·일정 내용은 찍지 않기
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
- music.html 구간 선택(2026-12-30): 아래 재생 막대에서 끌어 옮기기(`sSeek`), `SEC{a,b}` 구간 반복(1초 이상, 곡이 바뀌면 풀림, 저장 안 함), 이어듣기 곡 고르기(`qSel`). 구간 반복 중에는 이어듣기도 다음 곡으로 안 넘어감. 타이밍 편집(`DV.tap`) 중에는 막대를 숨김.
- cuesheet.html 진행 모드 재생: `PL`, `plCue/plPlay/plStop/plFade`. **자동 재생은 일부러 안 함**(▶를 눌러야 나옴), 다음 큐로 넘겨도 계속 재생. 큐마다 고른 음원은 `cue-pick`. 아이폰은 volume을 못 바꿔 "서서히 끄기"를 숨김. 진행 모드 동안 `fullFrame()`이 허브 iframe을 화면 전체로.
- offline.html 모두 받아두기: index.html·app.js에서 `?v=`와 `*_V` 숫자를 읽어 같은 주소로 Cache(`SP+'kb-hub-v1'`, sw.js와 같은 이름)에 저장 + 공유본(`kb-staging`) + 음원(`kb-tracks`). 그래서 **`const XXX_V = 숫자` 형식을 바꾸면 안 돼요.** 새 화면을 만들면 `pageList()`에도 추가.
- mycue.html 내 등장 큐: 정리본 글에서 등장·퇴장·첫 대사·노래를 규칙으로 찾음(`flatten → moves/subjects → build`). 추정이라 빠지거나 틀릴 수 있다고 화면에 적어 둠.

### 노션 연동과 구글 하루 한도 (2026-12-29)
- UrlFetch는 하루 20,000번(일반 계정, **두 공연 합산**). 영상 페이지를 전부 읽으면 날짜마다 약 2번이라 5분마다 하면 하루 21,000번쯤 → 한도 초과로 연동이 멈췄음(12/29).
- 그래서 영상은 페이지 `last_edited_time`이 그대로면 건너뜀(`NOTION_VSEEN`), 3시간마다 한 번은 전부 읽음, 버튼(`full=1`)과 올릴 영상이 있을 때는 항상 읽음. 평소 한 번에 약 3번. **5분마다 도는 코드에 노션 요청을 늘릴 때는 하루 횟수를 꼭 계산하기.**
- 한도를 넘으면 `quota:true`. 허브의 다른 기능(시트·드라이브)은 영향 없음.

### 큐시트 고치기 (2026-12-29)
- 대본에서 만든 큐(`build` → `keyed`: `key` 이름표) 위에 시트 `큐시트수정` 탭(section `cues`)의 줄을 얹어요(`apply`). 대본·정리본은 안 바뀜. `?action=cues`로 따로 읽고, 기본 전체 목록에는 안 넣음.
- 줄 종류 `type`: 수정·숨김(`key`로 붙음), 추가(`after`=앞 큐의 key, `ord`=순서). id는 수정이면 key로 만든 고정 번호(`idOf`, 두 명이 고쳐도 한 줄), 추가면 `cues:n…`. 비운 칸 = 원래 값.
- key 규칙(`song|n|순번`, `etc|이름|순번`, `act|장면|글|순번`)을 바꾸면 **이미 고친 큐가 자리를 잃어요** — 바꾸지 않기. 장면 이름만 바뀐 건 `finder`가 찾아 줌. 못 찾으면 `LOST`(위쪽 안내) 또는 "위치 확인".
- 저장 직전에 최신을 받아 `at`을 비교해 먼저 고친 사람을 알려줌. 진행 모드에서는 저절로 안 바뀌고 `rNew`를 눌러야 반영. 보던 큐는 `cue-posKey`로 유지.
- 기기 저장 `cue-edits`(오프라인용). `track`은 `종류|파일이름`.

### 공연본 MR (2026-12-30, 킹키부츠)
- 팀이 공연용으로 받은 MR 33개. **공연본 번호(1~23)는 허브 넘버(1~16)와 달라서** 파일 이름을 `허브넘버. 공연본 NN[-조각] 제목`으로 바꿔 드라이브 `공연본 MR` 폴더에 둬요(예: `6. 공연본 08 Step One (주환).mp3`). 허브 넘버가 없는 전환 음악은 `0.`.
- `hublib.js` `showNo()`가 이름의 "공연본 NN"을 읽어 `files.show`(공연 순서)를 만들어요. 같은 NN이 여럿이면 버전(배우·키) → `mShowPick`(기기 저장)에서 고른 하나만 이어듣기. `show.js`의 `showAct2: 14` = 14번부터 2막.
- 공연본이 있으면 곡의 기본 MR·MR 이어듣기는 공연본. 예전 MR과 크기가 거의 같으면(공연본이 8KB 안쪽으로 큼 — Claude가 파일을 전달할 때 C2PA 출처 정보가 5KB쯤 붙었어요, 소리는 동일) 하나로 합치되 **예전 id**를 써요(받아둔 음원·악보 타이밍 유지).
- 이어듣기 버튼은 공연본 MR(`mr`)·기존 MR(`old`, `files.old()`, 합쳐진 곡도 포함)·AR 셋. 공연본이 없는 공연은 예전처럼 MR·AR 둘.
- **대사 연습은 일부러 예전 전체 MR**을 써요(`late`) — 가사 맞춤·녹음이 그 파일 기준.
- 노션에는 `…/kinkyboots/music.html?view=show`를 끼워 넣어요. 주소를 바꾸면 노션이 깨져요.

### 팀별 MR · 연습 구간 (2026-12-30)
- `HubLib.team`: 오늘 공연 팀(기기 저장 `lp-mTeam` {t, on}). 날짜가 다르면 경고. `team.of(파일이름)` = 괄호 안 배우 이름을 캐스팅 표(이름만 적힌 칸)와 맞춰 팀을 찾음.
- `files.ver(key)` → {f, sure, many}. 순서: 허브에서 정한 것(음악 탭 ✏️ 팀별 버전 정하기, 모두 적용 — 시트 `연습구간` 탭의 `type='팀'` 줄, id `clips:team-<key>-<팀>`. Apps Script 재배포를 피하려고 같은 탭을 써요) → 이름이 맞는 파일 → 이름 없는 파일이 하나뿐이면 그것 → 이 기기에서 고른 것(`mShowPick['20-0@B']`) → 모르면 첫 번째 + `sure:false`(화면에 ⚠️). 음악·큐시트가 같이 써요.
- `clips`를 읽는 곳은 `type==='팀'` 줄을 빼야 해요(`clipsFrom`).
- 드라이브 파일 이름 괄호에 배우 이름을 넣어도 저절로 맞춰져요: `15. 공연본 20 Hold Me In Your Heart (-1, 이름).mp3`.
- 큐시트에서 이미 아는 곡을 다른 버전으로 누르는 건 그때만(기억 안 함).
- 연습 구간: 시트 `연습구간` 탭(section `clips`: title, file=`종류|이름`, fid, a, b 초, who). 파일 id나 이름이 맞으면 그 곡 재생 막대에 버튼으로 보임.
- 무대전환표 한 사람 것만(`shWho`): `이름 - 소품`, `소품 - 이름` 둘 다 읽음(`shLine`). 소품 칸에 있는 말은 이름으로 안 봄(`shPeople`).

### 무대전환표 (2026-12-30)
- 시트 `무대전환` 탭(section `shift`: no, act, title, props, in, out, note), 화면은 app.js `RENDER.shift`. 그리스 때 엑셀 틀과 같은 칸. 아직 안 정한 것은 `???`(빨갛게, `shAsk`로 모아 보기), `[시작]` 같은 말은 굵게.
- **허브가 원본.** 노션에는 `…/kinkyboots/?view=shift`(`VIEW`, 표만·보기 전용)를 끼워 넣어서 동기화가 필요 없어요. 노션 요청도 0. 이 주소를 바꾸면 노션 화면이 깨져요.
- `공연당일`의 소품 목록과는 따로예요(자동으로 안 맞춰짐). 담당이 바뀌면 두 곳을 같이 고치라고 안내하기.

### 사고 막는 장치 (2026-12-29)
- 화면 켜 두기: 다른 앱에 다녀오면 풀려서 `visibilitychange`에 다시 요청 — cuesheet `awake()`, app.js `showAwake()`.
- 공유본 덮어쓰기 경고: `hub-stg-base`(내가 고치기 시작한 공유본의 savedAt). `stgMark()`가 공유본으로 열렸을 때, 저장 성공 때 기록. 저장 창을 열 때와 올리기 직전에 `stagingMeta`를 새로 확인. 화면 쪽에서만 막아요(Code.gs는 그대로).
- 모두 받아두기: `fresh()`가 받아둔 뒤 바뀐 화면 버전·동선 공유본을 찾아 "준비 끝"을 취소. 큐시트 `readyUI()`는 MR 받아둔 개수 표시.
- 공연 당일 `sdAsk`: ❓가 든 항목만 보기 (저장 안 함, ❓가 없으면 버튼도 없음).

### app.js 요점
- `S` = 탭 정의(fields, sort, hidden, custom, hideTab). `RENDER`, `EMBED`(iframe 탭: staging, practice, cues), `renderPage`, `renderHome`, `acts`(편집 버튼), `SETTINGS`(기본정보 탭: venue, director, map, folder, m_label, m_date, **archived**).
- 기록 보관: `isArch()`(기본정보 archived === '보관 중'), `canEdit(sec)`, `ARCH_OPEN=['archive','feedback']`.
- 장면 목록: `stgState()`(공유본/파일 중 최신), `loadScenes()`, `sceneIdx/sceneName/sceneNo` — 공연 당일 `scene` 칸, 장면 순서 보기 `sdScene`.
- 연습 리포트 `renderReport()` — `?action=progress` + 정리본 배역.
- Apps Script 버전 확인 `checkCodeVersion()` — `apps-script/version.json` vs `?action=version` → 홈 `#gsWarn`.
- 고친 파일을 폰이 새로 받게: `index.html`의 `app.js?v=`·`show.js?v=`·`scriptlib.js?v=`·`config.js?v=`, app.js의 `MUSIC_V / PRACTICE_V / CUES_V / STAGING_V / MYCUE_V / OFFLINE_V`(iframe 주소 버전). sw.js는 네트워크 우선 + 오프라인 캐시(`SP+'kb-hub-v1'`, 자기 store 앞말 것만 정리).
- **함정**: 저장 이름 앞말을 일괄 치환하다 CSS 클래스(`sd-grp` 등)까지 바뀐 적 있어요. `SP + '…'`는 저장 이름에만.

### Code.gs (Apps Script 웹 앱, 시트에 붙어 있음)
- 탭: `TABS = {schedule:'일정', score:'악보·음악', videos:'연습영상', cast:'캐스팅', shows:'공연일정', info:'정보·링크', settings:'기본정보', private:'비공개', notes:'연습노트', showday:'공연당일', feedback:'건의함', archive:'공연기록', cues:'큐시트수정', shift:'무대전환', clips:'연습구간'}`. 머리글은 "이름 (key)" — 새 key는 저장할 때 칸이 자동으로 생겨요. 휴지통·변경 기록·녹음·진도 탭도 있어요.
- GET: (기본) 전체 목록 `{items:[{id,section,data}]}`, `version, voiceList, voiceGet, tracks, trackGet, syncList, trash, stagingMeta, stagingGet, notionSync, progress, changelog, cues`.
- POST: `save, delete, restore, login, progressSave, voiceSave, voiceDelete, syncSave, stagingSave`. 기록 보관 중이면 save/delete(공연기록·건의함·기본정보 제외), restore, syncSave, stagingSave 거절, notionSync 건너뜀.
- 스크립트 속성: `NOTION_TOKEN`, `TRACK_FOLDER_ID`(썸데이: 1oB8jSF9EPJ8_Skj6OfTCmtNm9Bz1Lyck), `VOICE_FOLDER_ID`, `STAGING_META`, `NOTION_SCHED_DEL`(지운 일정 → 노션 보관 대기열).
- 드라이브 폴더 이름은 `SHOW_NAME + ' 음원/녹음/백업/동선 공유'`. 음원 AR/MR은 가장 안쪽 폴더 이름으로 판단.
- 노션 연동(5분 트리거 `notionSync`, 설치 `setupNotionSync`; 백업 `setupBackup`):
  - 영상: 노션 "링크 목록" 아래 YYMMDD 토글의 표(제목|링크) + "바로 재생" ↔ 연습영상 탭. 유튜브 ID로 중복 확인. 서로 추가만.
  - 일정: 칸 단위 3방향 병합 — `nid`(노션 페이지), `nsig`(마지막으로 맞춘 값), `mt`(사이트 수정 시각). 칸 종류는 `GET databases/{id}`로 읽어 맞춤(썸데이 장소 rich_text, 킹키 select). 여러 날 일정은 `x`로 보존. 종류=공연/제목 "공연"은 건너뜀. 한 번에 5개 넘게 사라지면 멈춤(안전장치). `mt` 없는 사이트 항목은 노션으로 안 보냄.
- `CODE_VERSION` = 틀의 sha1 앞 8자 (build.js가 채움). 현재 **9ac2e3aa** (2026-12-30). 그 전 380f20c0.

## 3. 테스트

`tests/README.md` 참고. 요약:
```
node tools/build.js
node tests/gas-server.js _site/kinkyboots tests/sample-data.json      # :8765
SEED=someday node tests/gas-server.js _site/someday tests/sample-data.json
python3 tests/smoke.py
python3 tests/notion_sync.py   # 노션 요청 수·변경 감지·한도 초과 (서버 스스로, 브라우저 없이)
python3 tests/teams.py         # 팀별 MR·연습 구간·무대전환표 내 것만 (서버 스스로)
python3 tests/section.py       # 구간 선택 (서버 스스로)
python3 tests/showcut.py       # 공연본 MR (서버 스스로)
python3 tests/shift.py         # 무대전환표 (서버 스스로)
python3 tests/cue_edit.py      # 큐시트 고치기 (서버 스스로)
python3 tests/safety.py        # 덮어쓰기 경고·화면 켜 두기·받아둔 뒤 바뀐 것·❓만 보기 (서버 스스로)
python3 tests/features.py      # 새 기능 + 오프라인. 서버를 스스로 켜고 꺼요 (8765가 비어 있어야 함)
```
- 같은 줄에 `pkill -f gas-server.js`를 넣으면 그 셸까지 죽어요 — 따로 실행.
- 바깥 주소(cdnjs 등)는 막혀 있을 수 있어요. new-show.html 테스트 땐 jszip·xlsx를 npm으로 받아 playwright `route`로 대신 주기.
- 고친 뒤 확인할 것: JS 오류 없음, 킹키 저장 이름 무접두어 그대로, 킹키 대본 텍스트 동일, 썸데이 `sd-`, 두 공연 smoke 통과.

## 4. 결정한 것과 이유 (다시 뒤집기 전에 읽기)

- **예전 주소는 새 주소로 넘김** (12/28 사용자 요청). 기능을 옛 저장소에 복사하지 않아요. 고치는 건 if-musical 한 곳만.
- **큐시트 MR은 자동 재생하지 않음** — 공연 중 잘못 나오는 사고를 막으려고 ▶를 눌러야 나와요.
- **50MB 넘는 음원은 MP3로** — 구글 제한. 사용자가 WAV만 있으면 PC 폴더에 받아 두게 하고, Claude가 320kbps MP3로 바꿔 같은 폴더에 넣어 줌(12/28에 6개 그렇게 함). 원본 WAV 폴더 이름에는 MR·AR을 넣지 않기.
- **이어듣기 버전 고르기는 기기마다 저장** — 팀마다 쓰는 버전이 달라서.
- **내 등장 큐는 추정**이라고 화면에 밝힘 — 정리본에 등장·퇴장을 적으면 정확해짐.
- **자동 점검은 노션 연동을 돌리지 않음** — `?action=version`의 `notion`(마지막 결과: at, errors, quota, calls)만 봐요.
- 녹음·진도 공유·가사 싱크는 12/28 기준 쓴 기록이 없음 → 이쪽 기능은 더 만들지 않기.

## 5. 앞으로

- **01-09 썸데이 리허설 뒤로는 새 기능을 넣지 않고 버그만** 고치기.
- 공연 뒤: 두 공연 기록 보관 모드 + `show.js`의 `ended:true`(자동 점검도 건너뜀), 예전 저장소의 서비스워커·남은 파일 정리, Actions 버전 올리기, (선택) Apps Script 공통 라이브러리 — 요청 지연·PropertiesService 분리 문제로 미룬 일.
