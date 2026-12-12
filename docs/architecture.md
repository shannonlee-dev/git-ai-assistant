# 아키텍처

Git 변경을 읽어 AI에 보내고, 돌아온 JSON을 검증한 뒤 Markdown으로 조립하는 흐름입니다. 사용법은 [README](../README.md)와 [사용법과 출력 계약](usage.md)에 있습니다.

```mermaid
flowchart LR
    CLI[cli] --> Runner[runner]
    Runner --> Git[git_tools] --> Safety[safety] --> Prompt[prompts] --> Client[ai_client]
    Client --> Responses[responses]
    Responses -- 형식 오류 시 1회 --> Client
    Responses --> Out[출력] --> Clip[clipboard]
```

## 모듈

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

## 설계 결정

**왜 JSON인가**: Markdown을 직접 받으면 섹션 이름 변형이나 불릿 속 `##` 같은 문제를 추측으로 고쳐야 합니다. JSON은 필드·자료형·빈 값을 정확히 검사할 수 있고, 섹션 구조는 Python이 고정합니다. 공급자 전용 structured output 기능에는 의존하지 않습니다.

**왜 보정 대신 재요청인가**: 빠진 내용을 기본 문구로 채우면 형식만 맞는 무의미한 결과가 성공처럼 보입니다. 재요청은 비용 상한을 위해 1회로 제한하고, 인증·429·네트워크 오류·잘린 응답은 다시 보내도 같을 가능성이 커서 재요청하지 않습니다.

## 테스트 방식

- HTTP: 가짜 `urlopen`으로 최종 payload를 검사합니다.
- Git: 임시 저장소에서 실제 `git`을 실행합니다.
- 클립보드: `subprocess` 모킹으로 검사합니다.
- 실제 공급자 호환성은 자동 테스트 범위가 아닙니다.
