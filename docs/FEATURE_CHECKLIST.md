# 기능 중심 체크리스트 (FEATURE_CHECKLIST)

- 날짜: 2026-12-15 · 상태: **초안(사용자 검토 대기)** · 기준: 태그 `legacy-start` 판 동작 + 커밋 `06c2ffb`
- 대상: Wagtail 2.16.3 · Django 4.0.10 · Python 3.10 (원본). 목표: Wagtail 8.1 · Django 6 · Python 3.12
- 작성 방법: 기능·확장성·보안 3관점 서브 에이전트를 병렬로 돌려 분석하고 종합했다. 핵심 의심 동작 2건(S-1, S-3)은 종합자가 직접 재확인했다.
- **이 단계에서 하지 않은 것**: 테스트 데이터 생성, 테스트 코드 작성, 소스 변경, `features.json`·`tests.json` 갱신.
- 표기: **[관측]** 원본 서버(8040) GET 또는 DB 읽기 전용 조회로 확인 · **[코드]** 코드를 읽고 판단 · **[미확인]** 확인하지 못함 · **[의심 S-n]** 기존 버그로 의심되는 동작(§6)

---

## 0. 먼저 읽을 내용

**3줄 요약**
1. 기능 **59개**를 11개 도메인으로 분류했다. 기존 ID 24개는 그대로 유지하고 35개를 새로 부여했다(§2).
2. 모든 기능에 사전 조건·입력·행동·기대 결과·검증 데이터·케이스(정상/경계/직전·직후/비정상/누락/권한·상태)를 적었다. 기대 결과는 원본에서 관측한 값이다.
3. 기존 버그로 의심되는 동작 **27건**은 기능 본문과 분리해 §6에 모았다. 이 중 **S-1(공백 검색어 500)** 과 **S-3(화·목요일 `is_open` 항상 거짓)** 은 직접 재현했다.

**반드시 파악할 결정 (§9에 선택지)**
- 버그로 의심되는 동작을 테스트에 **어떻게 고정할지** 정해야 한다. 원본 그대로 고정하면 목표 판에서 버그가 고쳐질 때 테스트가 실패한다.
- 현재 DB에는 **비공개·예약 게시 페이지, 문서, 리비전, 폼 제출 외 다수가 0건**이다. 이 영역은 관측이 불가능해서 팩토리 데이터가 있어야 검증할 수 있다.

---

## 1. 분석 방법과 관점별 결과

| 관점 | 본 것 | 핵심 결과 |
|---|---|---|
| 기능 | 모델·템플릿·라우팅·훅·블록·API를 읽고 서버에 GET으로 확인 | 기능 후보 53개, 연계 9건, 의심 19건 |
| 확장성 | 모델 제약, 데이터 의존 순서, fixture 구조, 경계 수치, 환경 변형, 이관 민감 지점 | 의존 그래프, 경계값 근거표, 공통 데이터 세트·팩토리 설계 |
| 보안 | 역할·권한 매트릭스, 입력 검증, 노출, 헤더·설정, GET 부작용 | 유지해야 할 보안 동작 목록, 의심 11건, 의존성 항목 |

세 결과는 서로 일치했다(예: 공백 검색어 500, API `limit` 최대 20, Site 포트 8000 하드코딩). 세 관점이 다르게 말한 부분은 아래처럼 정리했다.
- 홈 추천 섹션의 노출 개수: 모델 `help_text`는 3/3/6이고, 템플릿이 실제로 자르는 개수는 **4/3/6**이다. 템플릿 값을 기준으로 삼고 불일치는 S-17에 기록했다.

**분석 과정에서 생긴 부작용(공개)**: `/search/?q=…`는 읽기 요청인데도 `Query.add_hit()`로 작업본 DB(`bakerydemodb`)에 검색 기록을 쓴다. 이 때문에 원본 3건에 13건이 추가됐다(id 4~16). 페이지·이미지·사용자 데이터와 테스트 결과에는 영향이 없다. 정리 여부는 §9에서 결정한다.

---

## 2. 분류 체계와 ID

### 2-1. 분류 기준 (화면 · 역할 · 도메인 · 행동 · 데이터 흐름)
| 축 | 값 |
|---|---|
| 화면 | 홈, 일반/갤러리/폼 페이지, 블로그(목록·상세·태그), 빵(목록·상세), 매장(목록·상세), 검색, 관리자, API, 사이트맵, 오류 화면 |
| 사용자 역할 | **익명 방문자**, **관리자(슈퍼유저)**, 편집자·모더레이터(그룹 권한, 데이터에는 있으나 **로그인 관측 불가**), **시스템**(API 클라이언트, 색인, 적재 명령) |
| 업무 도메인 | HOME · PAGE · BLOG · BREAD · LOC · SEARCH · API · ADMIN · DATA · FRONT · ENV (CLAUDE.md §5-2 사전 그대로) |
| 사용자 행동 | 열람, 이동(링크·리다이렉트), 검색, 제출(폼), 로그인, 조회(API) |
| 데이터 처리 흐름 | 읽기 전용 화면 / 입력 검증을 거치는 요청 / 상태 변경(제출·로그인·검색 기록) / 환경(설정) 의존 |

보안 항목은 새 DOMAIN을 만들지 않고 해당 도메인(ADMIN·API·ENV 등)에 넣었다. 카드에는 **`관점`** 태그(기능/확장/보안)를 붙였다. `SEC` 도메인이 필요하면 §9에서 결정한다.

### 2-2. ID 규칙 점검 (CLAUDE.md §5-1)
- 형식 `F-{DOMAIN}-{NNN}`, 대문자 영문 + 3자리 숫자, DOMAIN은 사전 11개만 사용했다.
- **기존 ID 24개는 의미를 유지**하고 그대로 쓴다. 범위를 좁혀야 하는 기존 ID(SEARCH-001, ADMIN-001 등)는 카드에 `범위 조정`으로 표시했고, 나머지 동작은 새 ID로 분리했다.
- 삭제·재사용한 ID는 없다.
- 레지스트리(`features.json`)에는 아직 반영하지 않았다. 반영 계획은 §8-4.

### 2-3. 도메인별 기능 수
| 도메인 | 기존 | 신규 | 합계 | 도메인 | 기존 | 신규 | 합계 |
|---|---|---|---|---|---|---|---|
| HOME | 1 | 1 | 2 | ADMIN | 2 | 5 | 7 |
| PAGE | 6 | 5 | 11 | DATA | 2 | 4 | 6 |
| BLOG | 3 | 1 | 4 | FRONT | 1 | 0 | 1 |
| BREAD | 2 | 1 | 3 | ENV | 1 | 6 | 7 |
| LOC | 2 | 3 | 5 | **합계** | **24** | **35** | **59** |
| SEARCH | 1 | 4 | 5 | | | | |
| API | 3 | 5 | 8 | | | | |

---

## 3. 데이터 구축 설계 (공통)

### 3-1. 기능별 데이터 구축 흐름 (4단계)
```
① 초기 상태 설정 ─ ② 사전 데이터 생성 ─ ③ 입력 데이터 구성 ─ ④ 기대 결과 정의
 (사이트·설정·시각)   (페이지 트리·마스터)    (요청·폼·파라미터)    (원본 관측값/규칙)
```
| 단계 | 하는 일 | 재사용 단위 |
|---|---|---|
| ① 초기 상태 | Locale·Root·Site(hostname)·설정 override·시각 고정·임시 `MEDIA_ROOT` | `S0` |
| ② 사전 데이터 | 이미지·컬렉션·마스터(Country 등)·페이지 트리·태그·저자·영업시간 | `S1`, `S2`, 경계 세트 `B-*` |
| ③ 입력 구성 | URL·쿼리·폼 본문·로그인 사용자·HTTP 메서드 | 케이스 표(case_id 포함) |
| ④ 기대 정의 | 원본 환경에서 **먼저 실행해 기록**한 값(기준값) 또는 코드의 규칙 | `golden/*.json`, 규칙 표 |

### 3-2. 데이터 흐름 유형 (카드의 `데이터` 줄이 참조)
| 유형 | 설명 | 필요한 구성 |
|---|---|---|
| **DF-A** 읽기 화면 | GET으로 화면·JSON 확인 | S0~S2 + 페이지 트리, 기준값 |
| **DF-B** 경계 생성 | 건수·정렬·쪽 나눔 경계 | `B-*` 세트(팩토리로 N건 생성) |
| **DF-C** 입력 검증 | 쿼리·폼·경로 파라미터의 정상/비정상 | 케이스 표(parameterized) |
| **DF-D** 권한 | 익명/관리자/그룹별 응답 | 사용자·그룹·권한 생성, 로그인 클라이언트 |
| **DF-E** 시간 의존 | 현재 시각에 따라 달라지는 동작 | 시각 고정 지점(`bakerydemo.locations.models.datetime`) |
| **DF-F** 환경 변형 | DEBUG·검색 백엔드·설정 override | `override_settings`, 환경별 실행 |

