# 사용법과 출력 계약

## 명령

| 명령 | 대상 | 결과 |
| --- | --- | --- |
| `git-ai commit` | 스테이징된 변경(`git diff --cached`) | 커밋 제목 한 줄 |
| `git-ai pr` | 스테이징된 변경 | PR 제목 + 본문 |
| `git-ai pr --base BRANCH` | `BRANCH`와 `HEAD`의 merge-base부터 `HEAD`까지의 커밋 | PR 제목 + 본문 |
| `git-ai validate-output` | 표준 입력으로 받은 생성 결과 원문 | 출력 계약 통과 여부 |

모든 생성 명령은 Git 저장소 루트에서 실행합니다.

## 옵션

`commit`과 `pr` 공통:

| 옵션 | 기본값 | 설명 |
| --- | --- | --- |
| `--model` | `AI_MODEL` 또는 `gpt-5.4-mini` | 모델 이름. `gpt-5-mini`·`gpt-5.5`는 `--temperature 1` 필요 |
| `--temperature` | `0.2` | 0~2. 범위 밖이거나 숫자가 아니면 실행 전에 거부 |
| `--max-tokens` | `2048` | 50~8192. 생성 토큰 상한 |
| `--api-base-url` | `AI_API_BASE_URL` 또는 `https://copa.codyssey.kr/v1/chat/completions` | `http(s)://` Chat Completions 주소 또는 `mock://commit`·`mock://pr`·`mock://invalid`·`mock://error` |
| `--config` | `.ai-gitgen.yml` | 팀 규칙 파일 |
| `--dry-run` | 꺼짐 | API를 호출하지 않고 요약만 출력 |
| `--safe-mode` / `--no-safe-mode` | 켜짐 | 안전 처리 켜기/끄기 |
| `--max-files` | `10` | diff 파일 수, 파일 목록·status 행 수 상한 |
| `--max-diff-lines` | `200` | diff 줄 수 상한 |
| `--max-bytes` | `16000` | 파일 목록 + status + diff의 UTF-8 바이트 상한 |

명령별:

| 옵션 | 명령 | 설명 |
| --- | --- | --- |
| `--copy` / `--no-copy` | `commit` | 커밋 제목 복사 여부. 지정하지 않으면 `output.auto_copy`(기본 true) |
| `--copy [full\|title\|body]` / `--no-copy` | `pr` | 복사 대상. 값 없이 `--copy`만 쓰면 `output.copy_target`(기본 full) |
| `--base BRANCH` | `pr` | 브랜치 비교 모드 |

## 출력 계약

### AI에게 요구하는 JSON

AI는 Markdown이 아니라 JSON 객체 하나를 돌려줘야 합니다.

```json
{"title": "fix: 음수 금액 입력 검증"}
```

```json
{
  "title": "fix: 지출 금액 유효성 검증",
  "why": ["잘못된 지출 금액 저장을 방지하기 위해"],
  "what": ["음수 금액 입력을 검사하는 조건 추가"],
  "how_to_test": ["음수 금액 입력 시 예외가 발생하는지 확인"]
}
```

PR 필드 이름은 섹션 이름을 소문자로 바꾸고 단어 사이를 `_`로 이은 것입니다(`How to Test` → `how_to_test`). 팀이 추가한 섹션도 같은 규칙으로 필드가 됩니다.

### 검증 항목

| 항목 | 거부 조건 |
| --- | --- |
| JSON | 파싱 실패, 최상위가 객체가 아님. 응답 전체를 감싼 코드 블록 하나만 허용 |
| 필드 | `title` 또는 섹션 필드 누락 |
| 자료형 | `title`이 문자열이 아님, 섹션이 문자열 배열이 아님 |
| 빈 값 | 빈 제목, 빈 배열, 공백·기호뿐인 항목, `<...>` 자리표시자 그대로인 항목 |
| 줄바꿈 | 제목 또는 불릿 항목 안의 줄바꿈 |
| 길이 | 커밋 제목 > `commit.subject_max_length`(최대 72), PR 제목 > `pr.title_max_length`(최대 80) |
| 커밋 형식 | `<허용 접두사>[(<범위>)][!]: <요약>`이 아님. `scope_required: true`면 범위 필수 |
| 최종 Markdown | 조립한 본문에서 설정한 섹션이 순서대로 한 번씩 있고 각 섹션에 내용 있는 불릿이 있는지, 체크리스트 항목이 모두 있는지 다시 검사 |

