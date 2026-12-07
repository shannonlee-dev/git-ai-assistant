# AI Git 커밋·PR 초안 생성기

## 프로젝트 소개

Git 변경을 읽어 AI API로 커밋 제목과 PR 초안을 만드는 Python CLI입니다. 기본 대상은 스테이징된 변경(`git diff --cached`)이고, `pr --base <브랜치>`로 브랜치 비교도 할 수 있습니다. 결과는 터미널에 출력하고 클립보드에 복사합니다.

커밋, push, GitHub PR 생성은 하지 않습니다. AI 결과는 초안이므로 사람이 검토한 뒤 직접 적용합니다.

## 핵심 특징

- Conventional Commits 형식 커밋 제목: 한 줄, 50자 이내 권장, 최대 72자
- PR 초안: 제목 최대 80자, 본문은 `Why` → `What` → `How to Test` 순서, 섹션마다 내용 있는 불릿 1개 이상
- AI는 JSON 데이터만 만들고, 검증을 통과한 데이터만 Python이 Markdown으로 조립
- 형식이 틀린 응답은 검증 실패 이유를 붙여 1회만 다시 요청하고, 다시 틀리면 결과를 출력하지 않고 종료. 기본 문구나 임의 제목으로 채우지 않음
- 실행당 API 요청 최대 2회, 실제 호출 횟수를 로그로 출력
- 안전 모드 기본 켜짐: 현재 API Key·비밀값·이메일 마스킹, `.env`·개인 키·인증서 diff 제외, 10파일·200줄·16,000바이트 제한
- 클립보드 자동 복사 기본 켜짐(macOS `pbcopy`, Windows/WSL `clip.exe`, Linux `wl-copy`·`xclip`·`xsel`)
- `.ai-gitgen.yml`로 팀 컨벤션 적용. 필수 조건은 강화만 가능
- API를 부르지 않는 `--dry-run`과 비용 없는 `mock://` 모의 실행

## 아키텍처

`CLI → Git 변경 수집 → 안전 처리 → 프롬프트 → AI API → 응답 검증·조립 → 출력 → 클립보드` 순서입니다.

```mermaid
flowchart LR
    CLI["cli.py<br/>입력 해석"] --> Runner["runner.py<br/>실행 흐름"]
    Runner --> Git["git_tools.py<br/>변경 수집"]
    Runner --> Config["config.py<br/>팀 규칙"]
    Git --> Safety["safety.py<br/>마스킹·제외·제한"]
    Safety --> Prompt["prompts.py<br/>입력 계약"]
    Config --> Prompt
    Prompt --> Client["ai_client.py<br/>HTTP"]
    Client --> Responses["responses.py<br/>JSON 검증·Markdown 조립"]
    Responses -- "형식 오류: 1회 재요청" --> Prompt
    Responses --> Output["터미널 출력"]
    Output --> Clipboard["clipboard.py<br/>복사"]
```

| 모듈 | 맡는 일 | 분리한 이유 |
| --- | --- | --- |
| `cli.py` | 옵션 해석과 값 검증(temperature, max_tokens, 복사 대상) | 잘못된 입력을 Git·네트워크 작업 전에 거른다 |
| `runner.py` | 실행 순서, 재요청 정책, 호출 횟수 로그, 복사 시점 | 흐름을 한 곳에서 읽을 수 있게 하고 다른 모듈은 자기 일만 하게 한다 |
| `git_tools.py` | 읽기 전용 Git 명령으로 파일 목록·status·diff 수집 | Git 출력 형식이 바뀌어도 AI 호출 코드가 영향받지 않는다 |
| `safety.py` | 마스킹, 민감 파일 제외, 파일·줄·바이트 제한 | 외부로 나가는 데이터를 한 지점에서 통제하고 따로 테스트한다 |
| `prompts.py` | system(역할·원칙·출력 계약·팀 규칙)과 user(Git 데이터) 메시지 | 프롬프트만 고쳐 품질을 실험할 수 있다 |
| `ai_client.py` | Chat Completions HTTP 요청과 공급자 응답 봉투 해석 | 공급자 오류(인증, 429, 잘린 응답)와 출력 계약 오류를 구분한다 |
| `responses.py` | JSON 파싱·검증, Markdown 조립, 최종 형식 검사 | 길이·형식 규칙을 생성 로직과 떼어 단위 테스트한다 |
| `clipboard.py` | 운영체제별 복사 명령 선택과 실행 | 복사 실패가 생성 결과에 영향을 주지 않게 격리한다 |
| `config.py`, `config_parser.py` | `.ai-gitgen.yml` 읽기와 미션 상한 검사 | 표준 라이브러리만으로 제한된 YAML을 읽는다 |