### 3-3. 공통 데이터 세트 (재사용 단위)
| 세트 | 내용 | 쓰는 기능 |
|---|---|---|
| `G-0` 현재 fixture 전체 | `base/fixtures/bakerydemo.json` 252개 객체(페이지 31, 이미지 37, 빵 11, 블로그 6, 매장 6 …) | **기존 회귀 테스트 24개**(기준값과 1:1, 변경 금지) |
| `S0` 최소 사이트 | Locale(en), Root, HomePage(필수 `hero_text`·`hero_cta`), Site(`testserver`) | 거의 모든 기능의 기반 |
| `S1` 표준 트리 | S0 + 빵·블로그·매장 인덱스, 일반·갤러리·폼 페이지 각 1, `show_in_menus` 조합 | 메뉴·브레드크럼·홈 추천 |
| `S2` 마스터 | Country 3, BreadType 3, Ingredient 3, People 3, Tag 5, Collection 2, 작은 실제 이미지 3장 | 빵·블로그·갤러리 |
| `B-빵` | 빵 0·1·11·12·13·25개, 일부 비공개, `first_published_at` 동률 포함 | BREAD-001, HOME-002 |
| `B-검색` | 일치 결과 0·1·9·10·11·21건 | SEARCH-001·004 |
| `B-API` | 페이지 19·20·21·41건, `limit` 20/21/0/-1 | API-004·006 |
| `B-태그` | 태그 없는 글, 1개 글, 공유 태그, 하이픈·한글 태그, 비공개 글에만 붙은 태그 | BLOG-003 |
| `B-매장` | 7요일 전부/일부, `closed`, 시간 null, 개장>폐장, 요일 중복, 위경도 유효·무효 목록 | LOC-003~005 |
| `B-폼` | 필드 유형 13종, required on/off, `to_address` 비움 | PAGE-004 |
| `B-상태` | live/비공개/예약(`go_live_at`·`expire_at`), 홈 추천 대상이 비공개인 경우 | DATA-005, HOME-002, API-007 |

### 3-4. 의존 관계와 생성 순서 (팩토리 설계 근거)
```
Locale(en) → Root(depth 1) → HomePage(depth 2) + Site(root_page=Home)
Collection → Image(실제 파일 필요) ─┐
Country · BreadType · BreadIngredient · Tag · People(image) ┤
Home.add_child → BreadsIndex · BlogIndex · LocationsIndex · Standard · Gallery · Form
  BreadsIndex.add_child(BreadPage: origin·bread_type·ingredients·image)
  BlogIndex.add_child(BlogPage) + BlogPeopleRelationship(People) + tags
  LocationsIndex.add_child(LocationPage) + LocationOperatingHours × 요일
  FormPage + FormField
Home.featured_section_N / hero_cta_link → 위 페이지 (생성 후 연결, 순환 회피)
FooterText 1건 · reindex()(검색 테스트 직전)
```
- 페이지는 반드시 `parent.add_child(instance=...)`로 만든다(`Page.objects.create`는 트리 경로가 깨진다).
- 이미지는 DB 행만으로 부족하고 **원본 파일이 있어야** 렌디션이 생성된다 → 임시 `MEDIA_ROOT` 사용(현 하네스가 이미 적용).
- 검색은 색인(`update_index`)이 선행되어야 한다. `loaddata`는 raw 저장이라 색인이 자동으로 안 된다[코드 추정].
- 현재 적재 방식(`load_initial_data`)은 "전부 아니면 전무"라 경계 데이터를 만들 수 없다 → 경계 테스트는 팩토리로 분리한다.

### 3-5. 팩토리 목록 (설계 수준, 코드 아님)
| 팩토리 | 주요 인자 | 의존 |
|---|---|---|
| `make_root_and_home` · `make_site` | 홈 필수 필드, hostname | Locale, Root |
| `make_image` · `make_collection` · `make_person` | 크기, 컬렉션, 이름 | 임시 `MEDIA_ROOT` |
| `make_country/bread_type/ingredient` · `make_tag` | 이름 | 없음 |
| `make_index(kind, parent)` | 유형(빵/블로그/매장) | 홈 |
| `make_bread` | 인덱스, 출신, 종류, 재료, `first_published_at`, `live` | 인덱스, 마스터 |
| `make_blog` | 인덱스, `date_published`, 태그, 저자(기본 1명), `live` | 인덱스, People, Tag |
| `make_location` | 인덱스, `lat_long`, `address`, `hours=[(요일, 개장, 폐장, closed)]` | 인덱스 |
| `make_standard/gallery/form` · `make_form_field` | 부모, 필드 유형·required·choices | 홈, Collection |
| `make_footer` · `link_featured` · `set_hero_cta` | 텍스트, 섹션 번호, 대상 | 홈 + 대상 |
| `bulk_breads(n)` 등 | 경계 세트용 N건 생성 | 위 팩토리 |
| `make_user(role)` · `login_as` | 익명/관리자/편집자/모더레이터 | 그룹·권한 |
| `reindex()` | `update_index` | 모든 객체 후 |

---

## 4. 기능 체크리스트

카드 읽는 법: **관점** · **현재 검증**(기존 테스트 ID 또는 `없음`) · 목적 → 조건·입력·행동 → 기대 결과 → 데이터 → 케이스(예시와 선정 근거).
경로 약칭: 앱 코드 `bakerydemo/bakerydemo/`를 생략하고 `base/models.py:줄`로 쓴다. URL은 사이트 루트 기준.

### 4-1. HOME

#### F-HOME-001 홈 화면 구성 · 관점 기능 · 현재 검증 T-HOME-001-FUNC-001 (골든)
- **목적** 방문자에게 히어로, 프로모, 본문을 보여 준다.
- **조건·입력·행동** 익명, `GET /`.
- **기대** 200. h1 "Welcome to the Wagtail Bakery!", 프로모 제목 "Our most excellent bread", 히어로 CTA "Learn more about Wagtail"이 `/about/`로 링크, `<title>` "Wagtail demo bakery Home", 이미지 14개, 메뉴 6개, 브레드크럼 없음 [관측].
- **데이터** DF-A · `G-0`(기존) / `S1`(신규). `HomePage`: `hero_text`·`hero_cta` Char(255) **필수**, `hero_cta_link` FK(null), `promo_title` Char(255, blank), `promo_text` RichText(null, blank), `body` Stream(blank). `base/models.py:134-283`.
- **케이스**
  - 정상: 위 관측값(기준값 `pages.json['/']`).
  - 누락: `hero_cta_link=None` → CTA 텍스트만 출력(`home_page.html` else 분기) [코드, 미확인]. `promo_*` 3개 모두 비면 프로모 블록 생략 [코드, 미확인]. 홈 `image=None`은 `{% image %}` 오류 가능성 [미확인].
  - 비정상: `hero_text` 빈 값 → `full_clean` 실패(필수 필드).
  - 근거: 필수 필드가 둘뿐이라 누락 케이스를 이 둘 기준으로 나눈다.
- **의심** S-14(`promo_text|safe`).

#### F-HOME-002 홈 추천 섹션 3개 · 관점 기능 · 현재 검증 없음 (HOME-001 골든에 렌더 결과만 포함)
- **목적** 선택한 인덱스 페이지의 자식 페이지를 홈에 소개한다.
- **조건·입력·행동** `featured_section_N`(Page FK) 지정, `GET /`.
- **기대** 각 섹션 = 대상 페이지의 `children()`(live 자식, **트리 순서**) 일부. 섹션1 최대 **4개**(썸네일+제목), 섹션2 최대 **3개**(이미지+제목+소개 15단어), 섹션3 최대 **6개**(이미지+제목) [관측].
  - 섹션1 "Breads": Anadama, Anpan, Appam, Arepa (전체 11개 중 4개). 섹션2 "Locations": 3개(전체 6개). 섹션3 "Blog": 6개 전부.
  - 섹션 순서는 트리 순서라 `/breads/`(최신 게시순)·`/blog/`(날짜 역순)·`/locations/`(제목순)와 **다르다**(→L-1).
- **데이터** DF-B · `B-빵`(자식 3/4/5개) + `B-상태`. 제약: `featured_section_N_title` Char(255, blank), FK는 `SET_NULL`. `base/models.py:198-249`, `home_page.html:36-115`.
- **케이스**
  - 정상: 섹션1 대상 자식 11개 → 4개 노출.
  - 경계: 자식 3·**4**·5개(섹션1), 2·**3**·4개(섹션2), 5·**6**·7개(섹션3). 직전·직후를 모두 둔다.
  - 누락: FK null → 섹션 전체 생략 [코드]. 제목 빈 값 → 제목 없이 목록만 [미확인].
  - 상태: 자식 중 비공개 1개 → 제외 [코드]. **대상 페이지 자체가 비공개** → [미확인, S-17].
  - 비정상: `children()` 메서드가 없는 유형을 대상으로 선택 → 빈 목록(추정) [미확인].
- **의심** S-17(모델 `help_text`는 3/3/6, 실제 4/3/6).

### 4-2. PAGE

#### F-PAGE-001 일반 페이지 · 관점 기능 · 현재 검증 T-PAGE-001-FUNC-001
- **목적** About 같은 정적 안내 페이지.
- **행동** `GET /about/`.
- **기대** 200, h1 "About", h2 "Welcome to the Wagtail Demo Site!", 이미지 1, 브레드크럼 "Home About" [관측].
- **데이터** DF-A. `StandardPage`: `introduction` Text(blank), `image`, `body` Stream(blank). `base/models.py:106-131`.
- **케이스** 정상(위). 누락: `body` 빈 값 → 제목만(`blank=True`) [코드, 미확인]. 상태: 비공개 → 404 [코드, 미확인].
- **의심** S-10(`introduction`이 템플릿에서 출력되지 않음).

#### F-PAGE-002 갤러리 페이지 · 관점 기능 · 현재 검증 T-PAGE-002-FUNC-001
- **목적** 컬렉션의 이미지를 모아 보여 준다.
- **행동** `GET /gallery/`.
- **기대** 200, 소개문 "Some of our best-baked images…", 컬렉션 "Bakeries"의 이미지 **11개**, 캡션은 이미지 제목 [관측]. 자식 페이지 생성 불가(`subpage_types=[]`).
- **데이터** DF-A/B. `collection` FK(Collection, `Root` 제외, null). 이미지 = `Image.objects.filter(collection=…)`. `base/models.py:286-327`, `gallery_tags.py`.
- **케이스** 정상: 11장. 경계: 이미지 0·1장. 누락: `collection=None` → 빈 목록(추정) [미확인]. 근거: 컬렉션별 필터가 유일한 로직이라 이미지 수 경계를 본다.
- **의심** S-11(`gallery.html`의 미정의 변수).

