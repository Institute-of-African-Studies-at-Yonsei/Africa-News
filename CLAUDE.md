# 아프리카 디지털·AI 격차 DB — 작업 규칙

이 저장소에서 작업하는 사람과 AI(Claude 등)는 작업 전에 이 문서를 먼저 읽고 따른다.
AI를 저장소에 직접 연결하지 않고 쓰는 경우에도, 이 문서 전체를 대화에 붙여넣은 뒤 작업을 요청한다.

## 1. 프로젝트 개요

- 운영: 연세대학교 아프리카연구원 (Institute of African Studies, IAS)
- 목적: 아프리카 54개국의 디지털 전환과 AI 격차에 관한 자료(통계·문서·뉴스)를 자동으로 수집하고,
  국가·연도·주제·자료유형·출처·갱신시점 기준으로 연결된 데이터베이스로 축적·공개
- 근거: 연구계획서 「아프리카 디지털·AI 격차 DB 플랫폼」의 DB 스키마(그림 6-1)
- 사이트: GitHub Pages 정적 사이트 (서버 없음). 데이터는 JSON 파일로 저장하고, 수집은 GitHub Actions가 자동 실행

## 2. 파일 구조와 담당

| 경로 | 역할 | 담당 |
|---|---|---|
| `index.html` | 자료 DB 페이지 (사이트 첫 화면): 뉴스·논문·보고서 검색과 필터 | 자료 DB 담당 · **상단 버튼 영역은 공유** (규칙 3-2) |
| `fetch_resources.py` | 뉴스(RSS·Google News)·논문(OpenAlex)·보고서 수집 → `resources.json`. 출처·검색어·주제 규칙은 파일 위쪽 `CONFIG`에서 수정 | 자료 DB 담당 |
| `resources.json` | 수집된 자료 누적본 (자동 생성, 직접 수정 금지). URL 기준 중복 제거, 뉴스는 약 18개월 뒤 정리 | 자동 |
| `manual_resources.json` | 직접 고른 자료를 손으로 추가하는 파일 (형식은 `README.md` 참고) | 자료 DB 담당 |
| `README.md` | 자료 DB 설명서 | 자료 DB 담당 |
| `data.html` | 지표 DB 페이지 | 지표 DB 담당 |
| `scripts/fetch_indicators.py` | World Bank 지표 수집 → `data/` | 지표 DB 담당 |
| `data/` | 지표 DB 데이터 (자동 생성, 직접 수정 금지) | 자동 |
| `data/manual/` | 직접 내려받아 변환한 지표 CSV (라이선스가 허용하는 것만). 현재 `oxford_gari_2025.csv`, `itu_datahub.csv`, `itu_idi.csv` | 지표 DB 담당 |
| `scripts/manual/` | 연 1회 수동으로 돌리는 변환 스크립트 (외부 패키지 사용 가능, Actions에서는 실행 안 함) | 지표 DB 담당 |
| `assets/africa_map.json` | 지표 DB 지도용 국경 데이터 (Natural Earth 1:50m, public domain). `scripts/manual/build_africa_map.js`로 생성. Somaliland는 Somalia에 합쳐 그리고, 서사하라는 회색 배경으로만 표시 | 지표 DB 담당 |
| `policy.html` | 정책 문서 DB 페이지: 국가별 디지털 전략·AI 전략 등 정책 문서 현황 (원문은 링크만) | 지표 DB 담당 |
| `data/manual/policy_documents.csv` | 정책 문서 목록 (손으로 관리). 형식은 아래 4절 policy_table 참고 | 지표 DB 담당 |
| `.github/workflows/update.yml` | 매일 09:00 KST 자료 DB 수집 (`fetch_resources.py`) | 자료 DB 담당 |
| `.github/workflows/indicators.yml` | 매월 1일 지표 수집 | 지표 DB 담당 |
| `.github/workflows/deploy.yml` | 사이트 배포. 파일이 올라오거나 자동 수집이 끝날 때마다 실행 (Settings → Pages → Source는 **GitHub Actions**) | 공유 · 수정 시 팀에 알림 |

새 기능은 **기존 파일을 크게 고치기보다 새 파일로 추가**하는 것을 원칙으로 한다.

## 3. 공동 작업 규칙