### 설계 결정

**왜 JSON 응답인가.** AI에게 Markdown을 직접 쓰게 하면 섹션 이름이 바뀌거나(`How` 대 `How to Test`), 제목 앞에 `Title:` 같은 군더더기가 붙거나, 불릿 안의 `##`가 새 섹션처럼 보이는 문제를 문자열 후처리로 추측해야 합니다. JSON이면 필드 존재, 자료형, 빈 값, 줄바꿈을 정확히 검사할 수 있고, 섹션 이름·순서·체크리스트는 Python이 고정해서 조립하므로 AI가 구조를 바꿀 수 없습니다. 파싱은 표준 `json` 모듈로 하고 공급자 전용 structured output 기능에는 의존하지 않습니다. 응답 전체가 코드 블록 하나로 감싸진 경우만 벗겨 냅니다.

**왜 보정 대신 검증과 제한된 재생성인가.** 이전 구현은 내용이 빠지면 `chore: update <파일>` 같은 제목이나 `Summarize the implementation changes.` 같은 불릿을 넣어 성공 처리했습니다. 이런 결과는 형식만 맞을 뿐 변경을 설명하지 못하고, 사용자는 실패를 알아차리기 어렵습니다. 지금은 계약 위반을 이유와 함께 AI에게 돌려주고 1회만 다시 요청합니다. 두 번째도 실패하면 오류로 종료하고 클립보드도 건드리지 않습니다. 재요청을 1회로 제한한 이유는 비용 상한(실행당 최대 2회)을 지키기 위해서입니다. 인증 실패, 429, 네트워크 오류, 잘린 응답은 다시 보내도 같은 결과일 가능성이 커서 재요청하지 않습니다.

## 설치