#### F-PAGE-003 연락처 폼 화면 · 관점 기능 · 현재 검증 T-PAGE-003-FUNC-001
- **목적** 방문자가 문의 폼을 본다.
- **행동** `GET /contact-us/`.
- **기대** 200, 필드 5개, 모두 필수 [관측].

  | 레이블 | 유형 | 기본값/선택지 |
  |---|---|---|
  | Subject | singleline | |
  | Your Name | singleline | |
  | Your Email | email | `you@example.com` |
  | Purpose | dropdown | Comment, Question, Feedback |
  | Body | multiline | help_text "What's on your mind?" |
- **데이터** DF-A. `FormPage`: `body` Stream(**blank 없음=필수**), `thank_you_text` RichText(blank), `to/from_address`·`subject` Char(255, blank). `base/models.py:330-367`.
- **케이스** 정상(위). 누락: 폼 필드 0개 → 제출 버튼만(추정) [미확인].
- **의심** S-10(`page.intro`는 모델에 없음), S-14(`help_text|safe`), S-27(`body`만 필수).

#### F-PAGE-004 연락처 폼 제출 · 관점 보안 · 현재 검증 T-PAGE-004-FUNC-001
- **목적** 문의를 저장하고 메일을 보내며 감사 화면을 보여 준다. 잘못된 입력은 거부한다.
- **조건·입력·행동** 익명(로그인 불필요), `POST /contact-us/` + 필드 5개.
- **기대** 유효 → 200 감사 화면, `FormSubmission` +1, 메일 +1. 무효 → 200 같은 폼 + 오류, 제출 0, 메일 0.
- **데이터** DF-C. `B-폼`. Given 근거: `purpose`는 선택지 3개 중 하나, `your_email`은 이메일 형식, 5개 모두 required.
- **케이스(기존 4개)** `valid` · `missing-subject`(`subject=''`) · `bad-email`(`not-an-email`) · `bad-purpose`(`Nope`).
  - 추가 설계: 경계 — 각 필드 길이(1글자, 255, 256자), 개행이 든 `subject`(헤더 인젝션 방어: Django `EmailMessage`가 개행 거부 [코드]). 누락 — 필드 하나씩 빠짐 5종. 상태 — `to_address=''`(메일 미발송 [미확인]). 권한 — 익명 허용이 정상.
- **의심** 서버 POST 금지라 실서버 미확인. 기존 테스트로만 관측했다.

#### F-PAGE-005 상단 메뉴 · 관점 기능 · 현재 검증 T-PAGE-005-FUNC-001 (다대다 5개 기능)
- **목적** 사이트 주요 화면으로 이동한다.
- **기대** 홈의 live·`show_in_menus` 자식 6개: Breads · Locations · Blog · Gallery · Contact Us · About. 빵·글·매장 상세(depth ≥ 4)는 `show_in_menus=0`이라 제외 [관측]. 현재 데이터에는 드롭다운이 없다.
- **데이터** DF-A/B. `Page.show_in_menus`(기본 False), 트리 depth. `navigation_tags.py:34-52`.
- **케이스** 정상: 5개 화면에서 같은 6개. 상태: `show_in_menus` 토글, 비공개 항목 제외 [코드]. 경계: 자식이 `show_in_menus`인 페이지 → 드롭다운 생성(현 데이터 없음, 팩토리로 생성). 근거: 드롭다운 분기가 데이터에 없어 미검증 상태다.

#### F-PAGE-006 존재하지 않는 주소(404) · 관점 기능 · 현재 검증 T-PAGE-006-FUNC-001
- **행동** `GET /this-page-does-not-exist/`. **기대** 404 [관측].
- **데이터** DF-A/F. DEBUG 값에 따라 화면이 다르다(→ENV-002).
- **케이스** 정상 404. 환경: DEBUG=True는 Django 기술 404, DEBUG=False는 `404.html` [코드].
- **의심** S-6.

#### F-PAGE-007 브레드크럼 · 관점 기능 · 현재 검증 없음
- **기대** 홈(depth ≤ 2)에서는 비어 있다. `/about/` → "Home About", `/blog/bread-circuses/` → "Home Blog Bread and Circuses". 마지막 항목은 링크 없이 active [관측]. 태그 보관함 응답에는 **없다**(S-5).
- **데이터** DF-A. 트리 depth 의존. `navigation_tags.py:61-72`.
- **케이스** 정상 2건, 경계: depth 2(홈)·3·4. 근거: depth 조건이 로직의 전부다.

#### F-PAGE-008 푸터 · 관점 기능 · 현재 검증 없음
- **기대** `FooterText.objects.first().body`를 richtext로 렌더("Copyright The Wagtail Bakery, 2019…"). 하드코딩 링크 3개(GitHub·Twitter·wagtail.org) [관측]. 레코드가 없으면 빈 문자열 [코드].
- **데이터** DF-A. `FooterText.body` RichText(필수), 1건 가정. `navigation_tags.py:92-102`.
- **케이스** 정상 1건, 경계 0건·2건(첫 번째만 사용 [코드]).

#### F-PAGE-009 본문 블록 5종 렌더링 · 관점 기능 · 현재 검증 없음
- **목적** StreamField 본문(제목·문단·이미지·인용·임베드)을 화면으로 만든다.
- **기대** DB 사용 현황: paragraph(블로그 12·매장 9 …), image(블로그 9), block_quote(블로그 1), heading(매장 3), embed(**0건**) [관측].
  - heading: `size` ∈ {`''`,h2,h3,h4}. image: `figure` + 600×600 fill + `figcaption`. quote: `blockquote` + `footer`.
- **데이터** DF-C. 블록 구성: heading(`heading_text` 필수, `size` 선택), paragraph(RichText), image(`image` 필수, `caption`·`attribution` 선택), block_quote(`text` 필수), embed(URL). `base/blocks.py:1-67`.
- **케이스** 경계: `size` 4가지 전부. 누락: 캡션·출처 비어도 " - " 출력, **`size=''`이면 제목이 사라짐** [코드]. 비정상: embed 외부 URL(네트워크 필요) [미확인].
- **의심** S-12, S-18(이미지 삭제 시 JSON 속 id 깨짐).

#### F-PAGE-010 정적·미디어·favicon · 관점 확장 · 현재 검증 없음
- **기대** `/static/css/main.css` 200, `/media/original_images/<파일>` 200(DEBUG 한정), `/media/` 404, `/favicon.ico` 302 → `/static/img/bread-favicon.ico`, `/robots.txt` 404 [관측].
- **데이터** DF-F. DEBUG=True일 때만 `static()`이 등록된다(`urls.py:29-47`).
- **케이스** 환경: DEBUG on/off(→ENV-002). 정상 5건.

#### F-PAGE-011 DEBUG 전용 오류 확인 화면 · 관점 확장 · 현재 검증 없음
- **기대** `/test404/` → **200**("Page not found"), `/test500/` → **200**("Internal server error") [관측]. 운영(DEBUG=False)에는 없다 [코드].
- **의심** S-6. **고정 방침**: DEBUG=True 조건부로만 고정한다.

### 4-3. BLOG

#### F-BLOG-001 블로그 목록 · 관점 기능 · 현재 검증 T-BLOG-001-FUNC-001
- **목적** 글을 최신순으로 나열하고 태그 모음을 보여 준다.
- **행동** `GET /blog/`.
- **기대** 200, h1 "Blog", 6건을 `date_published` 역순: Great Icelandic Baking Show(2019-03-21) → Desserts with Benefits(02-24) → Bread and Circuses(02-14) → Joy of (Baking) Soda(02-08) → Greatest Thing Since Sliced Bread(02-02) → Tracking Wild Yeast(01-12). 카드 = 이미지·제목·소개 15단어·날짜·저자. 태그 8개(baking, dessert, fermentation, fire, grain, sandwich, soda, yeast). 쪽 나눔 없음 [관측].
- **데이터** DF-A/B. `BlogPage.date_published` Date(null, blank). `blog/models.py:133-219`.
- **케이스** 경계: 글 0건("Oh, snap…" 문구 [코드, 미확인]), 1건, 날짜 동률, **`date_published=None`**(SQLite는 내림차순에서 맨 뒤 [코드]). 상태: 비공개 글 제외 [코드].
- **의심** S-26.

#### F-BLOG-002 블로그 상세 · 관점 기능 · 현재 검증 T-BLOG-002-FUNC-001
- **행동** `GET /blog/bread-circuses/`(**슬러그 기준**, 제목과 다름 → L-6).
- **기대** 200, 제목·소개·저자 "Olivia Ava"·날짜 "Feb. 14, 2019"·본문·브레드크럼. `/blog/the-joy-of-baking-soda/`는 **404**, 올바른 주소 `/blog/joy-baking-soda/` [관측].
- **데이터** DF-A/C. 필드: `subtitle` Char(255, blank), `date_published`, `tags`, 저자 관계 `InlinePanel(min_num=1)`. `parent_page_types=['BlogIndexPage']`, `subpage_types=[]`. `blog/models.py:51-130`.
- **케이스** 누락: 저자 0명·날짜 없음 → 해당 블록 생략 [코드]. 경계: 태그 0·1·여러 개. 근거: 관계 필드가 모두 선택적이라 누락 조합을 본다.
- **의심** S-22.

#### F-BLOG-003 태그 보관함 · 관점 기능 · 현재 검증 T-BLOG-003-FUNC-001
- **목적** 태그별 글 모음. 없는 태그는 목록으로 돌려보낸다.
- **행동** `GET /blog/tags/<slug>/`.
- **기대** `/blog/tags/yeast/` → 200 "Viewing all blog posts by yeast", 3건(**트리 순서**, 날짜순 아님). `/blog/tags/nonexist/` → **302 `/blog/`**(메시지 "There are no blog posts tagged with …"). `/blog/tags/` → 302. 링크 형태 `/blog/tags/baking`(끝 슬래시 없음) → **301** → `/blog/tags/baking/` [관측].
- **데이터** DF-C. `B-태그`. 라우트 `^tags/([\w-]+)/$`. 태그별 글 수: yeast 3, fermentation 2, grain 2, 나머지 1 [관측].
- **케이스** 정상 13개 태그 중 8개 사용. 비정상: 없는 slug, 대문자·밑줄(`Bad_Slug`), 한글 slug(`\w`가 유니코드 허용 → 302), `<script>`(정규식 불일치 → 404). 경계: 글에 안 붙은 태그(`pineapple`) → 존재하지만 0건 [미확인].
- **의심** S-5, S-22.