1. **항상 최신본을 기준으로 수정한다.** 웹에서 파일을 업로드하는 경우, 올리기 직전에 GitHub에서 최신 파일을 다시 받아 그 위에 수정한다. 예전 파일로 덮어쓰면 다른 사람의 수정이 사라진다.
2. **`index.html`을 고칠 때는 상단 버튼(📊 지표 DB, 📜 정책 DB, 🌍 한·아프리카재단, 연세대 아프리카연구원)을 그대로 둔다.** 이 버튼들은 사이트의 다른 페이지로 가는 유일한 길이다. 파일 전체를 새로 만들어 교체하는 경우에도 이 버튼들을 반드시 옮겨 넣는다. 수정 전에는 팀 단톡에 알린다.
3. **자동 생성 파일(`resources.json`, `data/*.json`, `data/csv/*`)은 손으로 고치지 않는다.** 수집 스크립트나 `manual_resources.json`을 고친다.
4. **새 워크플로(`.github/workflows/*.yml`)를 만들 때**는 push 직전에 `git pull --rebase`를 넣어, 다른 자동 작업과 동시에 실행돼도 충돌하지 않게 한다. 실행 시각은 기존 작업(매일 00:00 UTC, 매월 1일 01:17 UTC)과 겹치지 않게 정한다.
5. **수집 스크립트는 Python 표준 라이브러리만 사용한다** (`pip install` 없이 실행되도록). 외부 패키지가 꼭 필요하면 워크플로에 설치 단계를 추가하고 팀에 알린다.
6. **수집이 실패해도 기존 데이터를 지우지 않는다.** 실패 시 이전 데이터를 유지하도록 작성한다 (`scripts/fetch_indicators.py` 참고).
7. 커밋 메시지는 무엇을 바꿨는지 한 줄로 쓴다. 예: `보고서: ISS Africa RSS 추가`, `지표 DB: EGDI 추가`

### 연 1회 수동 갱신: Oxford Insights 정부 AI 준비도 지수
1. 새 연도 데이터 엑셀을 oxfordinsights.com에서 내려받는다.
2. `pip install openpyxl` 후 `python scripts/manual/convert_oxford_gari.py <엑셀> <연도>` 실행 → `data/manual/oxford_gari_<연도>.csv` 생성
3. CSV를 올리고 Actions에서 **Monthly Africa Indicators Update**를 실행하면 지표 DB에 반영된다.
4. 평가 체계가 바뀐 해에는 이전 연도 CSV를 그대로 두되, 화면 주석에 비교 불가를 적는다 (2025년판부터 6개 Pillar 체계).

### 수동 갱신: ITU DataHub 지표 (연 1회 권장)
1. https://datahub.itu.int/query 에서 지표를 고르고 국가는 **Africa + Arab States**(북아프리카 포함)를 선택해 CSV로 내려받는다. 대상 지표는 `scripts/manual/convert_itu_datahub.py`의 `SERIES`에 있다. 요금(Price Basket) 지표는 별도 자료라 따로 받는다.
2. `python scripts/manual/convert_itu_datahub.py <CSV1> [<CSV2> ...]` 실행 → `data/manual/itu_datahub.csv` 생성 (원본 CSV는 올리지 않는다)
3. CSV를 올리고 Actions에서 **Monthly Africa Indicators Update**를 실행한다.

### 연 1회 수동 갱신: ITU ICT 발전지수(IDI)
1. 최신판 IDI 데이터셋 엑셀을 내려받는다 (최신 파일에 2023년판부터의 시트가 모두 들어 있다).
2. `pip install openpyxl` 후 `python scripts/manual/convert_itu_idi.py <엑셀>` 실행 → `data/manual/itu_idi.csv` 생성
3. Year는 판(edition) 연도다. 각 판의 지표값은 대체로 2년 전 자료다. 2023년판부터 새 방법론이라 그 이전 IDI와는 섞지 않는다.

## 4. DB 스키마 (연구계획서 그림 6-1 기준)

모든 자료는 아래 공통 키로 연결한다.

- `Country_ID`: ISO 3자리 국가 코드 (예: `KEN`, `NGA`). 여러 나라를 다루는 자료는 `AFR`(아프리카 대륙 전체) 또는 해당 국가 코드 목록을 사용. 정책 DB에서 지역기구 문서는 기구 코드(`ECOWAS`, `SADC`, `EAC`, `IGAD`, `ECCAS`, `CEMAC`)를 쓰며, AU(`AFR`)와 함께 표 맨 위에 표시
- `Year`: 자료 기준 연도 (정수)
- `Source_ID`: `source_table`의 출처 ID