Python 3.10 이상, [uv](https://docs.astral.sh/uv/), Git이 필요합니다. 실행 의존성은 표준 라이브러리뿐입니다.

```bash
uv sync --frozen                 # 이 저장소에서 개발·실행
uv run --frozen git-ai --help

uv tool install /절대/경로/git-ai-assistant   # 다른 저장소에서 git-ai 명령으로 사용
```

## AI 연결 설정

API Key는 코드나 설정 파일이 아니라 환경 변수로만 받습니다.

```bash
cp .env.example .env     # .env는 .gitignore에 포함되어 커밋되지 않습니다
# .env의 AI_API_KEY를 채운 뒤 현재 셸로 불러옵니다(.env를 자동으로 읽지 않습니다)
. ./.env
```

| 변수 | 동작 |
| --- | --- |
| `AI_API_KEY` | 필수. `Authorization: Bearer`로 전송 |
| `AI_API_BASE_URL` | OpenAI 호환 Chat Completions 주소. `--api-base-url`로도 지정 |
| `AI_MODEL` | 모델 이름. `--model`로도 지정 |

기본값은 Codyssey의 OpenAI 호환 게이트웨이(`https://copa.codyssey.kr/v1/chat/completions`)와 `gpt-5.4-mini`입니다. Codyssey API 콘솔에서 발급한 키(`sk-cody-…`)는 이 게이트웨이용이며 `api.openai.com`에서는 인증되지 않습니다.

2026-12-07에 이 게이트웨이에서 확인한 모델별 temperature 지원은 다음과 같습니다. 게이트웨이가 제공하는 모델 목록은 계정과 시점에 따라 바뀔 수 있습니다.

| 모델 | temperature 0~0.2 | temperature 1 |
| --- | --- | --- |
| `gpt-5.4-mini`(기본), `gpt-5.4` | 동작 | 동작 |
| `gpt-5-mini`, `gpt-5.5` | HTTP 502로 거부 | 동작 |

`gpt-5-mini`나 `gpt-5.5`를 쓰려면 `--temperature 1`을 함께 지정하세요. 502가 나면 오류 안내에도 같은 내용이 나옵니다. Gemini 키를 직접 쓰는 설정은 `.env.example`의 주석에 있습니다. `.env.openai.example`(api.openai.com, `gpt-4.1-mini`)은 주소 형식 예시이며 이 저장소에서 실제 호출로 검증하지 않았습니다.

## 사용법

명령은 Git 저장소 루트에서 실행합니다. 하위 디렉터리에서 실행하면 오류로 종료합니다.

```bash
git add <파일>               # 커밋 메시지와 기본 PR 초안은 스테이징된 변경만 봅니다
git-ai commit                # 커밋 제목 생성 + 클립보드 복사
git-ai pr                    # PR 제목·본문 생성 + 클립보드 복사
git-ai pr --base main        # main과 HEAD의 merge-base 이후 커밋으로 PR 초안 생성
```

- 스테이징하지 않은 변경과 추적하지 않는 파일은 근거로 쓰지 않고, 있으면 개수만 알려 줍니다.
- 변경이 없으면 API를 호출하지 않고 `변경 사항이 없습니다`를 출력한 뒤 종료합니다.
- `--base`는 커밋된 변경만 비교하며, 파일 목록과 diff 모두 같은 `merge-base..HEAD` 범위를 씁니다. 없는 브랜치를 지정하면 오류로 종료합니다.
- 실행하는 Git 명령은 모두 읽기 전용입니다(`status`, `diff`, `rev-parse`, `merge-base`, `branch --show-current`).

### 출력 예시

아래는 예제 저장소에서 기본 설정(Codyssey 게이트웨이, `gpt-5.4-mini`)으로 실제 실행한 결과를 그대로 옮긴 것입니다(`add_expense`에 0 이하 금액 검증과 테스트를 추가한 변경). 사용자 클립보드를 덮어쓰지 않으려고 `--no-copy`로 실행해 클립보드 로그는 없습니다. 스테이징되지 않은 변경 1개는 실험 결과를 저장한 디렉터리입니다.

```text
$ git-ai commit --no-copy
[INFO] 현재 브랜치: main
[INFO] Git status 수집 완료: 2개 파일 변경 감지
[INFO] 스테이징되지 않은 변경 1개는 대상에서 제외합니다. 포함하려면 git add 후 다시 실행하세요.
[INFO] Git diff 수집 완료: 29줄
[INFO] safe-mode 적용: 마스킹 0건, 민감 파일 제외 0개, diff 생략 파일 0개, 생략 줄 0줄, 생략 바이트 0
[INFO] AI API 요청 중... (model=gpt-5.4-mini, temperature=0.2, max_tokens=2048)
[INFO] AI API 호출 횟수: 1
[INFO] 커밋 메시지 생성 완료

--- Commit Message ---
feat: 지출 금액 검증과 메모 정리 추가
----------------------
```

```text
$ git-ai pr --no-copy
...
[INFO] AI API 호출 횟수: 1
[INFO] PR 초안 생성 완료

--- PR Title ---
지출 금액 검증과 메모 정리 추가

--- PR Body ---
## Why
- 0 이하 금액이 지출로 기록되는 것을 막기 위한 검증이 필요해 보임
- 메모 입력값의 앞뒤 공백을 정리해 저장하려는 의도로 보임

## What
- `expense.py`에 `InvalidAmountError` 예외를 추가하고, `add_expense`에서 `amount <= 0`이면 예외를 발생시키도록 변경함
- `add_expense`가 `memo.strip()`을 사용해 메모의 앞뒤 공백을 제거한 뒤 `ledger`에 저장하도록 변경함
- `test_expense.py`를 추가해 음수 금액 입력 시 `InvalidAmountError`가 발생하는지 검증함

## How to Test
- `pytest test_expense.py`를 실행해 음수 금액에 대해 `InvalidAmountError`가 발생하는지 확인
- `add_expense`에 양수 금액과 공백이 포함된 메모를 전달해 저장된 `memo`가 앞뒤 공백 없이 기록되는지 확인

## Checklist
- [ ] Latest main reflected before merge
- [ ] Conflicts resolved
- [ ] Validation or test result recorded
- [ ] Review comments resolved
```

`Why`의 "~의도로 보임"처럼 diff에서 확인되지 않는 이유는 추정으로 표시하도록 프롬프트가 요구합니다. `## Checklist`는 AI가 아니라 설정의 `pr.checklist`에서 도구가 붙입니다. 같은 diff로 temperature를 바꿔 본 결과는 [생성 파라미터와 실험](docs/generation-parameters.md)에 있습니다.

### 클립보드 자동 복사

생성에 성공하면 따로 옵션을 주지 않아도 결과를 복사합니다. 로그, 안내 문구, `---` 구분선은 복사하지 않습니다.

| 명령 | 복사 내용 |
| --- | --- |
| `git-ai commit` | 커밋 제목 |
| `git-ai pr`, `git-ai pr --copy`, `git-ai pr --copy full` | PR 제목 + 빈 줄 + 본문 |
| `git-ai pr --copy title` / `--copy body` | 제목만 / 본문만 |
| `--no-copy` | 복사하지 않음 |

- 응답 검증 실패, `--dry-run`, 변경 없음으로 끝나면 클립보드를 바꾸지 않습니다.
- 복사 명령이 없거나 그래픽 환경이 없으면 경고만 출력하고 종료 코드 0으로 끝납니다. 터미널 출력은 그대로 남습니다.
- 복사가 실제로 성공했을 때만 `클립보드에 복사했습니다`를 출력합니다.
- Linux는 `WAYLAND_DISPLAY`가 있으면 `wl-copy`, `DISPLAY`가 있으면 `xclip`→`xsel`, 둘 다 없거나 도구가 없으면 WSL의 `clip.exe`를 찾습니다. 명령은 인자 목록으로 실행하며 `shell=True`를 쓰지 않습니다.
- CLI 옵션이 설정 파일(`output.auto_copy`, `output.copy_target`)보다 우선합니다.

## 안전 모드와 한계

안전 모드는 기본으로 켜져 있고, 파일 목록·Git status·diff 세 입력 모두에 적용됩니다. 형식 오류 재요청도 같은 보호된 입력을 다시 씁니다.

| 처리 | 기준 |
| --- | --- |
| 정확한 문자열 마스킹 | 현재 `AI_API_KEY` 값(8자 이상). `--no-safe-mode`에서도 항상 적용 |
| 패턴 마스킹 | 이름이 `api_key`·`secret`·`token`·`password`·`credential` 등으로 끝나는 변수·필드의 값(따옴표 안 공백 포함), `Bearer` 토큰, `sk-`·`ghp_`·`github_pat_`·`AKIA`·`AIza`·`xox?-` 형식 키, JWT, 개인 키 블록, 이메일 |
| 민감 파일 diff 제외 | `.env`, `.env.*`(`.example`·`.sample`·`.template` 제외), `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.crt`, `*.cer`, `*.der`, `*.jks`, `*.keystore`, `id_rsa` 등 SSH 개인 키, `.netrc`, `.npmrc`, `.pypirc`, `credentials.json`. 파일 이름은 목록에 남겨 변경 사실만 알립니다 |
| 크기 제한 | `--max-files 10`(diff 파일 수와 파일 목록·status 행 수), `--max-diff-lines 200`, `--max-bytes 16000`(세 입력의 UTF-8 합계) |

- 16,000바이트는 200줄 × 80자 정도입니다. 보통의 diff는 줄 제한이 먼저 걸리고, 압축된 번들처럼 한 줄이 아주 긴 경우에만 바이트 제한이 걸립니다.
- 무언가 빠지면 `[WARN]`으로 알리고, AI에게도 일부가 생략되었다고 전해 보이는 내용만 근거로 쓰게 합니다.
- `--dry-run` 출력과 로그에는 diff 본문을 찍지 않습니다. 안전 모드를 끈 dry-run에서는 파일 이름도 찍지 않습니다.
- 마스킹은 알려진 패턴만 가립니다. 패턴에 없는 형식의 비밀값, 변수 이름이 평범한 값, 코드 주석 속 개인정보는 남을 수 있습니다. 반대로 `token = get_token()` 같은 코드 값도 가려질 수 있습니다. **마스킹만으로 민감정보가 모두 제거된다고 보장하지 않습니다.** 비밀값은 애초에 스테이징하지 말고, 실제 호출 전에 `--dry-run`과 `git diff --cached`로 보낼 내용을 확인하세요.
- `--no-safe-mode`는 현재 API Key 원문 외의 모든 보호를 끕니다.

## API 요청 횟수와 비용

- 정상이면 생성 명령 1회당 요청 1회, 형식 오류 재생성을 포함해도 최대 2회입니다. 성공·실패와 관계없이 `[INFO] AI API 호출 횟수: N`을 출력합니다.
- 인증 실패(401/403), 요청 제한(429), 서버 오류(5xx), 네트워크 오류, 타임아웃(30초), 잘린 응답은 재요청하지 않습니다. 429는 `Retry-After` 헤더가 있으면 함께 보여 줍니다.
- 오류 메시지에는 현재 API Key 원문이 들어가지 않도록 가립니다.
- 무료 등급은 분당 요청 수가 작을 수 있습니다. 개발 중 확인은 `--dry-run`이나 `mock://`을 먼저 쓰세요.

## 팀 컨벤션 설정

대상 저장소 루트의 `.ai-gitgen.yml`을 먼저 쓰고, 없으면 패키지 기본 규칙(`src/ai_gitgen/default-rules.yml`)을 씁니다. `--config`로 경로를 지정할 수도 있습니다.

```yaml
commit:
  prefixes: [feat, fix, docs, test, chore, refactor]
  scope_required: false      # true면 feat(api): 처럼 범위 필수
  subject_max_length: 72     # 10~72. 72 초과는 설정 오류

pr:
  title_max_length: 80       # 10~80. 80 초과는 설정 오류
  sections:                  # Why, What, How to Test를 이 이름·순서로 포함. 추가 가능
    - Why
    - What
    - How to Test
  tone: concise, factual, review-focused, and action-oriented
  checklist:                 # 선택. 도구가 '- [ ] 항목'으로 붙임
    - Conflicts resolved

output:                      # 선택. 없으면 아래 기본값
  auto_copy: true
  copy_target: full          # full, title, body
```

- 팀은 길이 상한을 낮추거나, 범위를 필수로 하거나, 섹션(예: `Risks`)을 추가해 조건을 **강화**할 수 있습니다. 추가 섹션도 AI 응답 JSON의 필드(`risks`)가 되어 불릿 1개 이상이 필요합니다.
- 필수 섹션을 빼거나, 이름·순서를 바꾸거나, 상한을 넘기면 실행 전에 설정 오류로 종료합니다(종료 코드 2).
- 문법은 표준 라이브러리로 읽는 YAML 부분집합입니다: 최상위 섹션, `키: 값`, `- 항목` 목록, `[a, b]` 한 줄 목록, `#` 주석.

## dry-run과 모의 실행

```bash
git-ai commit --dry-run                         # API 호출 0회. 전송량·팀 규칙·보낼 파일 목록 요약
git-ai pr --api-base-url mock://pr --no-copy    # 키 없이 고정 모의 응답으로 전체 흐름 실행
git-ai commit --api-base-url mock://invalid     # 형식 오류 → 1회 재요청 → 실패 흐름 확인
git-ai commit --api-base-url mock://error       # 401 오류 처리 확인
git-ai commit --api-base-url mock://commit --no-copy | git-ai validate-output   # 출력 계약 검사
```

`mock://` 응답도 실제 응답과 같은 파서·검증을 거칩니다. 모의 실행에는 `AI_API_KEY`가 필요하지 않습니다.

## 생성 파라미터

`--temperature`(0~2, 기본 0.2)와 `--max-tokens`(50~8192, 기본 2048)를 CLI로 바꿀 수 있습니다. 두 값의 의미, 기본값을 정한 근거(실측), 재현 가능한 비교 명령은 [생성 파라미터와 실험](docs/generation-parameters.md)에 있습니다. 옵션 전체와 종료 코드는 [사용법](docs/usage.md)에 있습니다.

## 검증

```bash
make check   # 문법·문서 링크 검사 + ruff lint + ruff format 검사
make test    # 전체 pytest
make smoke   # 실제 프로세스로 CLI를 실행하는 smoke 마커 테스트만
make build   # 패키지 빌드
```

테스트는 실제 API Key, 네트워크, 시스템 클립보드 없이 돕니다. HTTP는 `urlopen`을 가짜로 바꿔 최종 요청 payload를 직접 검사하고, 클립보드는 `subprocess.run`과 명령 탐색을 가짜로 바꿉니다. Git은 임시 저장소에서 실제 `git`으로 검사합니다.

| 영역 | 검사하는 상황 |
| --- | --- |
| Git | 스테이징 변경, 변경 없음, 스테이징 안 한 변경만 있음, 일부만 스테이징, 추가·삭제·이름 변경·한글 파일명, 첫 커밋 전, 루트 밖·저장소 밖, `--base` merge-base 범위, 없는 기준 브랜치, 저장소 상태 불변 |
| 출력 | 커밋 제목 72/73자, PR 제목 80/81자, 필드 누락, 자료형 오류, 빈 불릿·자리표시자, 제목·불릿 줄바꿈, 섹션 누락·순서, `##` 삽입, 기본 문구로 채우지 않음 |
| 재생성 | 1회 재요청 후 성공, 2회 연속 실패 시 출력·복사 없음, 세 번째 응답이 있어도 2회에서 멈춤, API 오류는 재요청 없음 |
| API | 키 누락, 401, 429(`Retry-After`), 네트워크 오류, 타임아웃, 잘못된 URL, 빈 응답·null·비문자열 content, `finish_reason=length`, 요청 파라미터 전달, 오류 메시지 키 노출 방지 |
| 안전 모드 | 최종 HTTP payload(재요청 포함)의 마스킹, 따옴표 비밀번호, 현재 API Key, 이메일, 민감 파일 제외, 파일·줄·바이트 제한, 긴 한 줄 처리 시간, dry-run 출력, 켬/끔 차이 |
| 클립보드 | 기본 자동 복사, 커밋·PR 대상별 복사, `--no-copy`·설정 우선순위, 운영체제별 명령 선택, 명령 부재, 복사 실패 시 출력 유지 |

실제 공급자 호환성은 자동 테스트 범위가 아닙니다. 실측 기록은 [생성 파라미터와 실험](docs/generation-parameters.md)에 있습니다.

## AI 결과를 검토해야 하는 이유

이 도구가 보장하는 것은 **형식**(길이, 한 줄 제목, 섹션 구조, 내용 있는 불릿)입니다. **내용의 사실성**은 검증하지 않습니다.

- AI는 diff에 없는 변경 이유를 그럴듯하게 지어낼 수 있습니다. 프롬프트로 추정 표시를 요구하지만 지켜진다는 보장은 없습니다.
- 안전 모드 제한으로 일부 파일이나 줄이 빠지면 결과가 변경 전체를 대표하지 못합니다.
- `How to Test`는 확인 방법 제안일 뿐 실제로 실행한 결과가 아닙니다.
- 커밋 제목의 접두사(`feat`/`fix`)는 릴리스 노트나 버전 결정에 쓰일 수 있어, 잘못 붙으면 영향이 큽니다.

복사된 결과를 그대로 붙여 넣기 전에 diff와 대조하고 필요한 부분을 고쳐서 쓰세요.