#### F-BLOG-004 저자(People) 표시 · 관점 기능 · 현재 검증 없음
- **기대** 글 상세·카드에 저자 이름과 아바타(50×50). People 4명. Joy of Soda는 2명("Lightnin' Hopkins, Roberta Johnson"). Muddy Waters는 어떤 글에도 연결되지 않음 [관측].
- **데이터** DF-B. People: `first_name`·`last_name`·`job_title` Char(254) 필수, `image` FK(SET_NULL). 관계는 Orderable. `base/models.py:27-83`.
- **케이스** 경계: 저자 0·1·2·3명(순서 유지). 누락: 사진 없음 → `thumb_image`가 예외를 삼키고 빈 값 [코드].
- **의심** S-18(People 삭제 시 관계도 삭제 → 저자 0명).

### 4-4. BREAD

#### F-BREAD-001 빵 목록과 쪽 나눔 · 관점 기능 · 현재 검증 T-BREAD-001-FUNC-001
- **목적** 빵을 최신 게시순으로 12개씩 보여 준다.
- **행동** `GET /breads/?page=N`.
- **기대** 200. 순서(게시일 역순): Bolani, Black bread, Bhakri, Bazin, Bammy, Baguette, Bagel, Arepa, Appam, Anpan, Anadama(11개, 한 쪽). `page=0·-1·99·abc·2` 모두 200이고 **본문이 동일**(17,683B): 숫자 아님 → 1쪽, 범위 밖 → 마지막 쪽 [관측].
- **데이터** DF-B. **`B-빵`**. 쪽 크기 12(`Paginator(…, 12)`), `breads/models.py:197-205`. 정렬 `-first_published_at`.
- **케이스(경계 중심)**
  | 건수 | 기대 쪽 수 | 근거 |
  |---|---|---|
  | 0 | 1쪽(빈) | 하한 |
  | 11 | 1쪽 (현재 데이터) | 12 직전 |
  | **12** | 1쪽 | 경계값 |
  | **13** | **2쪽**(2쪽에 1건) | 경계 직후 |
  | 25 | 3쪽 | 다중 쪽 |
  | `page=0/-1/abc` | 1쪽 | 비정상 보정 |
  | `page=99` | 마지막 쪽 | 범위 밖 |
  현재 데이터는 11건뿐이라 **12·13 경계는 팩토리로만 검증 가능**하다 [미확인].
- **의심** S-8(번호 링크 `?page=&page=N`, 한 쪽이어도 이동 UI 노출), S-26(`first_published_at` 동률에 2차 정렬 키 없음).

#### F-BREAD-002 빵 상세 · 관점 기능 · 현재 검증 T-BREAD-002-FUNC-001
- **행동** `GET /breads/bagel/`. 슬러그 예: `anadama-bread`, `appam-hoppers`, `baguette-french-stick-french-bread`.
- **기대** 200, 제목·소개·본문·이미지(데스크톱/모바일 2곳)·Origin "Polish/Ashkenazi Jewish"·Type "Yeast bread" [관측]. `parent_page_types=['BreadsIndexPage']`.
- **데이터** DF-A. 11개 전부 기준값에 있다.
- **케이스** 누락: `origin`·`bread_type` null → 해당 줄 생략(추정) [미확인].

#### F-BREAD-003 국가·재료·종류 관계 · 관점 확장 · 현재 검증 없음
- **기대** `origin`→Country(Char 100, null), `bread_type`→BreadType(Char 255, null), `ingredients`→M2M BreadIngredient(Char 255). DB: Country 25, BreadType 18, Ingredient 5, **빵–재료 연결 0건**이라 어떤 상세에도 Ingredients 절이 나오지 않는다 [관측]. Country 일부는 줄바꿈 포함(예: `India (Kerala)\nSri Lanka`).
- **데이터** DF-B. `B-빵` + `S2`. `breads/models.py:238-343`.
- **케이스** 경계: 재료 0·1·여러 개(**현재 재료 경로가 어떤 테스트로도 검증되지 않음**). 누락: 출신 null.
- **의심** S-13.

### 4-5. LOC

#### F-LOC-001 매장 목록 · 관점 기능 · 현재 검증 T-LOC-001-FUNC-001
- **행동** `GET /locations/`. **기대** 200, 6개를 **제목순**(Akranes, Hof, Höfn, Reykjavik, Selfoss, Vik), 주소와 "Map" 버튼(`https://google.com/maps/?q=<lat_long>`) [관측]. 쪽 나눔 없음.
- **데이터** DF-A/B. 정렬 `order_by('title')`. `locations/models.py:114-124`.
- **케이스** 경계: 매장 0·1건, 제목 동률·악센트(`Höfn` 위치). 상태: 비공개 제외.

#### F-LOC-002 매장 상세 · 관점 기능 · 현재 검증 T-LOC-002-FUNC-001
- **행동** `GET /locations/new-york/`(슬러그 `new-york`인데 제목은 **Hof**, L-6).
- **기대** 200, 영업시간 표·주소·소제목("Never say no to more", h3) [관측]. `parent_page_types=['LocationsIndexPage']`.
- **데이터** DF-A. `address` Text **필수**, `lat_long` Char(36) **필수**+정규식. `locations/models.py:127-209`.
- **케이스** 정상 6곳(기준값). 누락: `body` 비어도 표시.

#### F-LOC-003 영업시간 표시 · 관점 기능 · 현재 검증 없음
- **기대** 요일별 "8 a.m. – 6 p.m." 형식(Django 기본 시간 형식), `closed`는 "Closed". Hof의 SAT·SUN은 Closed, Selfoss의 TUES·SUN은 closed 플래그 [관측]. fixture: 6곳 × 7요일 = 42행, 일요일은 6곳 중 5곳 closed.
- **데이터** DF-B. `B-매장`. 모델: `day` Char(4) choices(MON, **TUES**, WED, **THUR**, FRI, SAT, SUN), `opening_time`·`closing_time` Time(null), `closed` Bool. **개장<폐장, 요일 중복, closed+시간 동시 입력 검증이 없다** `locations/models.py:19-83`.
- **케이스** 정상: 7요일 전부. 경계: 요일 일부 누락, 시간 null, **개장 = 폐장**, 자정 걸침(22:00–02:00). 비정상: 개장 > 폐장, 같은 요일 2행 [규칙상 허용 → S-15].

#### F-LOC-004 현재 영업 여부(is_open) · 관점 기능 · 현재 검증 없음
- **목적** "This location is currently open / closed"를 보여 준다.
- **조건·입력** 서버 현재 시각(로컬, naive), 요일 행. **DF-E**(시각 고정 필수).
- **기대(의도)** 현재 요일의 `[opening, closing]` 안이면 open.
- **관측** 화요일 17:43에 **6곳 모두 closed**. Hof(TUES 08–20)와 Reykjavik(TUES 09–20)은 열려 있어야 한다 [관측]. 원인: `strftime('%a').upper()` = `TUE`/`THU`인데 `DAY_CHOICES`는 `TUES`/`THUR` [코드, 재확인].
- **데이터** `B-매장` + 시각 고정. 패치 대상 `bakerydemo.locations.models.datetime`. `locations/models.py:185-197`.
- **케이스** 요일 7개 × {개장 직전·정각·중간·폐장 정각·직후} = 35 케이스를 parameterized로 둔다.
  | 요일 | 원본 동작 | 의도 동작 |
  |---|---|---|
  | MON·WED·FRI·SAT·SUN | 정상 매칭 | 동일 |
  | **TUE·THU** | 항상 closed | open |
  | `closed=True` 요일 | `closed`를 판정에 안 씀 | closed |
- **의심** S-3. 고정 방침은 §9-1.

#### F-LOC-005 지도 좌표와 지도 링크 · 관점 기능 · 현재 검증 없음
- **기대** 상세에서 `lat`=`lat_long.split(',')[0]`, `long`=`[1]`, `google_map_api_key`(설정)를 컨텍스트로 주입. Hof `lat: 63.9095213, lng: -16.7093877`, 마커 title 'Hof', Google Maps JS 로드 [관측]. 실제 지도 렌더는 외부 호출이라 [미확인].
- **데이터** DF-C. 정규식 `^(\-?\d+(\.\d+)?),\s*(\-?\d+(\.\d+)?)$`, 코드 `invalid_lat_long`. 길이 36. DB에 공백 없는 값과 있는 값이 공존 [관측].
- **케이스**
  | 입력 | 기대 | 선정 근거 |
  |---|---|---|
  | `63.9095213,-16.7093877` | 통과 | 현재 데이터 |
  | `64.144018, -21.950953` | 통과(쉼표 뒤 공백) | 현재 데이터 |
  | `-90,180` | 통과 | 경계 |
  | `999,999` | **통과**(범위 검증 없음) | 의도 밖 허용 → S-15 |
  | `abc` · `1;2` · `1,2,3` · `+1,2` · `1e5,2` | 거부(`invalid_lat_long`) | 비정상 |
  | 36자 초과 | 거부(max_length) | 경계 |
  | `''` | 거부(필수) | 누락 |
- **의심** S-15.

### 4-6. SEARCH