### country_table — `data/country.json`
`Country_ID`, `Country_Name`(한글), `Country_Name_EN`, `Region`(AU 지역: North/West/Central/East/Southern), `Income_Group`

### digitalx_table (디지털 전환 지표) — `data/digitalx.json`
`Country_ID`, `Year`, `Indicator_Category`, `Indicator_Code`, `Indicator_Name`, `Value`, `Unit`, `Source_ID`

`Indicator_Code`가 `IAS.`로 시작하는 지표는 연구원이 계산한 파생 지표다 (예: `IAS.FINDEX.GAP.GENDER` = 남성−여성 금융계좌 보유율, %p). 계산식은 `scripts/fetch_indicators.py`의 `GAPS`에 있다.

### codebook (변수 설명서, 영문) — `data/codebook.json`, `data/csv/codebook.csv`
`Indicator_Code`, `Table`, `Category_KO`, `Name_KO`, `Name_EN`, `Definition_EN`, `Unit`, `Source_ID`, `Source_Name`, `Original_Source_Note`, `License`, `Years`, `Countries`, `Shown_On_Site`
- World Bank 지표의 영문 이름·정의는 매월 수집 때 World Bank API에서 자동으로 가져온다.
- 수동 지표의 영문 이름·정의는 변환 스크립트가 만드는 `data/manual/*_meta.csv`에 있다. **새 지표를 추가할 때는 반드시 영문 이름과 정의를 함께 넣는다** (원 기관의 정의 문구를 우선 사용).
- 연구원 계산 지표(`IAS.`)의 영문 이름은 `GAPS`의 `name_en`, 정의는 계산식으로 자동 생성된다.

### aidivide_table (AI 격차 지표) — `data/aidivide.json`
`Country_ID`, `Year`, `AI_Dimension`, `Indicator_Code`, `Indicator_Name`, `Value`, `Unit`, `Source_ID`