불릿 앞의 `-`, `*`, `1.` 같은 목록 기호 하나는 떼어 내고, `#`로 시작하는 항목은 `\#`로 바꿔 목록 안에서 제목으로 렌더링되지 않게 합니다. 그 밖의 내용은 바꾸지 않습니다. 커밋 제목이 50자를 넘으면 실패가 아니라 `[WARN]`으로 알립니다.

### 터미널 출력

```text
--- Commit Message ---
<커밋 제목>
----------------------
```

```text
--- PR Title ---
<PR 제목>

--- PR Body ---
## Why
- ...

## What
- ...

## How to Test
- ...

## Checklist
- [ ] ...
```

`[INFO]` 로그와 결과는 표준 출력, `[WARN]`·`[ERROR]`는 표준 오류로 나갑니다. `validate-output`은 위 구분선을 기준으로 결과를 찾아 같은 규칙으로 검사합니다.

```bash
mkdir -p .runtime
git-ai pr --no-copy > .runtime/pr.txt
git-ai validate-output < .runtime/pr.txt
```

형식 검사일 뿐이며 내용이 맞는지는 판단하지 않습니다.

## 오류 처리와 종료 코드

| 상황 | 동작 | 재요청 | 종료 코드 |
| --- | --- | --- | --- |
| 변경 없음 | 안내 후 종료, API 호출 없음 | - | 0 |
| 생성 성공, 클립보드 복사 실패 | 결과 출력 + `[WARN]` | - | 0 |
| Git 저장소가 아님, 루트가 아님, 기준 브랜치 없음, merge-base 없음 | `[ERROR]` | - | 2 |
| 설정 오류(상한 초과, 필수 섹션 누락 등) | `[ERROR]` | - | 2 |
| `AI_API_KEY` 없음 | `[ERROR]`, API 호출 없음 | - | 2 |
| 잘못된 API URL | `[ERROR]`, 요청을 보내지 않음 | 안 함 | 1 |
| HTTP 401/403/404/429/5xx | 상태 코드, 공급자 메시지(300자 이내), 안내, `Retry-After`. 502 안내에는 temperature 미지원 모델 대처법 포함 | 안 함 | 1 |
| 네트워크 오류, 30초 타임아웃 | `[ERROR]` | 안 함 | 1 |
| 응답 본문이 JSON이 아님, `choices`·`message` 없음 | `[ERROR]` | 안 함 | 1 |
| `content`가 `null`·빈 문자열·문자열 아님 | `[ERROR]`(문자열 `"None"`으로 바꾸지 않음) | 안 함 | 1 |
| `finish_reason`이 `length` | 잘린 결과를 버리고 `--max-tokens`를 늘리라고 안내 | 안 함 | 1 |
| `finish_reason`이 `content_filter` | `[ERROR]` | 안 함 | 1 |
| content가 출력 계약 위반 | 이유를 붙여 다시 요청 | 1회 | 두 번째도 위반이면 1 |

어떤 경우든 API 요청을 시작한 뒤에는 `[INFO] AI API 호출 횟수: N`을 출력합니다. 오류 메시지에서 현재 API Key 원문은 `<MASKED>`로 바뀝니다.

## 재요청 메시지

재요청은 처음 보낸 system·user 메시지를 그대로 두고, 직전 응답(최대 2,000자, 안전 모드면 마스킹)과 검증 실패 이유 목록을 덧붙입니다. Git 입력을 다시 수집하거나 보호 정책을 바꾸지 않습니다.