#### F-SEARCH-001 검색 일치 · 관점 기능 · 현재 검증 T-SEARCH-001-FUNC-001 · **범위 조정**
- **목적** 키워드로 블로그·빵·매장을 찾는다.
- **조건·입력·행동** 익명, `GET /search/?q=<키워드>`.
- **기대** 200. `bread` → 6건(Bagel, Black bread 먼저, 블로그 4건), `yeast` → 1건(Blog post: Tracking Wild Yeast), `Hof` → 1건(Location: Hof), `baking` → 5건, `<script>` → "No results found"(이스케이프) [관측]. 대상은 **BlogPage·BreadPage·LocationPage의 live만**이다. About·홈·갤러리·폼은 결과에 나오지 않는다. 라벨: "Blog post:", "Location:", 그 외는 "Bread"(콜론 없음).
- **데이터** DF-A/C. `B-검색`. 색인 필드: Page.search_fields + `body`(+ 매장 `address`) + People 이름. 사전 조건: `update_index`. `search/views.py:12-59`.
- **케이스** 정상 4개 키워드. 경계: 결과 9·10·11건(→SEARCH-004). 비정상: HTML 특수문자. 상태: 비공개 페이지는 결과 제외 [코드, 미확인]. 환경: ES 백엔드면 **모든 live 페이지가 대상**(→ENV-003).
- **의심** S-14(`search_description|safe`), S-9.
- **범위 조정** 기존 ID는 "검색 + 빈 검색어·잘못된 쪽·결과 없음"을 포함했다. 아래 SEARCH-002~005로 분리하고 기존 테스트가 함께 커버한다.

#### F-SEARCH-002 빈·비정상 검색어 · 관점 보안 · 현재 검증 T-SEARCH-001-FUNC-001이 일부(빈 값) 커버
- **기대** `/search/`, `/search/?q=` → 200 "You didn't search for anything!". `q=zzzznomatch` → 200 "No results found" [관측]. `q=a OR b`, `'`, `*`, `x\` → 200.
- **관측(결함)** **`q=%20`(공백만)과 `q=a"b`는 500** [관측, S-1은 종합자가 직접 재현]. DEBUG면 SQL 전문·로컬 경로가 응답에 노출된다.
- **데이터** DF-C. 케이스 표(parameterized):
  | q | 원본 | 기대 방침 |
  |---|---|---|
  | (없음) / `''` | 200, 안내 문구 | 유지 |
  | `%20`, `%20%20` | **500** | S-1: 고정 vs 200 기대 → §9-1 |
  | `a"b` | **500** | S-2: 동일 |
  | `<i>` | 200, `&lt;i&gt;`로 이스케이프 | **유지 필수**(보안) |
  | `'`, `a OR b`, `*`, `x\` | 200 | 유지 |
  | 1글자 `a` | 200 | 경계 |
  | 매우 긴 문자열(1,000자) | [미확인] | 경계 |
- **의심** S-1, S-2.

#### F-SEARCH-003 헤더 검색 폼 · 관점 기능 · 현재 검증 없음
- **기대** `<form action="/search" method="get">`, 입력 `name="q"`. `GET /search?q=bread&page=2` → **301** → `/search/?q=bread&page=2`(쿼리 보존) [관측]. `search/search_box.html`은 입력 이름이 `query`로 불일치하고 어디서도 include되지 않는다.
- **케이스** 정상 301 1건(쿼리 보존). **의심** S-7.

#### F-SEARCH-004 검색 결과 쪽 나눔 · 관점 기능 · 현재 검증 T-SEARCH-001-FUNC-001이 일부 커버
- **기대** 10건 단위 `Paginator`. `page=99·abc`는 보정(마지막/1쪽). 현재 결과는 최대 6건이라 보정 결과가 동일하다 [관측]. **결과 템플릿에 쪽 이동 UI가 없다** [코드].
- **데이터** DF-B. `B-검색`(9·10·11·21건). `search/views.py:48-54`.
- **케이스** 9 → 1쪽, **10 → 1쪽**, **11 → 2쪽**, 21 → 3쪽, `page=0/-1/abc/99`. 근거: 쪽 크기 10이 유일한 경계.
- **의심** S-9.

#### F-SEARCH-005 검색 기록(GET 부작용) · 관점 보안 · 현재 검증 없음
- **목적** 검색어와 조회수를 저장한다(관리자 "검색 추천"의 기초 데이터).
- **기대** 비어 있지 않은 `q` 요청마다 `Query.get(q).add_hit()`가 `wagtailsearch_query`·`querydailyhits`에 쓴다. 같은 q 두 번 → 해당 일 조회수 +2 [관측, **실제로 DB가 변했다**].
- **데이터** DF-C. **테스트 DB에서만** 실행한다(작업본 DB 금지). `search/views.py:42-45`.
- **케이스** 정상: 같은 q 2회 → hits 2. 비정상: 500이 나는 q는 `add_hit` 전에 실패해 기록되지 않는다 [코드, 재확인].
- **의심** S-4. 읽기 요청이 쓰기를 하면 캐시·CDN·SQLite 쓰기 락·테스트 간 오염 문제가 생긴다.

### 4-7. API

공통 [관측]: `/api/v2/` 루트는 404, 엔드포인트는 pages·images·documents 3개, **인증 없음**, GET 전용. 응답 절대 URL은 `http://127.0.0.1:8000`(Site 레코드).

#### F-API-001 pages 목록 · 관점 기능 · 현재 검증 T-API-001-INT-001
- **행동** `GET /api/v2/pages/`. **기대** 200, `meta.total_count=30`(Root 제외), 항목 = `id`, `meta{type, detail_url, html_url, slug, first_published_at, locale}`, `title`. 유형별 `type=` 필터 기준값 4종(blog 6, bread 11, location 6) [관측].
- **데이터** DF-A. 기준값 `api.json`.
- **케이스** 정상 4요청(기존). 근거: 목록 전체 + 유형별 건수를 기준값으로 묶었다.

#### F-API-002 images · 관점 기능 · 현재 검증 T-API-002-INT-001
- **기대** `total_count=37`. 항목 `id`, `meta{type, detail_url, tags, download_url}`, `title`. `download_url`은 `/media/original_images/…`. 상세 `/images/8/`에 `width=300, height=282`. `search=bread` 4건, `order=-id`(53 먼저), `fields=width,height` 가능 [관측].
- **데이터** DF-A. 이미지 파일 필요. **케이스** 정상(기존), 경계: 쪽 경계는 API-006.

#### F-API-003 documents · 관점 기능 · 현재 검증 T-API-003-INT-001
- **기대** `{"meta":{"total_count":0},"items":[]}`, `/documents/1/` → 404 [관측].
- **데이터** 현재 **문서 0건**이라 비어 있음만 검증된다. 문서가 있을 때의 응답과 컬렉션 접근 제한은 `B-상태`에서 생성해 [미확인]을 해소한다.

#### F-API-004 pages 필터·정렬·검색 · 관점 기능 · 현재 검증 일부(type 필터만)
- **기대** [관측]
  | 파라미터 | 결과 |
  |---|---|
  | `type=blog.BlogPage` / `breads.BreadPage` / `locations.LocationPage` / `base.FormPage` | 6 / 11 / 6 / 1 |
  | `child_of=3` · `descendant_of=60` | 11 · 29 |
  | `slug=about` · `id=76` · `title=About` | 각 1 |
  | `show_in_menus=true` | 6 |
  | `search=bread&type=breads.BreadPage` | 2(Bagel, Black bread) |
  | `order=-title` · `order=random` | 정상 |
  | `locale=de` | **404**, `translation_of=60` → 0건 |
  | 잘못된 type · `child_of=99999` · 알 수 없는 파라미터(`foo=1`, `tags=yeast`) · `order=date_published` | **400** |
- **데이터** DF-C. 케이스 표로 확장(한 행 = 파라미터 + 기대 상태·건수).

#### F-API-005 pages 상세·find · 관점 기능 · 현재 검증 없음
- **기대** `/api/v2/pages/76/` → 200(`meta.parent`, `show_in_menus`, `seo_title`, `search_description`, `alias_of` 포함). `/9999/` → 404 "No Page matches the given query." `find/?html_path=/about/` → 302 → `…/pages/76/`, `/nope/` → 404 [관측].
- **케이스** 정상 2, 비정상 2(없는 id·없는 경로).

#### F-API-006 API 쪽 나눔과 오류 응답 · 관점 기능 · 현재 검증 없음
- **기대** [관측]
  | 입력 | 결과 | 선정 근거 |
  |---|---|---|
  | `limit=20` | 200 | 상한 정각 |
  | `limit=21` | **400** "limit cannot be higher than 20" | 상한 직후 |
  | `limit=500` | 400 | 큰 값 |
  | `limit=0` | 200, 빈 목록 | 하한 |
  | `limit=-1` · `limit=abc` | 400 "limit must be a positive integer" | 비정상 |
  | `offset=25` | 마지막 5건 | 경계 |
  | `offset=-1` | 400 | 비정상 |
- **데이터** DF-B. `B-API`(19·20·21·41건). 설정에 `WAGTAILAPI_LIMIT_MAX` 없음 → Wagtail 기본값.

#### F-API-007 노출 필드와 비공개 비노출 · 관점 보안 · 현재 검증 없음
- **기대** [관측] `fields=*`는 `show_in_menus`·`seo_title`·`search_description`·`alias_of`까지 노출(공개 페이지 정보라 심각도 낮음). `fields=owner` → 400 `unknown fields`. 블로그 고유 필드(`date_published`, `tags`, `authors`)는 `api_fields` 미정의라 400 → **고유 필드 비노출**. 코드상 API는 live·공개 페이지만 반환 [코드, 데이터로는 미확인].
- **데이터** DF-D. `B-상태`(비공개·`PageViewRestriction` 페이지 생성). 현재 DB에는 미게시·보기 제한이 **0건**이라 새지 않음을 관측할 수 없다.
- **케이스** 유지 필수: `owner` 비노출, 비공개 비노출. 이관으로 달라져도 되는 것: 기본 필드 구성 변화(기준값으로 확인).
- **의심** S-20.

