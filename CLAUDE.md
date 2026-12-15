# CLAUDE.md — bakerydemo 현대화 (2022 → 현행)

이 파일은 이 저장소에서 켠 Claude가 가장 먼저 읽는 작업 규칙이다. 한국어로 답한다. 코드 식별자·명령은 원문 그대로 쓴다.

---

## 0. 자원 맥락 (확인일 2026-12-15)

| 항목 | 값 | 작업에 주는 영향 |
|---|---|---|
| OS | Windows 11 Home 10.0.26200 | 경로 구분자 `\`. PowerShell이 기본 셸, Git Bash도 가능. 명령은 셸에 맞게 쓴다 |
| CPU | i7-1165G7, 4코어 8스레드 | 테스트 병렬은 최대 4 프로세스 |
| 메모리 | 총 15.7GB, 작업 중 여유 약 3GB까지 내려감 | 개발 서버·테스트·브라우저 자동화를 동시에 여러 개 띄우지 않는다 |
| 디스크 | `D:` 여유 약 428GB | 용량 문제 없음. 단 `.tools/`가 338MB이니 저장소에 넣지 않는다 |
| 시스템 Python | 3.12 (`C:\Python312`) | 시스템 Python은 건드리지 않는다 |
| 키트 Python | `.tools/python/`의 3.10.22, 3.12.16 | 원본 앱=3.10.22, 목표 판=3.12.16 |
| 도구 | git 2.38.1, gh 2.106.1, Claude Code 2.1.347 | gh는 `shootdoriking` 계정으로 로그인됨 |
| 원격 | `origin` = github.com/shootdoriking/Modernize (**PUBLIC**) | 푸시하는 모든 것이 공개된다 |
| 개발 서버 | `.\.venv\Scripts\python.exe manage.py runserver 8040` | 항상 127.0.0.1. 0.0.0.0 금지 |
| DB | SQLite `bakerydemodb` (git 무시) | 작업본. 지우거나 덮어쓰기 전에 사본을 만든다 |

## 1. 현황 · 문제 · 목표

**현황**: 2022년에 멈춘 Wagtail 사이트. Wagtail 2.16.3 · Django 4.0.10 · Python 3.10 · jQuery 1.12.4 · Bootstrap 3.3.7. 테스트 0개. 기준 커밋 `e6ce35a`, 태그 `legacy-start`(원본 그대로).

**문제 (사슬로 이어져 있다)**
| 문제 | 이 사이트의 예 |
|---|---|
| 보안 취약점 | 설치된 판에 알려진 취약점 100건 넘게(2026-12-05 기준), 절반이 Pillow |
| 묶인 의존성 | Wagtail 2.16이 Pillow를 10 미만으로 묶고, Pillow 9.5에는 Python 3.12용 설치 파일이 없다 |
| 지원 끝난 프런트 | 모바일 메뉴 접기가 jQuery 1.12.4 · bootstrap.js 3.3.7에 기댄다 |
| 테스트 0개 | 올리다 깨져도 무엇이 깨졌는지 알려 줄 것이 없다 |

→ 보안 때문에 올려야 하는데 의존성이 묶여 하나씩 못 올리고, 올리다 깨져도 모른다.

**목표**: Wagtail 8.1 · Django 6 · Python 3.12. 유저가 쓰는 기능은 그대로.

**해결 방향 (이 순서를 바꾸지 않는다)**
1. **기능을 먼저 고정한다** — 올리기 전에 기능 중심 테스트를 만든다. 기대값은 *지금 사이트가 실제로 내는 결과*다.
2. **목표 판으로 한 번에 올린다** — 새 가상환경에 목표 판을 설치하고 테스트가 모두 통과할 때까지 *코드를* 고친다. **테스트와 기대값은 고치지 않는다.**
3. **돌아갈 기준점을 남긴다** — 올리기 전에 테스트를 커밋하고 DB를 복사해 둔다. 막히면 여기로 돌아와 판을 나눠 올린다.

**완료 조건 (넷 모두 참이어야 끝)**
| 조건 | 확인 방법 |
|---|---|
| Wagtail 8.1 · Django 6 · Python 3.12로 돈다 | 설치된 판 목록(`pip list`) |
| 유저가 쓰는 기능이 그대로다 | 기능 테스트 전부 통과 + 화면이 원본과 같다 |
| 외부 연동 API 응답과 DB 데이터가 그대로다 | 같은 테스트, 페이지·이미지 수 비교 |
| 기준점과 올린 결과가 커밋되어 있다 | `git log` · `git status` |

## 2. 응답 · 보고 · 문서 · 테스트 체계

### 2-1. 응답 형식 (매번)
1. **두괄식 3줄**을 맨 앞에 쓴다: ① 결론/결과 ② 근거 한 줄 ③ 다음 행동 또는 내게 필요한 결정.
2. 그 아래 **「반드시 파악할 내용」** 항목을 따로 둔다. 각 항목은 「무엇 — 왜 중요한가 — 내가 할 일」로 쓴다. 해당이 없으면 「없음」이라고 쓴다. 다음은 반드시 여기에 넣는다: 되돌리기 어려운 작업, 공개되는 것, 비용·용량, 지시와의 충돌, 내가 가정한 것.
3. 그 아래에 단계별 설명을 쓴다. 한 단계 = 한 일 = 한 줄 결과.

### 2-2. 작업 단위와 보고
- 작업은 **계획 → 실행 → 검증 → 보고** 순서로 한다. 계획이 파일을 바꾸거나 외부로 나가는 것이면 실행 전에 한 번 보고한다.
- 보고에는 반드시 넣는다: 바꾼 파일 목록, 실행한 명령과 결과(실패는 출력 끝부분 그대로), 통과/실패 수, 남은 일.
- 해 보지 않은 것을 했다고 쓰지 않는다. 건너뛴 단계는 건너뛰었다고 쓴다.
- 같은 실패가 3번 되풀이되면 멈추고, 한 일과 실패한 명령을 보고한다.

### 2-3. md 파일 작성 체계
- 위치: `docs/`. 파일명 `YYYY-MM-DD-주제.md`. 주제당 파일 하나.
- 머리: 제목 · 날짜 · 상태(초안/확정) · 관련 커밋.
- 종류: `docs/decisions/`(결정 기록: 무엇을·왜·대안), `docs/reports/`(단계 보고), `docs/baseline/`(기준값 기록).
- 비밀(토큰·키·비밀번호)과 개인 정보는 md에도 쓰지 않는다. 이 저장소는 공개다.
- 새 md를 만들기 전에 같은 주제의 기존 파일이 있는지 보고, 있으면 고친다.

### 2-4. 테스트 설계
- 도구: Django 내장 테스트(`manage.py test`). 판이 바뀌어도 그대로 도는 것을 우선한다. 추가 라이브러리가 필요하면 먼저 묻는다.
- 위치: `bakerydemo/tests_e2e/`(도메인별 모듈: `test_pages` · `test_content` · `test_api_admin_data`). 기준값 파일은 `bakerydemo/tests_e2e/golden/*.json`(원본 서버에서 기록, 수정 금지).
- 층별 범위
  | 층 | 대상 | 기대값 출처 |
  |---|---|---|
  | 화면 | 홈 · 블로그 · 빵 · 매장 목록과 상세 · 검색 · 404 | 원본 서버(8040)의 실제 응답(상태코드 · 핵심 텍스트 · 링크 수) |
  | API | `/api/v2/pages/` · `images/` · `documents/` 응답 구조와 건수 | 원본 서버 응답을 JSON으로 저장 |
  | 데이터 | 페이지 수 · 이미지 수 · 마이그레이션 적용 상태 | 올리기 전 DB 집계 |
  | 관리자 | 로그인 화면 · 페이지 목록이 열린다 | 원본 서버 응답 |
  | 프런트 | 모바일 메뉴 접기가 동작한다 | 수동 확인 또는 브라우저 자동화(도입 전 묻는다) |
- 기대값을 만드는 방법: **원본(2022) 환경에서 먼저 실행해 기록**하고, 그 값으로 테스트를 쓴다. 목표 판에서 값을 보고 기대값을 맞추지 않는다.
- 테스트는 `bakerydemodb`를 건드리지 않는다(Django가 테스트 DB를 따로 만든다). 데이터 집계 비교는 읽기 전용으로 한다.
- 올리기 시작하기 전 상태: 테스트 전부 통과(원본 환경) + 커밋 + DB 사본 생성.

## 3. 프로젝트 경로 구조도

```
D:\lab\modernize\                 ← 키트 루트 (git 저장소 아님)
├─ README.md · setup.md · BUILD.txt   키트 설명·설치 명세 (수정 금지)
├─ setup\                             셋업 스크립트 (수정 금지)
├─ .tools\                            uv · Python 3.10/3.12 · 캐시 (git 밖, 지우지 않는다)
├─ optional-skills\                   선택 스킬 (필요할 때만)
└─ bakerydemo\                    ← 작업 저장소 (Claude는 여기서 켠다)
   ├─ CLAUDE.md                       이 파일
   ├─ manage.py · setup.cfg
   ├─ requirements\ (base · production)  의존성 정의
   ├─ Dockerfile · docker-compose.yml · Procfile · app.json   배포 설정
   ├─ bakerydemo\
   │  ├─ settings\ (base · dev · production)
   │  ├─ base\       공통 모델 · 블록 · 템플릿태그 · load_initial_data
   │  ├─ blog\ · breads\ · locations\   페이지 모델 + 마이그레이션
   │  ├─ search\     검색 뷰
   │  ├─ api.py · urls.py · wsgi.py
   │  ├─ templates\  HTML 36개
   │  └─ static\     CSS · JS · 폰트 · 이미지 (jQuery 1.12 · Bootstrap 3 포함)
   ├─ docs\                           (만들 예정) decisions · reports · baseline
   │  └─ traceability\                features.json · tests.json · vocabulary.json (§5)
   │  (bakerydemo\bakerydemo\ 안)
   │  ├─ tests_harness\   ids · base · asserts · golden · record_golden
   │  │                   · check_traceability · select_tests · selftest_harness (§5-4, §6)
   │  └─ tests_e2e\       test_*.py + golden\(pages · api · data .json)
   ├─ .venv\                          원본 앱 (Py 3.10.22) — 기준 환경, 건드리지 않는다
   ├─ .venv-target\                   (만들 예정) 목표 판 (Py 3.12) — git 무시됨(.venv*/)
   └─ bakerydemodb                    작업본 SQLite (git 무시)