### policy_table (정책 문서) — `data/manual/policy_documents.csv`
`Doc_ID`, `Country_ID`, `Doc_Type`(`digital_strategy`(국가 최상위 디지털 전략·디지털경제 마스터플랜. 분야별 전략은 넣지 않음) / `ai_strategy` / `ai_policy_framework` / `ai_guidelines`(윤리·이용 지침, 국가별 현황 집계에는 미포함) / `data_protection_law`(개인정보를 전반적으로 규율하는 일반법. 단독 법률뿐 아니라 디지털 법전의 개인정보 편이나 사이버보안·개인정보 통합법도 포함. 전자거래법·통신법 등의 개별 조항, 분야별 규정, 시행령·정책은 넣지 않음. 국회 제출·정부 승인 법안은 `draft`(화면 '법안'), 화면에서 `adopted`는 '제정'. 대륙 차원은 AU 말라보 협약) / `e_transactions_law`(전자거래·전자서명·신뢰서비스 일반법. 디지털 법전의 해당 편, 정보통신법 등 일반법 안의 전자거래 편 포함) / `e_commerce_law`(전자상거래를 규율하는 법. 소비자보호법·통신법 등 일반법은 전자거래·전자상거래를 다루는 별도 편·장·절을 둔 경우만 포함하고, 조항 한두 개만 있는 경우는 넣지 않음) / `e_commerce_strategy`(지역기구의 전자상거래 전략. 지역기구는 직접 입법하지 않는 경우가 많아 전략도 포함. 모델법은 `e_transactions_law`로 넣고 Note_KO에 비구속 모델법임을 적음) — 셋은 화면 '전자거래·전자상거래법' 탭에 함께 표시(전략은 '채택'·'초안'으로 표시) / 준비 중 탭용 종류(54개국 조사가 끝나면 `policy.html`의 `GROUPS`에서 `soon:true`를 지워 탭을 염. 그 전에도 '전체' 탭의 나라별 목록에는 표시): 사이버보안 `cybersecurity_strategy`·`cybersecurity_law`·`cybercrime_law`, 디지털 신원 `digital_id_law`·`digital_id_strategy`, 광대역·연결성 `broadband_plan`, 통신법 `telecom_law`(전자통신 규제법. 보류), 전자정부 `egov_strategy`, 디지털 보건 `digital_health_strategy`, 디지털 농업 `digital_agriculture_strategy`, 디지털 교육 `digital_education_strategy`, 핀테크·디지털 금융 `fintech_strategy`. 분야별 전략은 별도 문서를 넣고, 일반 전략(농업·보건·교육·금융포용 등) 안의 디지털 부분은 별도 장(章)이나 전략 축(pillar)으로 서 있을 때만 넣으며 Note_KO에 해당 부분을 적음. 본문 언급 수준이면 넣지 않음. 국가 디지털 전략과 같은 문서는 분야별 탭에 다시 넣지 않음), `Title`(원어 공식 명칭), `Year`, `Date`(YYYY-MM 또는 YYYY-MM-DD), `Status`(`adopted` / `draft` / `in_development` / `unclear` / `superseded`), `Issuing_Body`, `Official_URL`(정부·기관 공식 원문), `Reference_URL`(OECD 보고서·민간 게시본 등. 여러 개면 ` | `로 구분. oecd.ai 페이지는 브라우저에서 빈 화면으로 뜨는 경우가 많아 쓰지 않고, 공식 원문이 있으면 비워 둔다), `Verified`(`yes`: 사람이 링크를 직접 열어 확인(화면 '검수 완료') / `not_found`: 사람이 찾아봤으나 공개 원문을 찾지 못함(화면 '원문 찾지 못함') / `no`: 아직 검수 전(화면 '검수 전')). `yes`인데 `Official_URL`이 비어 있으면(정부 원문 없이 FAO·UN 등 게시본으로 확인) 화면에 '게시본 확인'으로 표시. 화면에서 `Status`의 `unclear`는 '불명확'으로 표시. `in_development`이면서 `Official_URL`이 없는 문서는 검수할 원문이 아직 없으므로 화면에 검수 표시를 하지 않음(`draft`는 원문을 못 찾으면 `not_found`), `Last_Checked`, `Note_KO`
- 문서 원문은 저장소에 올리지 않고 링크만 둔다. 공식 원문을 못 찾으면 `Official_URL`을 비우고 `Reference_URL`만 넣는다.
- 새 판이 나오면 이전 판은 지우지 않고 `Status`를 `superseded`로 바꾼다. 후속 문서가 없어도 목표 기간이 끝난 문서(예: 2021-2025 전략은 2026년부터)는 `superseded`로 바꾼다.
- 출처 간 정보가 엇갈리면 `unclear`로 두고 `Note_KO`에 적는다.
- 원문이 영어가 아니면 `Note_KO`에 '아랍어 원문', '불어 원문'처럼 적는다 (따로 언어 칸은 두지 않음).
- `Note_KO`에는 확인된 사실만 쓴다. 기사·보고서에서 나온 내용은 그 링크를 `Reference_URL`에 넣고 "OO 보도"처럼 출처를 밝히며, 추측("~로 보임")은 쓰지 않는다.

### source_table (자료 출처) — `data/source.json`
`Source_ID`, `Source_Name`, `Source_Type`, `Collection_Date`, `Update_Date`, `Verification_Status`, `Reliability_Level`, `Source_URL`, `License`, `License_URL`

### text_table (비정형 자료: 뉴스·보고서·정책문서)
현재 `resources.json`이 이 역할을 한다. 필드 대응: `id`→`Document_ID`, `country`→`Country_ID`, `date`→`Published_Date`·`Year`, `type`→`Document_Type`, `title`→`Title`, `source`→`Institution`, `authors`→`Authors`, `url`→`URL`, `keywords`→`Keywords`, `theme`→`Topics`. 향후 연구용으로 내보낼 때 아래 이름으로 변환한다.

| 필드 | 내용 |
|---|---|
| `Document_ID` | 고유 ID. 원문 URL을 기준으로 만들어 중복 수집을 막는다 |
| `Country_ID` | 관련 국가 코드 목록 (예: `["KEN"]`, `["AFR"]`) |
| `Year` | 발행 연도 |
| `Document_Type` | `news` / `report` / `policy` / `paper` 중 하나 |
| `Title` | 원문 제목 |
| `Institution` | 발행 기관 (예: Brookings, ISS Africa) |
| `Authors` | 저자 (없으면 빈 값) |
| `Published_Date` | 발행일 (YYYY-MM-DD) |
| `URL` | 원문 링크 |
| `Source_ID` | 출처 ID |
| `Keywords` | 매칭된 키워드 목록 |