#### F-API-008 응답 절대 URL의 호스트 · 관점 확장 · 현재 검증 없음(비교 시 제거)
- **기대** 8040으로 접속해도 `detail_url`·`html_url`이 `http://127.0.0.1:8000/…`로 나온다(Site 레코드의 hostname:port) [관측]. 사이트맵도 동일.
- **데이터** DF-F. Site 포트는 fixture에 하드코딩. 기존 하네스는 `strip_host`로 호스트를 지워 비교한다.
- **케이스** Site 레코드를 바꾼 경우 URL이 따라 바뀌는지(팩토리로 Site 생성). 근거: 호스트 비교를 지우면 이 동작이 검증에서 빠지므로 별도 기능으로 둔다.
- **의심** S-16.

### 4-8. ADMIN

#### F-ADMIN-001 관리자 로그인 화면과 익명 보호 · 관점 보안 · 현재 검증 T-ADMIN-001-FUNC-001
- **기대** 익명 `/admin/` → **302** → `/admin/login/?next=/admin/`, `/admin/login/` → 200 "Wagtail - Sign in", `/admin/pages/` → 302 [관측]. 로그인 화면 응답에 `Cache-Control: no-store`, `Vary: Cookie`.
- **데이터** DF-D. **케이스** 정상 2건(기존). 권한: 익명 `/admin/documents/`, `/admin/api/main/pages/`도 302 [관측].
- **의심** S-21(잠금·레이트리밋 없음).

#### F-ADMIN-002 로그인 후 화면 · 관점 기능 · 현재 검증 T-ADMIN-002-FUNC-001, -002
- **기대** 로그인 → 302 `/admin/`, `/admin/`·`/admin/pages/`·`/admin/images/` 200. 틀린 비밀번호 → 200(오류), 이후 `/admin/` 302.
- **데이터** DF-D. 임시 슈퍼유저 생성(비밀번호는 테스트 안에서만 사용). **케이스** 정상, 비정상(틀린 비밀번호). 누락: 빈 사용자명·빈 비밀번호 [미확인].

#### F-ADMIN-003 Django 관리자 보호 · 관점 보안 · 현재 검증 없음
- **기대** 익명 `/django-admin/` → **302** → `/django-admin/login/?next=/django-admin/`, 로그인 화면 200 [관측]. `is_staff`가 아닌 사용자는 로그인으로 되돌림 [코드, 미관측].
- **데이터** DF-D. **케이스** 익명(관측), 슈퍼유저, 일반 사용자(`is_staff=False`).

#### F-ADMIN-004 로그인 `next` 외부 URL 차단 · 관점 보안 · 현재 검증 없음
- **기대** `/admin/login/?next=http://evil.example/` → 폼의 hidden `next`가 **`/admin/`**로 대체됨 [관측]. `//evil.example/`는 200이고 같은 방식으로 처리됨(hidden 값은 http 형만 확인).
- **데이터** DF-C. 케이스: 외부 URL, 프로토콜 상대 URL, 내부 경로(`/admin/pages/`), 빈 값. **이관 후에도 유지 필수.**

#### F-ADMIN-005 페이지 유형 규칙 · 관점 확장 · 현재 검증 없음
- **기대** BlogPage ← BlogIndexPage 전용, BreadPage ← BreadsIndexPage 전용, LocationPage ← LocationsIndexPage 전용. GalleryPage는 자식 불가. 각 인덱스는 해당 자식만 허용 [코드, `get_page_models()`로 확인]. 트리 구성 규칙은 admin에서만 강제되고 `add_child`는 강제하지 않는다.
- **데이터** DF-A. 검증 방법: `can_create_at`·`allowed_subpage_models`(Wagtail 도구 `assertCanCreateAt` 후보, 목표 판 전용).
- **케이스** 허용 3쌍, 금지 3쌍. 근거: 규칙 위반은 이관 중 가장 조용히 깨질 수 있는 종류다.

#### F-ADMIN-006 커스텀 관리 메뉴와 스니펫 · 관점 기능 · 현재 검증 없음
- **기대** [코드] 메뉴 "Bread Categories"(BreadIngredient·BreadType·Country), "Bakery Misc"(People: 목록 열 first_name·last_name·job_title·thumb_image, 필터 job_title / FooterText). 같은 모델이 스니펫으로도 등록. `base/wagtail_hooks.py:1-72`.
- **데이터** DF-D. **케이스** 관리자 로그인 후 각 목록 URL 200(`modeladmin` 분리 패키지 여부에 따라 이관에서 달라질 수 있음). 로그인 관측 불가 → [미확인].

#### F-ADMIN-007 역할별 권한(편집자·모더레이터) · 관점 보안 · 현재 검증 없음
- **기대** 그룹 Editors·Moderators(권한 각 7개, 홈 페이지에 `GroupPagePermission` 6건) [관측, DB]. 권한 범위 밖 화면은 거부 [코드].
- **데이터** DF-D. `make_user(role)`로 그룹·권한 구성. **케이스** 편집자 `/admin/` 200, 사용자 관리 `/admin/users/` 거부, 모더레이터 게시 승인. 근거: 로그인 자격이 없어 현재는 관측 불가능한 영역이라 팩토리 전제 항목이다 [미확인].

### 4-9. DATA

#### F-DATA-001 데이터 건수와 유형 분포 · 관점 확장 · 현재 검증 T-DATA-001-REG-001
- **기대** 페이지 31(live 31), 이미지 37, 문서 0. 유형별: HomePage 1, StandardPage 1, GalleryPage 1, FormPage 1, BlogIndexPage 1, BlogPage 6, BreadsIndexPage 1, BreadPage 11, LocationsIndexPage 1, LocationPage 6, Root 1 [관측].
- **데이터** DF-A(`G-0`). 기준값 `data.json`. 케이스: 상기 값 일치.

#### F-DATA-002 마이그레이션 이력 · 관점 확장 · 현재 검증 T-DATA-002-REG-001
- **기대** 이 프로젝트 4개 앱(base 6, blog 3, breads 3, locations 4개)의 마이그레이션 이름이 그대로. 지금은 `wagtail.core.fields`를 직접 임포트한다 [코드].
- **의미** 목표 판에서 임포트 경로가 바뀌어도 **이력 이름은 유지**돼야 한다.

#### F-DATA-003 사이트맵 · 관점 기능 · 현재 검증 없음
- **기대** `GET /sitemap.xml` 200, `<loc>` **30개**(홈 + 빵 12 + 매장 7 + 블로그 7 + gallery + contact-us + about), `lastmod` 포함, 호스트는 `127.0.0.1:8000` [관측]. 비공개·미게시 제외는 코드상 보장 [코드, 데이터 없음].
- **데이터** DF-A/B. `B-상태`. **케이스** 정상, 상태(비공개 1개 추가 시 29개).
- **의심** S-16.

#### F-DATA-004 초기 데이터 적재 · 관점 확장 · 현재 검증 간접(테스트 준비에 사용)
- **기대** [코드] `load_initial_data`: ① fixture 미디어를 저장소로 복사 ② 기본 Site(`localhost`)와 "Welcome to your new Wagtail site!" 삭제 ③ `loaddata bakerydemo.json` ④ `update_index`. 완료 문구 "Awesome. Your data is loaded!…".
- **데이터** DF-F. 쓰기 작업이라 서버에서는 실행하지 않았다. 기존 테스트가 임시 `MEDIA_ROOT`에서 호출한다. **케이스** 재실행 시 중복 적재 여부(`default_storage.save`는 이름 충돌 시 접미사를 붙임 → 중복 파일 생성) [코드].

#### F-DATA-005 게시 상태별 노출 일관성 · 관점 보안 · 현재 검증 없음
- **목적** 비공개·미게시·예약 페이지가 메뉴·목록·검색·API·사이트맵·홈 추천 어디에도 새지 않는다.
- **기대** 코드는 목록·검색·API가 모두 `.live()`(API는 공개만)를 쓴다 [코드]. **현재 데이터에는 `live=0` 페이지 0건, 보기 제한 0건, 예약 게시 0건**이라 관측이 불가능하다 [미확인].
- **데이터** DF-B/D. `B-상태`: live 페이지 1개를 비공개로 바꾼 뒤 아래를 확인한다.
  | 화면 | 기대 |
  |---|---|
  | 메뉴 · 해당 목록 · `/search/` · `/api/v2/pages/` · `/sitemap.xml` | 제외 |
  | 직접 URL | 404 |
  | 홈 추천 섹션 대상이 비공개 | **미확인** (S-17) |
  | `PageViewRestriction`이 있는 페이지 | 익명에게 로그인/비밀번호 요구 |
- 근거: 보안과 기능이 만나는 지점이고, 지금까지 어떤 기준값으로도 검증되지 않았다.

#### F-DATA-006 참조 삭제 시 데이터 상태 · 관점 확장 · 현재 검증 없음
- **기대** [코드] 이미지 FK 전부 `SET_NULL`, People 삭제 → 저자 관계 `CASCADE`, 홈 추천 FK `SET_NULL`. StreamField 이미지는 JSON 안의 id라 이미지를 지워도 본문에 깨진 참조가 남는다.
- **데이터** DF-C. 쓰기 작업이라 테스트 DB에서만. **케이스** 이미지 삭제 후 화면 200 유지, People 삭제 후 글 상세 저자 영역.
- **의심** S-18.

### 4-10. FRONT

#### F-FRONT-001 모바일 메뉴 접기 · 관점 기능 · 현재 검증 T-FRONT-001-FUNC-001 (마크업 계약만)
- **기대** `button.navbar-toggle[data-toggle=collapse][data-target=#main-navigation]` + `nav#main-navigation.collapse`, `jquery-1.12.4.min.js`·`bootstrap.min.js`를 `base.html` 하단에서 로드 [관측]. **실제 접힘 동작은 브라우저가 필요해 [미확인]**.
- **데이터** DF-A. 현재 검증은 마크업과 스크립트 존재만 확인한다(스크립트 **버전은 일부러 검증하지 않음**, 현대화 대상).
- **케이스(브라우저 도입 시)** 좁은 화면에서 메뉴가 숨겨졌다가 버튼 클릭으로 펼쳐지고 다시 접힘. 경계: 767px/768px(Bootstrap 3 브레이크포인트).