```

규칙: 앱 코드는 `bakerydemo/bakerydemo/`, 테스트는 앱 안의 `tests/`, 문서는 `docs/`, 임시 산출물은 저장소 밖(스크래치)에 둔다. 새 최상위 폴더는 만들기 전에 묻는다.

## 4. 제약과 공통 기준

### 4-1. 반드시 역질문하는 경우 (추측해서 진행하지 않는다)
- 지시가 **모호**하거나, 지시끼리 · 지시와 이 파일이 **충돌**하면 → 작업을 멈추고 나에게 묻는다. 질문은 「무엇이 충돌하는지 + 선택지 2~3개 + 추천 하나」로 쓴다.
- 이 파일에 없는 결정(새 라이브러리, 새 폴더, 테스트 도구 변경)이 필요할 때.
- 기대값을 바꿔야만 테스트가 통과하는 것처럼 보일 때 → **바꾸지 말고** 묻는다.
- 완료 조건 하나가 다른 하나와 양립하지 않을 때.

### 4-2. 하지 않는 것 (먼저 허락받는 것)
- `git commit` · `git push` · 태그 — 내가 요청할 때만. 푸시는 공개 저장소로 나가니 직전에 내용을 다시 보고한다.
- 태그 `legacy-start` 이동·삭제, 강제 푸시(`--force`), 이력 재작성.
- `bakerydemodb` · `.venv` 삭제·덮어쓰기(사본 없이).
- 키트 밖 변경: 전역 git 설정, 환경 변수, 레지스트리, 시스템 Python, 관리자 권한.
- `.tools/` · `setup/` · 키트 루트 문서 수정.
- 서버를 0.0.0.0에 띄우기. 같은 포트(8040)에 서버가 이미 있으면 새로 띄우지 않고 알린다.
- 내가 띄우지 않은 프로세스 종료.

### 4-3. 보안 기준
- 푸시 전 점검을 매번 한다: 시크릿 패턴 검색, 추적 파일 목록, `.gitignore` 확인. 결과를 보고에 쓴다.
- 현재 코드의 `SECRET_KEY` · `GOOGLE_MAP_API_KEY`는 Wagtail 공식 데모의 공개 값이다. 운영에 쓰지 않는다. 설정은 환경변수로 읽는 방향으로만 바꾼다(올리는 작업 범위 안에서, 묻고 진행).
- 토큰·키·`.env`·DB·업로드 미디어는 커밋하지 않는다.

### 4-4. 코드 변경 기준
- 변경은 작게, 이유와 함께. 목표 판으로 올릴 때를 빼고는 기능을 바꾸지 않는다.
- 새 코드와 변경 사항에는 테스트를 붙인다. 테스트 없이 「동작할 것이다」라고 쓰지 않는다.
- 기능 변경이 없는 정리(포맷·리네임)는 올리기 작업과 섞지 않는다.

### 4-5. 보고 기준
- 사실과 추정을 구분한다. 확인한 것은 확인 방법과 함께, 추정은 「추정」이라고 쓴다.
- 실패·경고·건너뜀을 숨기지 않는다. 출력은 줄여 쓰되 핵심 줄은 그대로 인용한다.

## 5. 프로젝트 공통 컨벤션 (ID 체계)

### 5-1. ID 형식
- 기능 ID: `F-{DOMAIN}-{NNN}` (예: `F-BLOG-001`)
- 테스트 ID: `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}` (예: `T-BLOG-001-FUNC-001`) — 앞의 `{DOMAIN}-{NNN}`은 주 검증 대상 기능 ID와 같다.
- 대문자 영문 + **3자리 고정 숫자**(001~999). 소문자·공백·자릿수 변경은 형식 위반이다.
- 고유성: 저장소 안에서 유일. **리팩터링·파일 이동·함수명 변경에도 ID는 유지**하고, **삭제된 ID는 재사용하지 않는다**(레지스트리에 `retired`로 남긴다).

### 5-2. 용어 사전 (초안 — 내 승인 전에는 새 값을 쓰지 않는다)
| DOMAIN | 의미 | 주 대상 코드 |
|---|---|---|
| HOME | 홈 화면 | `base` (HomePage) |
| BLOG | 블로그 목록·상세 | `blog` |
| BREAD | 빵 목록·상세 | `breads` |
| LOC | 매장 목록·상세·지도 | `locations` |
| SEARCH | 검색 | `search` |
| PAGE | 일반·갤러리·폼 페이지, 푸터, 메뉴 | `base` |
| API | 외부 연동 API(`/api/v2/`) | `api.py` |
| ADMIN | 관리자 화면 | wagtail admin, `wagtail_hooks.py` |
| DATA | DB 데이터·마이그레이션 | 모든 앱 `models` · `migrations` |
| FRONT | 모바일 메뉴 등 브라우저 동작 | `static/js`, `templates` |
| ENV | 판·의존성·설정 | `requirements/`, `settings/` |

| TYPE | 의미 |
|---|---|
| FUNC | 기능 동작(유저가 보는 결과) |
| INT | 연동·통합(앱 간, API, DB) |
| REG | 회귀(원본과 같은 결과인지) |
| PERF | 성능 |

새 DOMAIN·TYPE이 필요하면 **내게 먼저 묻는다**(4-1).

### 5-3. 레지스트리와 매핑 (단일 진실 원천)
- 기능 목록: `docs/traceability/features.json` — `id · name · domain · status(active/planned/retired) · sources(경로 목록) · spec(체크리스트 문구)`
- 테스트 목록: `docs/traceability/tests.json` — `id · type · status · covers(기능 ID 목록) · path`(저장소 루트 기준)
- 한 테스트가 여러 기능을 검증하면 `covers`에 모두 적는다(다대다). 반대 방향 조회는 하네스가 만든다.
- 모든 테스트 코드는 데코레이터로 ID를 선언한다: `@test_id("T-BLOG-001-FUNC-001", covers=["F-BLOG-001"])`. 이 선언이 있어야 ID가 함수명·파일 위치와 분리된다.
- 기능·테스트를 추가·변경·삭제할 때 **같은 작업 안에서** 두 json을 갱신한다. (형식은 JSON이다: PyYAML이 없고 새 의존성을 늘리지 않기 위해서다. `planned` = 아직 테스트를 쓰지 않은 기능으로 누락 검사에서 제외) 갱신 없이 보고하지 않는다.

### 5-4. 자동 검증 하네스 (구축 대상)
- 위치: `bakerydemo/tests_harness/check_traceability.py` (저장소 루트에서 `.\.venv\Scripts\python.exe bakerydemo\tests_harness\check_traceability.py`. Django 없이 단독 실행, Python 3.10·3.12 모두 동작). 검증기 자체 점검: `selftest_harness.py`.
- 검사 항목(하나라도 실패하면 비정상 종료):
  1. **형식 위반** — 5-1 정규식 불일치
  2. **ID 중복** — 기능·테스트 각각, 코드 안 선언과 json 모두
  3. **누락** — 기능에 테스트 0개(active), 테스트에 `covers` 없음, 코드에 선언 없는 json 항목·json에 없는 선언, 코드와 json의 covers·경로 불일치
  4. **끊어진 참조** — `covers`·`sources`가 없는 ID·경로를 가리킴
  5. **ID 재사용** — `retired` ID가 다시 active로 나타남
  6. **사전 위반** — 용어 사전에 없는 DOMAIN·TYPE
- 하네스는 테스트 실행 전·커밋 전·최종 통합 전에 돈다. 하네스 실패 상태에서 테스트 통과를 보고하지 않는다.

## 6. 테스트 표준 (기능 ID 기반)

설명 대상은 나이다. 새 표준을 쓰거나 바꿀 때는 이 절을 근거로 「무엇을 어떻게 했는지」를 두괄식 보고에 포함한다.

### 6-1. 기능 명세 체크리스트 → 기능 ID
- 코드베이스(모델·URL·템플릿·API)에서 유저가 쓰는 기능을 뽑아 체크리스트로 만든다. 한 기능 = 한 줄 = 관측 가능한 결과 하나(예: 「블로그 목록은 최신순으로 보인다」).
- 줄마다 기능 ID를 부여해 `features.json`에 적고 `sources`를 채운다. 기능을 못 정하는 코드는 임의로 정하지 않고 묻는다.
- 새 테스트는 기능 ID가 먼저 있어야 쓸 수 있다.

### 6-2. Given–When–Then, 관측 가능한 결과만
- 모든 기능 테스트는 세 구역을 주석으로 구분한다: `# Given`(데이터·상태) → `# When`(요청·동작 한 번) → `# Then`(결과 검증).
- 검증은 **외부에서 보이는 것**만 한다: HTTP 상태코드, 응답 본문의 텍스트·링크, API JSON, DB 집계 건수, 리다이렉트.
- 하지 않는 검증: 내부 함수 호출 여부, private 메서드, 템플릿 변수 이름, 쿼리 수 등 구현 방식(PERF 유형은 예외로 별도 기준을 둔다).
- When은 하나. 여러 동작이 필요하면 테스트를 나눈다.

