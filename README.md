# AI Git 커밋·PR 초안 생성기

## 프로젝트 소개

Git 변경을 읽어 AI API로 커밋 제목과 PR 초안을 만드는 Python CLI입니다. 결과를 터미널에 출력하고 클립보드에 복사합니다. 커밋·push·PR 생성은 하지 않으며, 결과는 사람이 검토한 뒤 적용합니다.

## 핵심 특징

- **커밋 제목**: Conventional Commits, 한 줄, 50자 권장·최대 72자
- **PR 초안**: 제목 최대 80자, 본문 `Why` → `What` → `How to Test`, 섹션마다 불릿 1개 이상
- **검증 우선**: AI는 JSON만 만들고 Python이 검증 후 Markdown을 조립. 틀리면 이유를 붙여 1회만 재요청하고, 또 틀리면 출력 없이 종료
- **비용 상한**: 실행당 API 요청 최대 2회, 호출 횟수 로그
- **안전 모드(기본)**: 비밀값·이메일 마스킹, `.env`·개인 키 diff 제외, 10파일·200줄·16,000바이트 제한
- **자동 복사(기본)**: `pbcopy`, `clip.exe`, `wl-copy`, `xclip`, `xsel`
- **팀 컨벤션**: `.ai-gitgen.yml`로 규칙 강화(완화 불가)

## 아키텍처

```mermaid
flowchart LR
    CLI[cli] --> Runner[runner]
    Runner --> Git[git_tools] --> Safety[safety] --> Prompt[prompts] --> Client[ai_client]
    Client --> Responses[responses]
    Responses -- 형식 오류 시 1회 --> Client
    Responses --> Out[출력] --> Clip[clipboard]
```

| 모듈 | 역할 |
| --- | --- |
| `cli.py` | 옵션 해석·값 검증 |
| `runner.py` | 실행 순서, 재요청 정책, 호출 횟수, 복사 시점 |
| `git_tools.py` | 읽기 전용 Git 명령으로 파일 목록·status·diff 수집 |
| `safety.py` | 외부로 나가는 입력의 마스킹·제외·크기 제한 |
| `prompts.py` | system(역할·원칙·출력 계약·팀 규칙)과 user(Git 데이터) 메시지 |
| `ai_client.py` | HTTP 요청과 공급자 응답·오류 해석 |
| `responses.py` | JSON 검증, Markdown 조립, 최종 형식 검사 |
| `clipboard.py` | OS별 복사 명령 실행 |
| `config.py` | `.ai-gitgen.yml` 읽기와 미션 상한 검사 |

**왜 JSON인가**: Markdown을 직접 받으면 섹션 이름 변형이나 불릿 속 `##` 같은 문제를 추측으로 고쳐야 합니다. JSON은 필드·자료형·빈 값을 정확히 검사할 수 있고, 섹션 구조는 Python이 고정합니다. 공급자 전용 structured output 기능에는 의존하지 않습니다.

**왜 보정 대신 재요청인가**: 빠진 내용을 기본 문구로 채우면 형식만 맞는 무의미한 결과가 성공처럼 보입니다. 재요청은 비용 상한을 위해 1회로 제한하고, 인증·429·네트워크 오류·잘린 응답은 다시 보내도 같을 가능성이 커서 재요청하지 않습니다.

## 시작하기