### 4-11. ENV

#### F-ENV-001 목표 판으로 동작 · 관점 확장 · 현재 검증 없음(`planned`)
- **기대** Wagtail 8.1 · Django 6 · Python 3.12(`pip list`). 이관 민감 지점: `wagtail.core` 임포트, `*Panel` 3종, `StreamField`, `modeladmin`, 설정 `USE_L10N`·`STATICFILES_STORAGE`·`elasticsearch5`(§7).
- **케이스** 버전 목록 일치, `manage.py check` 이상 없음, 마이그레이션 적용 성공.

#### F-ENV-002 DEBUG에 따른 라우트 차이 · 관점 확장 · 현재 검증 없음
- **기대** DEBUG=True: `static()`·`media`·favicon·`/test404/`·`/test500/` 등록. DEBUG=False: 없음 [코드, `urls.py:29-52`]. 환경별로 `/nope/` 화면도 다르다(→PAGE-006).
- **데이터** DF-F(`override_settings(DEBUG=...)`). **케이스** on/off 2종 × 라우트 5개.
- **의심** S-2(DEBUG 페이지에 SQL 전문·경로 노출).

#### F-ENV-003 검색 백엔드 분기 · 관점 확장 · 현재 검증 없음
- **기대** DB 백엔드: 블로그·빵·매장 3개 모델만. Elasticsearch: `Page.objects.live().search()`로 **모든 live 페이지**(`search/views.py:17`). 두 결과 집합이 다르다.
- **데이터** DF-F. ES 분기는 실행하지 못했다 [미확인]. **케이스** DB 백엔드만 자동 검증 가능, ES 분기는 설정 override로 분기 선택만 확인.

#### F-ENV-004 보안 헤더와 쿠키 플래그 · 관점 보안 · 현재 검증 없음
- **기대** [관측, 응답 헤더] `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `Cross-Origin-Opener-Policy: same-origin`. **CSP·HSTS 없음**. `csrftoken`은 `SameSite=Lax`(Secure 없음), messages 쿠키는 `HttpOnly; SameSite=Lax`.
- **케이스** **이관 후에도 유지 필수**: 헤더 4종, SameSite. 달라질 수 있는 것: Django 6의 기본값 변동(재확인 필요).
- **의심** S-21.

#### F-ENV-005 운영 설정 점검 · 관점 보안 · 현재 검증 없음
- **기대** `manage.py check --deploy`(dev 설정) → W004(HSTS)·W008(SSL_REDIRECT)·W012(SESSION_COOKIE_SECURE)·W016(CSRF_COOKIE_SECURE)·W018(DEBUG) 5건 [관측]. production 설정은 `dj_database_url`이 `.venv`에 없어 **실행하지 못했다** [미확인].
- **케이스** 운영 설정은 별도 환경에서 점검. 시크릿은 환경변수 사용(`production.py`), 없으면 **임시 키**가 생성돼 다중 워커에서 세션·서명이 불일치할 수 있다 [코드].
- **의심** S-25.

#### F-ENV-006 debug_toolbar 운영 비노출 · 관점 보안 · 현재 검증 없음
- **기대** `debug_toolbar`가 `INSTALLED_APPS`·미들웨어·URL(`/__debug__/`)에 조건 없이 등록되어 있다. `INTERNAL_IPS` 주석 처리로 UI는 표시되지 않고, `/__debug__/`는 404 [관측, 코드].
- **케이스** **유지 필수**: 운영에서 툴바 UI가 열리지 않을 것. 이관 시 판 상승으로 조건이 강화될 수 있다.
- **의심** S-19.

#### F-ENV-007 의존성 취약점 기준 · 관점 보안 · 현재 검증 없음(`planned`)
- **기대** 설치 판(Wagtail 2.16.3, Django 4.0.10, Pillow 9.5.0 등)의 알려진 취약점 수를 `pip-audit`로 기준값화하고 이관 후 비교한다. **수치는 미확인**(도구 미설치, 설치 승인 필요).
- **케이스** 이관 후 Pillow < 10 제약 해소, Python 3.12 설치 파일 존재.

---

## 5. 연계 동작·데이터 정합성

| ID | 연계 | 근거 | 관련 기능 |
|---|---|---|---|
| L-1 | 홈 추천 섹션 ↔ 빵·매장·블로그 목록. 홈은 **트리 순서**, 각 목록은 정렬이 달라 같은 항목이 다른 순서로 나온다(빵=최신 게시순, 매장=제목순, 블로그=날짜 역순) | [관측] | HOME-002, BREAD-001, LOC-001, BLOG-001 |
| L-2 | 메뉴 ↔ `show_in_menus` ↔ 트리 depth. 메뉴 6개는 depth 3 페이지만 | [관측] | PAGE-005, PAGE-007 |
| L-3 | 태그 ↔ 블로그 글 ↔ 보관함 URL(`부모 URL + tags/<slug>`). 링크는 슬래시 없는 형태 → 301 | [관측] | BLOG-001·003 |
| L-4 | 검색 ↔ 색인(`update_index`) ↔ live 상태 ↔ 검색 기록(쓰기) | [관측, 코드] | SEARCH-001·005, ENV-003 |
| L-5 | 게시 상태 ↔ 메뉴·목록·검색·API·사이트맵·홈. **데이터가 없어 관측 불가** | [코드] | DATA-005 |
| L-6 | **슬러그 ≠ 제목**: Hof=`new-york`, Vik=`london`, Selfoss=`wellington`, 블로그 `joy-baking-soda`. URL 계약은 슬러그로 쓴다. 변경 시 사이트맵·API `html_url`·홈 링크가 모두 영향 | [관측] | LOC-002, BLOG-002, DATA-003, API-001 |
| L-7 | Site 호스트·포트(8000) ↔ API·사이트맵의 절대 URL | [관측] | API-008, DATA-003 |
| L-8 | 컬렉션 ↔ 갤러리 이미지(컬렉션 "Bakeries" 11장만 노출) | [관측] | PAGE-002 |
| L-9 | `FooterText` 단일 레코드(`.first()`) ↔ 모든 페이지 푸터 | [코드] | PAGE-008 |
| L-10 | People ↔ 블로그 저자 ↔ 삭제 CASCADE(저자 0명 가능) | [코드] | BLOG-004, DATA-006 |
| L-11 | 폼 정의 ↔ 제출 ↔ 메일 ↔ 관리자 제출 조회(기존 제출 1건, 2019-02-15) | [관측, 코드] | PAGE-003·004 |
| L-12 | 영업시간 ↔ 현재 영업 표시 ↔ 서버 로컬 시각 | [코드] | LOC-003·004 |
| L-13 | 이미지 FK ↔ 렌디션 ↔ 원본 파일 존재(임시 `MEDIA_ROOT` 필요) | [코드] | 전 화면 |

---

## 6. 의심 동작과 미확인 (기능 본문과 분리)

**방침**: 이 항목들은 **원본의 현재 동작**이다. 테스트로 고정할지는 §9-1에서 정한다. 신뢰도 = 관측(서버/DB 확인) · 코드(코드 판단) · 추정.

| ID | 내용 | 신뢰도 | 관련 기능 |
|---|---|---|---|
| S-1 | 공백만 있는 검색어(`q=%20`)가 **500**(`AttributeError: 'NoneType' object has no attribute 'as_sql'`). 빈 문자열은 처리되지만 공백은 통과 | 관측(직접 재현) | SEARCH-002 |
| S-2 | `q`에 `"` 하나 → **500**(SQLite FTS `unterminated string`). DEBUG면 SQL·로컬 경로 노출. 운영에서도 500 | 관측 | SEARCH-002, ENV-002 |
| S-3 | `is_open()`이 **화·목요일에 항상 거짓**(`TUE`/`THU` vs `TUES`/`THUR`). 서버 로컬 naive 시각 사용(`TIME_ZONE='UTC'`와 불일치), `closed` 무시 | 코드(직접 재확인) + 관측(화요일 17:43 전 매장 closed) | LOC-004 |
| S-4 | 읽기 요청(`/search/?q=…`)이 DB에 쓴다. **분석 중 실제로 작업본 DB에 13행이 추가됨** | 관측 | SEARCH-005 |
| S-5 | 태그 보관함 응답에 `page` 컨텍스트가 없어 `<title>`·h1·브레드크럼 누락, 정렬이 트리 순 | 관측 | BLOG-003 |
| S-6 | `/nope/`은 DEBUG에서 기술 404 화면(`404.html` 미사용). `/test404/`·`/test500/`은 상태 **200** | 관측 | PAGE-006, PAGE-011 |
| S-7 | 헤더 폼 `action="/search"`(슬래시 없음) → 301. `search_box.html`은 `query` 파라미터로 불일치·미사용 | 관측 | SEARCH-003 |
| S-8 | `pagination.html` 번호 링크가 `?page=&page=N`. 빵 목록 UI 조건이 `paginator.count > 1`(항목 수)이라 한 쪽이어도 이동 UI 표시 | 코드 | BREAD-001 |
| S-9 | 검색 결과에 쪽 이동 UI 없음, 라벨 "Bread"만 콜론 없음 | 코드 | SEARCH-004 |
| S-10 | `StandardPage.introduction` 미출력, 폼 템플릿이 모델에 없는 `page.intro` 참조 | 코드 | PAGE-001, -003 |
| S-11 | 죽은 코드: `sidebar_menu.html`·`table_of_contents_menu.html`(없는 템플릿태그 참조), `gallery.html` 미정의 변수 | 코드 | PAGE-002 |
| S-12 | 이미지 블록 캡션 비어도 " - " 출력, 제목 블록 `size=''`이면 제목 소실 | 코드 | PAGE-009 |
| S-13 | `BreadIngredient` 5건이 어떤 빵과도 연결되지 않음(재료 경로 미사용), BreadType에 `asdf` 잔여 데이터 | 관측 | BREAD-003 |
| S-14 | `\|safe` 3곳(`field.help_text`, `page.promo_text`, `search_description`)이 **편집자 입력을 이스케이프 없이** 출력(저장형 XSS 경로, 편집자 권한 필요) | 코드 | HOME-001, PAGE-003, SEARCH-001 |
| S-15 | `lat_long` 범위 미검증(`999,999` 통과). 영업시간 개장>폐장·요일 중복·`closed`+시간 동시 입력 허용 | 코드 | LOC-003, LOC-005 |
| S-16 | Site 레코드가 `127.0.0.1:8000` 하드코딩 → API·사이트맵 절대 URL이 서버 포트와 다름 | 관측 | API-008, DATA-003 |
| S-17 | 홈 추천 대상 페이지가 비공개일 때 동작 미확인. `help_text`는 3/3/6, 실제 템플릿은 4/3/6 | 코드/미확인 | HOME-002 |
| S-18 | 이미지 삭제 시 StreamField JSON의 id가 깨진 참조로 남음. People 삭제(CASCADE) 시 글의 저자가 0명이 될 수 있음 | 코드 | DATA-006, BLOG-004 |
| S-19 | `debug_toolbar`가 운영에도 앱·미들웨어·URL에 상시 등록(`INTERNAL_IPS`가 비어 UI만 안 보임) | 코드 | ENV-006 |
| S-20 | 인증 없는 API가 `fields=*`로 `seo_title`·`search_description` 등 공개(공개 페이지 정보라 낮음) | 관측 | API-007 |
| S-21 | 로그인 잠금·레이트리밋 없음, CSRF·세션 쿠키 `Secure` 없음, CSP·HSTS 없음 | 코드/추정 | ADMIN-001, ENV-004 |
| S-22 | `@route`가 같은 이름(`tag_archive`)을 두 번 사용 → 역방향 조회가 모호. `serve_preview` 시그니처 | 코드 | BLOG-003 |
| S-23 | 검색 색인이 `save()`만으로 갱신되는지, `update_index`가 필수인지 | 추정 | ENV-003, 전반 |
| S-24 | **데이터 공백**: 비공개·예약 게시, 보기 제한, 문서, Revision(0건) 모두 현재 DB에 없어 관측 불가 | 관측 | DATA-005, API-003 |
| S-25 | production 설정 미실행(`dj_database_url` 없음), 임시 SECRET_KEY가 워커마다 달라질 수 있음 | 코드/미확인 | ENV-005 |
| S-26 | `date_published=None`의 정렬 위치, 빵 정렬이 `first_published_at` 동률에 취약(2차 키 없음) | 코드 | BLOG-001, BREAD-001 |
| S-27 | 모든 본문은 `blank=True`인데 `FormPage.body`만 필수 | 코드 | PAGE-003 |

