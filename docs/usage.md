# 사용법과 출력 계약

## 옵션

`commit`과 `pr` 공통:

| 옵션 | 기본값 | 설명 |
| --- | --- | --- |
| `--model` | `AI_MODEL` 또는 `gpt-5.4-mini` | `gpt-5-mini`·`gpt-5.5`는 `--temperature 1` 필요 |
| `--temperature` | `0.2` | 0~2 |
| `--max-tokens` | `2048` | 50~8192 |
| `--api-base-url` | `AI_API_BASE_URL` 또는 Codyssey 게이트웨이 | `http(s)://` 주소 또는 `mock://commit`·`pr`·`invalid`·`error` |
| `--config` | `.ai-gitgen.yml` | 팀 규칙 파일 |
| `--dry-run` | 꺼짐 | API 호출 없이 요약만 출력 |
| `--safe-mode` / `--no-safe-mode` | 켜짐 | 안전 처리 켜기/끄기 |
| `--max-files` / `--max-diff-lines` / `--max-bytes` | `10` / `200` / `16000` | 안전 모드 전송 상한 |

명령별: `commit --copy | --no-copy`, `pr --copy [full|title|body] | --no-copy`, `pr --base BRANCH`. 복사 옵션을 생략하면 설정의 `output.auto_copy`(기본 true)와 `output.copy_target`(기본 full)을 따릅니다.

## AI 응답 계약

AI는 JSON 객체 하나만 돌려줍니다. PR 필드 이름은 섹션 이름을 소문자로 바꾸고 단어를 `_`로 이은 것입니다(`How to Test` → `how_to_test`).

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

다음 중 하나라도 해당하면 응답을 거부합니다.

- JSON이 아니거나 최상위가 객체가 아님(전체를 감싼 코드 블록 하나는 허용)
- 필드 누락, 자료형 오류, 빈 제목·배열, 내용 없는 항목(공백·기호·`<...>`)
- 제목이나 불릿 안의 줄바꿈
- 커밋 제목 72자 초과, PR 제목 80자 초과(팀 설정이 더 낮으면 그 값)
- 커밋 제목이 `<접두사>[(<범위>)][!]: <요약>`이 아님
- 조립한 Markdown의 섹션 순서·불릿·체크리스트가 맞지 않음

불릿 앞의 목록 기호 하나는 떼고, `#`로 시작하는 항목은 `\#`로 바꿉니다. 커밋 제목이 50자를 넘으면 실패가 아니라 경고만 합니다.

## 터미널 출력과 검사

결과는 `--- Commit Message ---` / `--- PR Title ---` / `--- PR Body ---` 구분선 안에 출력합니다. `[INFO]`는 표준 출력, `[WARN]`·`[ERROR]`는 표준 오류로 나갑니다. 저장한 결과는 같은 규칙으로 다시 검사할 수 있습니다(형식만 검사).

```bash
git-ai pr --no-copy | git-ai validate-output
```

## 오류 처리

| 상황 | 동작 | 재요청 | 종료 코드 |
| --- | --- | --- | --- |
| 변경 없음 | 안내 후 종료, API 호출 없음 | - | 0 |
| 클립보드 복사 실패 | 결과는 출력, 경고 | - | 0 |
| 저장소 아님·루트 아님·기준 브랜치 없음 | 오류 | - | 2 |
| 설정 오류, `AI_API_KEY` 없음 | 오류, API 호출 없음 | - | 2 |
| 잘못된 API URL | 요청 전에 오류 | 안 함 | 1 |
| HTTP 4xx/5xx | 상태 코드·공급자 메시지·안내(429는 `Retry-After`) | 안 함 | 1 |
| 네트워크 오류, 30초 타임아웃 | 오류 | 안 함 | 1 |
| 응답이 JSON 아님, `content`가 null·빈 값 | 오류(`"None"`으로 바꾸지 않음) | 안 함 | 1 |
| `finish_reason: length` | 잘린 결과를 버리고 `--max-tokens` 증가 안내 | 안 함 | 1 |
| 출력 계약 위반 | 직전 응답과 실패 이유를 붙여 재요청 | 1회 | 다시 실패하면 1 |

요청을 시작한 뒤에는 항상 `AI API 호출 횟수: N`을 출력합니다. 오류 메시지 속 현재 API Key는 `<MASKED>`로 바뀝니다. 재요청에는 처음과 같은 보호된 Git 입력을 씁니다.