### 6-3. 공통화 (중복 최소화)
- 위치: `bakerydemo/bakerydemo/tests_harness/` 아래 한 곳에 모은다.
  | 모듈 | 역할 |
  |---|---|
  | `ids.py` | `@test_id` 데코레이터(ID 선언 + Django 태그) |
  | `base.py` | `BakeryTestCase`: fixture 적재·임시 MEDIA_ROOT·기준값 비교(`assert_pages_match_golden`, `assert_api_matches_golden`) |
  | `asserts.py` | 화면 사실 추출(`page_facts`), 프런트 계약(`frontend_contract`), API 정규화 |
  | `golden.py` · `record_golden.py` | 기준값 읽기/쓰기, 원본 서버(8040)에서 기록(읽기 전용 GET, 덮어쓰기는 `--force`) |
- 테스트 파일 안에서 같은 준비·검증 코드를 두 번 쓰게 되면 공통 모듈로 옮긴다.

### 6-4. 매개변수화 (확장 = 데이터 추가)
- 같은 기능의 케이스 확장은 **테스트 함수를 복사하지 않고** 입력·기대 결과 표에 행을 더한다.
- 방식: Django `subTest` + 데이터 표(`tests/golden/*.json` 또는 모듈 상단 리스트). 각 행은 `case_id`(예: `blog-list-page2`)를 가져 실패 시 어느 행인지 보인다.
- `parameterized` 같은 외부 라이브러리는 4-1에 따라 먼저 묻는다.
- 행을 추가해도 테스트 ID는 늘지 않는다. 검증 관점이 다르면(예: FUNC와 REG) 새 테스트 ID를 쓴다.