Python 3.10+, [uv](https://docs.astral.sh/uv/), Git이 필요합니다. 실행 의존성은 표준 라이브러리뿐입니다.

```bash
uv sync --frozen                            # 이 저장소에서 실행
uv tool install /절대/경로/git-ai-assistant  # 다른 저장소에서 git-ai로 사용
export AI_API_KEY="발급받은 키"              # 코드·파일에 저장하지 않음
```

기본 연결은 Codyssey OpenAI 호환 게이트웨이(`https://copa.codyssey.kr/v1/chat/completions`)와 `gpt-5.4-mini`입니다. `AI_API_BASE_URL`, `AI_MODEL` 또는 `--api-base-url`, `--model`로 바꿀 수 있습니다(예시: `.env.example`).

- Codyssey 키(`sk-cody-…`)는 `api.openai.com`에서 인증되지 않습니다.
- `gpt-5-mini`·`gpt-5.5`는 temperature 1만 받으므로 `--temperature 1`이 필요합니다(2026-12-07 확인).
- 모델 목록과 할당량은 계정마다 다르니 공급자 콘솔에서 확인하세요.

## 사용법

Git 저장소 루트에서 실행합니다.

```bash
git add <파일>
git-ai commit             # 스테이징된 변경 → 커밋 제목
git-ai pr                 # 스테이징된 변경 → PR 초안
git-ai pr --base main     # main과의 merge-base 이후 커밋 → PR 초안
git-ai commit --dry-run   # API 호출 없이 보낼 입력 요약
```

- 스테이징하지 않은 변경은 근거로 쓰지 않습니다. 변경이 없으면 API를 호출하지 않고 종료합니다.
- `--base`는 파일 목록과 diff에 같은 `merge-base..HEAD` 범위를 씁니다.
- 결과는 자동 복사됩니다. `--no-copy`로 끄고, PR은 `--copy title|body|full`로 대상을 고릅니다. 검증 실패·dry-run·변경 없음이면 클립보드를 바꾸지 않고, 복사 실패는 경고만 합니다.
- 키 없이 흐름을 확인하려면 `--api-base-url mock://commit`(`mock://pr`, `mock://invalid`, `mock://error`)을 씁니다.

옵션 전체, 출력 계약, 오류별 동작은 [사용법](docs/usage.md)에 있습니다.

### 출력 예시

예제 저장소에서 기본 설정으로 실제 실행한 결과입니다(`--no-copy`, 제외된 1개는 실험 출력 폴더).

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

diff로 확인되지 않는 이유는 "~로 보임"처럼 추정으로 표시하게 합니다. `Checklist`는 AI가 아니라 설정에서 도구가 붙입니다.

## 안전 모드와 한계

기본으로 켜져 있고 파일 목록·status·diff와 재요청에 모두 적용됩니다.

- **마스킹**: 현재 API Key 원문(안전 모드를 꺼도 적용), `password`·`token`·`api_key` 등으로 끝나는 이름의 값(따옴표 포함), Bearer·`sk-`·`ghp_`·`AKIA`·`AIza` 형식 키, JWT, 개인 키 블록, 이메일
- **diff 제외**: `.env*`(템플릿 제외), `*.pem`, `*.key`, `*.crt` 등 인증서, SSH 개인 키, `.netrc`·`.npmrc`·`.pypirc`. 파일 이름은 남깁니다
- **크기 제한**: `--max-files 10`, `--max-diff-lines 200`, `--max-bytes 16000`. 빠진 내용이 있으면 경고하고 AI에도 알립니다
- 로그와 dry-run에는 diff 본문을 출력하지 않습니다.

**마스킹이 모든 민감정보 제거를 보장하지는 않습니다.** 알려진 패턴 밖의 값은 남고, 반대로 평범한 코드 값이 가려지기도 합니다. 비밀값은 스테이징하지 말고 `--dry-run`으로 먼저 확인하세요. `--no-safe-mode`는 API Key 원문 마스킹 외의 보호를 모두 끕니다.

## 팀 컨벤션

대상 저장소의 `.ai-gitgen.yml`, 없으면 패키지 기본 규칙(`src/ai_gitgen/default-rules.yml`)을 씁니다.

```yaml
commit:
  prefixes: [feat, fix, docs, test, chore, refactor]
  scope_required: false
  subject_max_length: 72        # 10~72
pr:
  title_max_length: 80          # 10~80
  sections: [Why, What, How to Test]   # 이 순서 필수, 섹션 추가 가능
  tone: concise, factual, review-focused, and action-oriented
  checklist: [Conflicts resolved]      # 선택
output:                         # 선택, 기본값
  auto_copy: true
  copy_target: full             # full | title | body
```

상한을 낮추거나 범위를 필수로 하거나 섹션을 추가하는 **강화**만 허용합니다. 필수 섹션을 빼거나 바꾸거나 상한을 넘기면 실행 전에 설정 오류(종료 코드 2)가 납니다.

## 생성 파라미터

`--temperature`(0~2, 기본 0.2)는 토큰 선택 분포를 조절할 뿐 출력 길이를 늘리지 않고, 0이어도 같은 결과를 보장하지 않습니다. `--max-tokens`(50~8192, 기본 2048)는 생성 토큰의 상한이지 목표 길이가 아닙니다. 상한에 걸려 잘린 응답은 버리고 값을 늘리라고 안내합니다. 실측과 재현 명령은 [생성 파라미터와 실험](docs/generation-parameters.md)에 있습니다.

## 검증

```bash
make check   # 문서 링크 + ruff lint/format
make test    # 전체 pytest (API 키·네트워크·시스템 클립보드 불필요)
make smoke   # 실제 프로세스로 CLI 실행
make build
```

HTTP는 가짜 `urlopen`으로 최종 payload를 검사하고, Git은 임시 저장소에서 실제 `git`으로, 클립보드는 `subprocess` 모킹으로 검사합니다. 실제 공급자 호환성은 자동 테스트 범위가 아닙니다.

## AI 결과를 검토해야 하는 이유

도구는 **형식**만 보장하고 **내용의 사실성**은 검증하지 않습니다. AI는 diff에 없는 이유를 지어낼 수 있고, 안전 모드 제한으로 일부 변경이 빠질 수 있으며, `How to Test`는 실행 결과가 아닌 제안입니다. 커밋 접두사가 틀리면 릴리스 노트나 버전 결정에도 영향을 줍니다. 붙여 넣기 전에 diff와 대조하세요.

## 라이선스

Copyright (c) 2026 Sangheon Lee. All rights reserved.

개인적·비상업적 용도로만 설치·실행·수정할 수 있습니다. 저작권자의 사전 서면 허락 없이 재배포(수정본 포함)하거나 상업적으로 이용할 수 없습니다. 자세한 내용은 [LICENSE](LICENSE)를 참고하세요.