### text_summary_table (AI 요약·태깅 결과) — AI API 도입 후 구현
`Document_ID`, `Keywords`, `Topics`, `Summary_Short`, `Summary_Long`, `LLM_Model`, `Prompt_Version`, `Extraction_Date`, `Validation_Status`(`auto` / `reviewed` / `rejected`)

### text_variable_table (문서에서 추출한 의미론적 변수) — 향후 구현
`Document_ID`, `Variable_Name`(예: `has_ai_strategy`, `regulation_level`, `priority_sectors`), `Value`, `Evidence`(근거 문장과 쪽수), `Validation_Status`

## 5. 수집 범위와 키워드

- 우선 주제: 아프리카의 **AI·디지털 전환**. 그 외에도 시사성 있는 아프리카 관련 자료는 폭넓게 수집한다.
- 공신력 있는 출처 위주: 국제기구, 정부·공공기관, 대학·싱크탱크, 주요 언론
- **구독이 필요한 유료 매체(Reuters, NYT, Financial Times, Bloomberg 등)는 수집하지 않는다.** 방문자가 원문을 열 수 없기 때문이다.
- 디지털·AI 관련 기본 키워드 (제목·요약에서 대소문자 구분 없이 매칭):
  `AI`, `artificial intelligence`, `digital`, `digitalization`, `digital transformation`, `internet`, `broadband`,
  `connectivity`, `data`, `fintech`, `mobile money`, `e-government`, `cybersecurity`, `technology`, `ICT`, `startup`
  (`AI`는 단어 경계로 매칭해 `said`, `Kenya-Rwanda` 같은 오탐을 막는다)

## 6. 저작권·게시 원칙

- **원문 전체나 문단을 복제·번역해 게시하지 않는다.** 제목, 발행 기관, 날짜, 원문 링크, 그리고 짧은 요약만 게시한다.
- 요약은 RSS·초록 등 공개된 설명을 바탕으로 **새로 작성한 2~3문장**으로 하며, 원문 문장을 그대로 옮기지 않는다.
- 기사·보고서의 이미지는 게시하지 않는다.
- AI가 만든 요약에는 "AI 생성 요약" 표시를 붙이고 `Validation_Status`로 검수 여부를 관리한다.
- 대용량 원문 PDF는 저장소에 올리지 않고 연구원 Dropbox에 보관한 뒤 링크만 기록한다.
- **새 데이터 출처를 추가할 때는 이용 조건(라이선스)을 먼저 확인**하고 `source_table`의 `License`, `License_URL`에 기록한다.
  재배포가 허용되지 않거나 조건을 확인할 수 없는 자료는 수치를 게시하지 않고 링크만 건다.
  - World Bank: CC BY 4.0 (World Bank가 보증하는 것처럼 표현 금지)
  - Oxford Insights Government AI Readiness Index: CC BY-SA 4.0 (가공 데이터도 같은 조건으로 공개)
  - ITU DataHub·IDI: CC BY-NC-SA 3.0 IGO (비상업 목적만, 가공 데이터도 같은 조건). 출처가 상업 제3자인 지표는 제외. IDI 엑셀 자체에는 라이선스 표기가 없으나 DataHub 이용 조건과 IDI 2026 보고서(CC BY-NC-SA 3.0 IGO)를 근거로 적용
  - UN E-Government Development Index(EGDI): UN 저작권(All rights reserved) → 수치 게시 금지, `data.html`의 "외부 지표 바로가기"에 링크만 둔다

## 7. 사이트 디자인 규칙

- `index.html`, `data.html`의 색상 변수(`--bg`, `--accent` 등)와 글꼴(DM Sans / DM Serif Display)을 그대로 쓴다.
- 새 페이지를 만들면 상단에 다른 페이지(자료 DB, 지표 DB, 정책 DB)로 가는 버튼을 반드시 넣는다.
- 외부 라이브러리는 CDN으로만 불러온다 (현재 Chart.js 4.4.1 사용).
