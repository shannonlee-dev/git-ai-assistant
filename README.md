# AI Git 커밋·PR 초안 생성기

스테이징한 Git 변경을 읽어 커밋 제목과 PR 초안을 만들어 주는 Python CLI(`git-ai`)입니다.

```text
$ git add expense.py test_expense.py
$ git-ai commit --no-copy
...
--- Commit Message ---
feat: 지출 금액 검증과 메모 정리 추가
----------------------
```

[소개](#프로젝트-소개) · [특징](#핵심-특징) · [시작하기](#시작하기) · [사용법](#사용법) · [팀 컨벤션](#팀-컨벤션) · [안전 모드와 한계](#안전-모드와-한계) · [검증](#검증) · [사용법 상세](docs/usage.md)

## 프로젝트 소개

커밋 메시지와 PR 설명을 매번 손으로 정리하는 일을 줄이려고 만들었습니다. `git-ai`는 diff를 AI API로 보내 초안을 받고, 형식을 검증한 뒤 터미널에 출력하고 클립보드에 복사합니다.

- 커밋·push·PR 생성은 하지 않습니다. 결과는 사람이 검토한 뒤 적용합니다.
- 실행 의존성은 Python 표준 라이브러리뿐입니다.
- OpenAI 호환 Chat Completions API라면 어디에나 연결할 수 있습니다.

## 핵심 특징

- **커밋 제목**: Conventional Commits 형식 한 줄. 50자를 권장하고 72자를 넘기지 않습니다.
- **PR 초안**: 제목은 80자 이내, 본문은 `Why` → `What` → `How to Test` 순서이고 섹션마다 불릿이 1개 이상 있습니다.
- **검증 우선**: AI는 JSON만 만들고 Markdown은 Python이 조립합니다. 형식이 틀리면 이유를 붙여 1회만 다시 요청하고, 또 틀리면 아무것도 출력하지 않고 끝냅니다.
- **비용 상한**: 실행당 API 요청은 최대 2회이고, 호출 횟수를 항상 출력합니다.
- **안전 모드(기본)**
  - 비밀값과 이메일을 마스킹합니다.
  - `.env`·개인 키 같은 파일은 diff에서 뺍니다.
  - 보내는 양을 10파일·200줄·16,000바이트로 제한합니다.
- **자동 복사(기본)**: `pbcopy`, `clip.exe`, `wl-copy`, `xclip`, `xsel` 중 있는 것으로 복사합니다.
- **팀 컨벤션**: `.ai-gitgen.yml`로 규칙을 더 엄격하게만 바꿀 수 있습니다.

## 아키텍처

```mermaid
flowchart LR
    CLI[cli] --> Runner[runner]
    Runner --> Git[git_tools] --> Safety[safety] --> Prompt[prompts] --> Client[ai_client]
    Client --> Responses[responses]
    Responses -- 형식 오류 시 1회 --> Client
    Responses --> Out[출력] --> Clip[clipboard]
```

Git 입력은 안전 처리를 거친 뒤에만 AI로 나갑니다. AI 응답은 `responses.py`의 검증을 통과해야 출력됩니다.

- **JSON으로 받는 이유**: 필드·자료형·빈 값을 정확히 검사할 수 있고, 섹션 구조는 Python이 고정합니다. Markdown을 직접 받으면 섹션 이름 변형 같은 문제를 추측으로 고쳐야 합니다.
- **보정 대신 1회 재요청**: 빠진 내용을 기본 문구로 채우면 형식만 맞는 빈 결과가 성공처럼 보입니다. 그래서 형식 오류는 이유를 붙여 1회만 다시 요청하고, 인증·429·네트워크 오류·잘린 응답은 다시 보내도 같을 가능성이 커서 재요청하지 않습니다.

모듈별 역할과 테스트 방식은 [아키텍처 문서](docs/architecture.md)에 있습니다.

## 시작하기

**필요한 것**: Python 3.10 이상, [uv](https://docs.astral.sh/uv/), Git, OpenAI 호환 API 키

1. 이 저장소에서 의존성을 설치합니다.

   ```bash
   uv sync --frozen
   ```

2. 다른 저장소에서도 `git-ai`로 쓰려면 도구로 설치합니다.

   ```bash
   uv tool install /절대/경로/git-ai-assistant
   ```

3. API 키를 환경 변수로 설정합니다. 키는 코드나 파일에 저장하지 마세요.

   ```bash
   export AI_API_KEY="발급받은 키"
   ```

`git-ai --help`가 `commit`, `pr`, `validate-output` 명령을 보여 주면 설치된 것입니다. 2번을 건너뛰고 이 저장소 안에서만 쓸 때는 `git-ai` 대신 `uv run git-ai`로 실행합니다.

**연결 대상**

- 기본값은 Codyssey OpenAI 호환 게이트웨이(`https://copa.codyssey.kr/v1/chat/completions`)와 `gpt-5.4-mini`입니다.
- `AI_API_BASE_URL`, `AI_MODEL` 환경 변수나 `--api-base-url`, `--model` 옵션으로 바꿀 수 있습니다. 예시는 [.env.example](.env.example)에 있습니다.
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
git-ai commit --dry-run   # API 호출 없이 보낼 내용 요약
```

- 스테이징하지 않은 변경은 쓰지 않습니다. 변경이 없으면 API를 호출하지 않고 끝냅니다.
- `--base`는 파일 목록과 diff 모두 `merge-base..HEAD` 범위를 씁니다.
- 결과는 자동으로 복사됩니다.
  - 끄려면 `--no-copy`를 씁니다.
  - PR은 `--copy title|body|full`로 복사할 부분을 고릅니다.
  - 검증 실패, dry-run, 변경 없음일 때는 클립보드를 바꾸지 않습니다. 복사에 실패하면 경고만 합니다.
- 키 없이 흐름만 확인하려면 `--api-base-url mock://commit`을 씁니다. `mock://pr`, `mock://invalid`, `mock://error`도 있습니다.

### 출력 예시

예제 저장소에서 기본 설정으로 실제 API를 호출해 실행한 결과입니다. `--no-copy`를 붙였고, 제외된 1개는 실험 출력 폴더입니다.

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

- diff로 확인되지 않는 이유는 "~로 보임"처럼 추정으로 표시하게 합니다.
- `Checklist`는 AI가 아니라 도구가 설정에서 읽어 붙입니다.

API를 부르기 전에 무엇이 나가는지 보려면 `--dry-run`을 씁니다. 키가 없어도 됩니다.

```text
$ git-ai commit --dry-run
...
[INFO] dry-run 모드: AI API를 호출하지 않습니다.
[INFO] AI API 호출 횟수: 0
--- Dry Run Summary ---
...
request: model=gpt-5.4-mini, temperature=0.2, max_tokens=2048, max_api_calls=2
git input: files=2, status_lines=2, diff_lines=32, bytes=916
prompt: messages=2, characters=1691
files sent:
- expense.py
- test_expense.py
```

전체 옵션, AI 응답 계약, 오류별 동작과 종료 코드는 [사용법과 출력 계약](docs/usage.md)에 있습니다.

## 팀 컨벤션

대상 저장소의 `.ai-gitgen.yml`을 읽습니다. 없으면 패키지 기본 규칙([default-rules.yml](src/ai_gitgen/default-rules.yml))을 씁니다.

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

- 규칙은 더 엄격하게만 바꿀 수 있습니다. 상한 낮추기, 범위 필수로 하기, 섹션 추가하기가 여기에 해당합니다.
- 필수 섹션을 빼거나 바꾸거나 상한을 넘기면, 실행 전에 설정 오류(종료 코드 2)로 멈춥니다.

## 안전 모드와 한계

안전 모드는 기본으로 켜져 있습니다. 파일 목록, status, diff, 재요청에 모두 적용됩니다.

- **마스킹 대상**
  - 현재 API 키 원문. 안전 모드를 꺼도 가립니다.
  - `password`·`token`·`api_key` 등으로 끝나는 이름의 값(따옴표 포함)
  - Bearer·`sk-`·`ghp_`·`AKIA`·`AIza` 형식의 키, JWT, 개인 키 블록, 이메일
- **diff에서 빼는 파일**: 파일 이름은 남기고 내용만 뺍니다.
  - `.env*`(템플릿 제외)
  - `*.pem`, `*.key`, `*.crt` 같은 인증서와 SSH 개인 키
  - `.netrc`, `.npmrc`, `.pypirc`
- **크기 제한**
  - 기본값은 `--max-files 10`, `--max-diff-lines 200`, `--max-bytes 16000`입니다.
  - 잘린 내용이 있으면 경고하고, AI에도 일부가 빠졌다고 알립니다.
- **로그**: 로그와 dry-run에는 diff 본문을 출력하지 않습니다.

**마스킹이 모든 민감정보를 지워 준다고 보장하지는 않습니다.**
- 알려진 패턴 밖의 값은 남고, 반대로 평범한 코드 값이 가려지기도 합니다.
- 비밀값은 스테이징하지 말고, `--dry-run`으로 먼저 확인하세요.
- `--no-safe-mode`는 API 키 원문 마스킹을 뺀 나머지 보호를 모두 끕니다.

**AI 결과는 반드시 검토하세요.** 도구는 **형식**만 보장하고 **내용이 사실인지**는 검증하지 않습니다.
- AI는 diff에 없는 이유를 지어낼 수 있습니다.
- 안전 모드 제한 때문에 일부 변경이 빠질 수 있습니다.
- `How to Test`는 실행 결과가 아니라 제안입니다.
- 커밋 접두사가 틀리면 릴리스 노트나 버전 결정에도 영향을 줍니다.

붙여 넣기 전에 diff와 대조하세요.

## 생성 파라미터

- `--temperature`(0~2, 기본 0.2)는 표현의 다양성을 조절할 뿐, 출력 길이를 늘리지 않습니다.
- `--max-tokens`(50~8192, 기본 2048)는 상한입니다. 상한에 걸려 잘린 응답은 버리고, 값을 늘리라고 안내합니다.
- 실측 결과와 재현 명령은 [생성 파라미터와 실험](docs/generation-parameters.md)에 있습니다.

## 검증

```bash
make check   # 문서 링크 + ruff lint/format
make test    # 전체 pytest (API 키·네트워크·시스템 클립보드 불필요)
make smoke   # 실제 프로세스로 CLI 실행
make build
```

테스트 방식은 [아키텍처 문서](docs/architecture.md#테스트-방식)에 있습니다. 실제 공급자 호환성은 자동 테스트 범위가 아닙니다.

## 라이선스

Copyright (c) 2026 Sangheon Lee. All rights reserved.

개인적·비상업적 용도로만 설치·실행·수정할 수 있습니다. 저작권자의 사전 서면 허락 없이 재배포(수정본 포함)하거나 상업적으로 이용할 수 없습니다. 자세한 내용은 [LICENSE](LICENSE)를 참고하세요.