### 6-5. 변경 영향 기반 선별 실행
- 의존 사슬: `기능(sources) ↔ 소스 파일`, `테스트(covers) ↔ 기능`. 두 json으로 소스 경로 → 기능 → 테스트를 찾는다.
- 평소: 변경 파일(`git diff --name-only`)에서 영향받는 기능을 구하고 그 테스트만 실행한다. 태그로도 돌릴 수 있게 `@test_id`가 태그를 붙인다(`manage.py test --tag F-BLOG-001`).
- 선별 도구: `tests_harness/select_tests.py`(`--files a b` · `--all`). 선별이 비면(매핑 없는 파일을 바꿨다) 전체로 돌리고 매핑 누락을 보고한다.
- **전체 회귀는 최종 통합 시에만**: 목표 판으로 올린 뒤 완료 조건 확인 단계, 커밋·푸시 직전. 평소 작업에서는 돌리지 않는다(메모리 3GB 여유, 0번 항목).
- 보고에는 「선별 실행 N개 / 전체 M개 중」, 영향 기능 ID 목록을 적는다.

## 7. 테스트 운영 명령 (구축 완료분)

| 목적 | 명령(저장소 루트 `bakerydemo\`, 원본 환경) |
|---|---|
| ID 추적성 검증 | `.\.venv\Scripts\python.exe bakerydemo\tests_harness\check_traceability.py` |
| 영향 테스트 선별 | `.\.venv\Scripts\python.exe bakerydemo\tests_harness\select_tests.py` (출력된 `명령:` 실행) |
| 전체 회귀(최종 통합 시만) | `.\.venv\Scripts\python.exe manage.py test bakerydemo.tests_e2e --noinput` |
| 원본 기준값 기록(최초 1회) | 원본 서버 기동 후 `.\.venv\Scripts\python.exe -m bakerydemo.tests_harness.record_golden` |

- 순서: 코드 수정 → 추적성 검증 → 선별 테스트 → (최종) 전체 회귀.
- 기준값은 **원본(Wagtail 2.16 · Django 4.0)에서만** 기록한다. 목표 판에서 `--force`로 다시 기록하지 않는다(§4-1).
- 테스트 DB는 fixture(`base/fixtures/bakerydemo.json`)를 `load_initial_data`로 적재해 만든다. 작업본 `bakerydemodb`는 쓰지 않는다.
- 알려진 한계: 모바일 메뉴의 **실제 접힘 동작**(F-FRONT-001)은 마크업 계약만 자동 검증한다. 브라우저 확인은 도입 여부 결정 대기.
