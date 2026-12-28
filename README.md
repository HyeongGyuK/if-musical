# IF Musical 공유 허브

공연마다 하나씩 있는 팀 허브(일정 · 동선·대본 · 대사 연습 · 음악 · 큐시트 …)를 한 저장소에서 관리해요.

- 첫 화면 (공연 목록): https://hyeonggyuk.github.io/if-musical/
- 킹키부츠: https://hyeonggyuk.github.io/if-musical/kinkyboots/
- 썸데이: https://hyeonggyuk.github.io/if-musical/someday/

작업 내역·설정 값·문제 해결 기록은 [docs/작업 기록.md](docs/작업%20기록.md)에 있어요.

## 폴더

```
core/                 모든 공연이 같이 쓰는 파일 — 고치면 모든 공연에 한 번에 반영돼요
  index.html app.js music.html practice.html cuesheet.html scriptlib.js sw.js
  apps-script/Code.template.gs   Apps Script 본체 (공연 설정 3줄만 빈칸)
shows/<공연>/         그 공연만의 파일
  show.js             공연 이름·색·넘버·큐대사·저장소 이름 앞말·노션 설정
  config.js           이 공연의 Apps Script 주소와 시트 주소
  staging.html        동선·대본 정리본
  manifest.webmanifest, icon-*.png, apple-touch-icon.png, hub-guide.html, practice-guide.html, README.md
site/index.html       첫 화면 (공연 목록)
site/new-show.html    새 공연 만들기 도구
docs/                 작업 기록 (사이트에는 안 올라가요)
tests/                내 컴퓨터에서 확인하기 — 가짜 Apps Script 서버·가짜 데이터·자동 점검 (tests/README.md)
CLAUDE.md             새 Claude 세션이 이어서 작업할 때 읽는 안내
tools/build.js        core + shows → _site (사이트 완성본)
.github/workflows/pages.yml   올릴 때마다 GitHub가 build.js를 돌려서 사이트에 올려요
```

`shows/<공연>/`에 core와 같은 이름의 파일을 넣으면 그 공연만 그 파일을 써요 (예외가 필요할 때만).

## 고치고 올리기

```
git add 바꾼파일들
git commit -m "무엇을 고쳤는지"
git push
```

올리면 1~2분 뒤 사이트에 반영돼요. 저장소의 **Actions** 탭에서 "사이트 만들기"가 초록색 ✓이면 성공, 빨간색 ✗이면 눌러서 ❌ 줄을 보면 이유가 한국어로 나와요.

- 동선·대본 정리본 바꾸기: `shows/<공연>/staging.html` 바꾸고, `core/app.js`의 `STAGING_V` 숫자를 1 올리기
- 공통 기능 고치기: `core/` 파일 → 모든 공연에 반영
- Apps Script 고치기: `core/apps-script/Code.template.gs`를 고쳐 올리면, 각 공연 허브 홈에 **⚙️ Apps Script 업데이트가 있어요**가 떠요. 눌러서 나오는 안내(`<공연>/apps-script-update.html`)대로 복사 → 붙여넣기 → 배포 관리 → ✏️ → 새 버전. 다 되면 안내가 사라져요.

## 새 공연 추가

**https://hyeonggyuk.github.io/if-musical/new-show.html** 에서 공연 이름·색·정리본을 넣으면 `shows/<폴더>` 파일, 데이터 시트, 설정 순서를 zip으로 만들어 줘요.
zip의 `shows/<폴더>`를 저장소 `shows/` 안에 넣고 올리면 첫 화면에 자동으로 나와요.

직접 만들 때는 `shows/` 안에 새 폴더(영어 소문자, 예: `rent`)를 만들고 위 파일들을 넣어요.
`show.js`의 `store`는 공연마다 달라야 해요 (예: `'rent-'`). 한 번 정하면 바꾸지 마세요 — 팀원 폰의 연습 기록을 못 찾게 돼요.

## 지켜야 할 것

- 악보·음원(mp3, pdf)은 저작권 자료라 이 저장소에 올리지 않아요. 구글 드라이브에만 둬요. (올리면 사이트 만들기가 멈춰요)
- 노션 토큰(ntn_…)은 Apps Script의 스크립트 속성 NOTION_TOKEN에만 넣어요. 여기엔 절대 넣지 마세요.
- `git add .` 대신 바꾼 파일 이름을 하나씩 적어 주세요.

## 예전 주소

`kinkyboots-hub`, `someday-hub` 저장소는 공연이 끝날 때까지 그대로 둬요. 같은 시트·Apps Script를 쓰기 때문에 어느 주소로 들어와도 내용은 같아요.
공연 뒤에 예전 주소를 새 주소로 자동으로 넘기는 파일로 바꿀 예정이에요.
