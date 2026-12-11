# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

static HTML/CSS: 브라우저로 바로 여는 단일 HTML 파일. 빌드 도구와 서버 없음. 그래프는 `presentation/figures/`의 PNG를 상대 경로로 참조한다.

## Users

아마추어 개발자 한 명. 작성자가 20분 동안 1:1로 화면을 넘기며 `git-ai`를 설명한다. 듣는 사람은 스테이징, merge-base, 마스킹, 출력 계약, temperature 같은 용어에 익숙하지 않을 수 있으므로 용어는 처음 나올 때 쉬운 말로 풀어 쓴다. 목적은 이 도구가 무엇을 하고, AI가 만든 결과를 왜 그대로 믿지 않으며, 그 판단을 코드 어디에서 하는지 이해하는 것이다. (`pilot/presentation`과 같은 형식으로 2026-12-11 작성)

## Product Purpose

Git 변경을 읽어 AI API로 커밋 제목과 PR 초안을 만드는 Python CLI(`git-ai`)를 설명한다. 수집 → 보호(안전 모드) → 요청과 출력 계약 → 팀 규칙과 생성 파라미터 → 검증과 남은 한계의 흐름을 따라가며, 각 단계에서 무엇을 막고 무엇을 사람에게 남기는지를 전달한다. 성공은 듣는 사람이 다른 AI 도구의 출력도 “형식은 코드가, 사실은 사람이” 확인하는 순서로 검토할 수 있게 되는 것이다.

## Positioning

일반론이 아니라 이 저장소의 실제 코드(`src/ai_gitgen/`), 실제 실행 로그(README 출력 예시, `presentation/demo.sh`), 실제 수치(실행당 최대 2회 요청, 10파일·200줄·16,000바이트, 테스트 195개, max_tokens·temperature 실측)로 설명한다. 모든 주장은 저장소 파일에 근거한다.

## Operating Context

- 발표: 노트북 화면 공유 또는 프로젝터, 키보드로 장 넘김.
- 혼자 읽기: 브라우저에서 파일을 직접 열어 넘겨 봄(`make pre`).
- 원본 자료: `README.md`, `docs/usage.md`, `docs/generation-parameters.md`, `src/ai_gitgen/*.py`, 그래프 `presentation/figures/*.png`(생성 스크립트 `presentation/figures/make_figures.py`), 데모 로그 `presentation/demo.sh`.

## Capabilities and Constraints

- 분량: 20분 1:1 설명용 19장 (`slides.html`). 강의 책 같은 장문 원고가 없어 상세판(`slides_full.html`)은 만들지 않았다.
- 언어: 한국어. 코드·파일명·명령·로그는 원문 그대로.
- 데모는 `mock://` 주소로 실행한다. API 키, 네트워크, 클립보드를 쓰지 않는다. 슬라이드의 비밀값은 모두 가짜다.
- max_tokens·temperature 수치는 `docs/generation-parameters.md`의 2026-12-07 실측이며 조건당 1~2회 표본이다.

## Brand Commitments

- 발표 자료는 일반적인 기술 발표 형식(흰 슬라이드, 큰 제목, 그래프)을 따른다. `pilot/presentation` 덱의 디자인 방향(2026-12-09 사용자 선택)을 그대로 이어 쓴다.
- 품질 기준: Apple 키노트(한 장에 메시지 하나, 절제된 타이포그래피), 구글 내부 기술 공유(내용 밀도와 읽기 쉬움).
- 그래프 색은 `presentation/figures/make_figures.py`와 맞춘다: 파랑 `#257de0`(통과·보이는 출력), 연파랑 `#9cc3ef`(보이지 않는 추론·두 번째 실행), 회색 `#bdbdbd`(중립), 주황 `#f47230`(거부·누락·잘림).

## Evidence on Hand

- 그래프 6개: `presentation/figures/01_tests_by_module.png` ~ `06_commit_prefixes.png`.
- 데모 로그: `bash presentation/demo.sh` (dry-run, 마스킹 결과, 마스킹 한계, mock PR, 형식 위반 2회).
- 테스트: `make test` 195 passed (2026-12-11).
- 지어낸 수치, 사례, 인용은 넣지 않는다. 저장소 파일과 실행 결과에 없는 수치는 쓰지 않는다.

## Product Principles

1. 주장마다 근거 파일과 함수·섹션 이름을 붙인다.
2. 막는 것과 못 막는 것을 같은 무게로 보여 준다(과잉·누락 마스킹, 형식만 보는 검증, 단정할 수 없는 실측).
3. 개념은 이 프로젝트의 실제 사례 하나로 설명한다.
4. 실행 순서(수집 → 보호 → 요청 → 검증 → 출력)를 그대로 따른다.