**확인하지 못한 것(실행 제약)**: 폼 POST의 실서버 동작, 관리자 화면 내부(자격 없음), `load_initial_data` 서버 실행(쓰기), 빵 12/13개·검색 10/11건 경계(데이터 부족), embed 렌더링(외부 호출), Google Maps 렌더, 모바일 메뉴 접힘(브라우저).

---

## 7. 이관 민감 영역 매핑 (영향 기능 선별 근거)

| 구 API·설정 (코드 위치) | 영향 기능 |
|---|---|
| `wagtail.core` 임포트 11개 .py + 마이그레이션 | 거의 전부(HOME·PAGE·BLOG·BREAD·LOC·SEARCH·API·ADMIN·DATA·ENV) |
| `StreamFieldPanel`·`ImageChooserPanel`·`PageChooserPanel`·`SnippetChooserPanel` | PAGE-009, ADMIN-002·005, HOME-001 |
| `StreamField`(JSON 저장 형식 변환) | DATA-001·002, PAGE-009, BLOG·BREAD·LOC 본문 |
| `wagtail.contrib.modeladmin`(`wagtail_hooks.py`) | ADMIN-006 |
| `RoutablePageMixin` + `@route` | BLOG-003 |
| 템플릿의 `self` 컨텍스트 변수(`calling_page=self` 등) | PAGE-005·007, 전 화면 `<title>` |
| `Site.find_for_request` | 전 화면(메뉴) |
| `Query.get().add_hit()` | SEARCH-005 |
| 설정 `USE_L10N`·`STATICFILES_STORAGE`·`DEFAULT_FILE_STORAGE`·`elasticsearch5` | ENV-001·003·005 |
| `debug_toolbar` 상시 로드 | ENV-006 |
| `pkg_resources` 사용(`wagtailfontawesome`) — Python 3.12 기본 환경에 없음 | ENV-001, 전체 기동 |

이 표는 확장성 에이전트가 **코드 위치는 직접 읽고, 목표 판 변경 내용은 지식으로 추정**한 것이다. 확정은 Wagtail 8.1·Django 6 릴리스 노트 전문으로 한다(→ `docs/references/2026-12-15-이관-참조-리포트.md`).

---

## 8. 최종 검토

### 8-1. 점검 결과
| 점검 | 결과 |
|---|---|
| ID 형식(대문자·3자리·사전 도메인) | 59개 모두 통과(§8-3 스크립트 검사) |
| ID 중복 | 없음 |
| 기존 ID 24개 승계 | 모두 존재, 의미 유지(SEARCH-001·ADMIN-001은 범위 조정 표시) |
| 누락 | 라우트(`urls.py`), 페이지 모델 11종, 스니펫 5종, StreamField 블록 5종, 템플릿 태그 3종, 관리 명령, API 3종, 설정 변형을 각각 하나 이상의 기능에 연결 |
| 중복 | 같은 동작을 두 번 정의한 ID 없음(홈 CTA는 HOME-001에 통합, 쪽 나눔은 도메인별로 분리) |
| 구현 단위 정의 여부 | 함수·클래스명을 기능 정의로 쓰지 않음(근거 줄에만 표기) |

### 8-2. 데이터 구축 가능성
| 구분 | 기능 수 | 비고 |
|---|---|---|
| 현재 fixture(`G-0`)만으로 검증 가능 | 31 | 읽기 화면·API·건수 (나머지 28개를 뺀 값) |
| 팩토리 데이터가 필요(경계·상태·시각·권한) | 23 | HOME-002, PAGE-002·004·005·008, BLOG-001·003·004, BREAD-001·003, LOC-001·003·004·005, SEARCH-004, API-003·006·007, ADMIN-003·007, DATA-003·005·006 |
| 브라우저·외부 의존 등 **환경 도입 결정 필요** | 3 | FRONT-001, PAGE-009(embed), ENV-003(ES 분기) |
| 도구 설치 필요 | 2 | ENV-007(`pip-audit`), ENV-005(production 의존성) |

(네 분류는 서로 겹치지 않으며 합계 59. 분류 기준은 "그 기능의 경계·상태·권한 케이스를 현재 데이터로 만들 수 있는가"다.)

### 8-3. 커버리지 적절성
- 읽기 화면은 기준값(골든)으로 충분히 덮여 있다. 약한 곳: **경계값 12/13/10/11/20/21**, **비공개·예약·보기 제한 상태**, **권한별(편집자·모더레이터)**, **시간 의존**, **환경 변형**.
- 이 약점은 모두 §3의 `B-*` 세트와 팩토리로만 보완 가능하며, 기존 `G-0` 골든은 건드리지 않는다.

### 8-4. 레지스트리 반영 계획 (이 단계에서는 하지 않음)
1. `features.json`에 신규 35개 추가(`status`: 검증 대상이 아직 없으면 `planned`), 기존 24개는 `sources`·`spec`만 보완.
2. 기존 테스트의 `covers`를 확장: `T-SEARCH-001-FUNC-001` → SEARCH-001·002·004, `T-ADMIN-001-FUNC-001` → ADMIN-001·ADMIN-003(기준값 필요 시 재기록 대신 신규 테스트).
3. 새 테스트는 CLAUDE.md §6 표준(Given–When–Then, 팩토리, subTest, `@test_id`)을 따른다.
4. 반영 후 `check_traceability.py`로 형식·중복·누락·끊어진 참조를 검증한다.

---

## 9. 결정이 필요한 사항

1. **의심 동작(S-n)의 테스트 고정 방침** — 선택지
   - (권장) **원본 그대로 고정하고 `known_bug` 표시**: 이관 후 값이 달라지면 사람이 허용 여부를 판단. 기대값은 원본에서만 기록한다는 규칙과 일치.
   - 버그는 **수정된 동작을 기대값**으로: 이관 중 코드 수정이 필요해져 "기능 유지" 조건과 충돌.
   - 버그는 제외: 이관 중 조용히 바뀔 수 있음.
2. **작업본 DB의 검색 기록 13행** — 그대로 둘지, 원본 3건만 남기고 정리할지. 업그레이드 시작 전 DB 사본(기준점) 생성과 같이 결정한다.
3. **`SEC` 도메인 신설 여부** — 지금은 보안 항목을 기존 도메인에 넣고 `관점` 태그로 구분했다. 신설하면 용어 사전과 ID 일부가 바뀐다.
4. **브라우저 자동화 도입** — FRONT-001(메뉴 접힘)과 지도·embed 렌더 검증에 필요하다. Playwright MCP는 등록돼 있다.
5. **`pip-audit` 설치 승인** — ENV-007용. 별도 환경에서 실행한다.
6. **다음 단계 범위** — 레지스트리 반영(§8-4) 후 팩토리·경계 테스트 구축으로 넘어갈지.
