# 발표용 그래프

저장소의 코드, 테스트, 문서, Git 기록만 읽어 다시 그린다. AI API와 네트워크는 쓰지 않는다.

```bash
uv run --frozen --with-requirements presentation/figures/requirements.txt python presentation/figures/make_figures.py
```

matplotlib은 이 명령이 임시 환경에만 설치한다. 프로젝트 의존성(`pyproject.toml`)에는 넣지 않는다. 테스트 개수는 `uv run --frozen pytest --collect-only`로 센다. 한글은 나눔고딕(`/usr/share/fonts/truetype/nanum`)으로 그린다. 없으면 기본 글꼴로 그려 한글이 깨질 수 있다.

| 파일 | 내용 | 읽을 점 |
| --- | --- | --- |
| `01_tests_by_module.png` | 테스트 파일별 테스트 수 | 모두 195개. `responses` 47, `safety` 35로 검증·보호 쪽이 가장 많음 |
| `02_module_size.png` | 모듈별 코드 줄 수와 테스트 줄 수 | `runner`는 테스트가 코드보다 길고, `clipboard`도 테스트가 더 김 |
| `03_max_tokens_budget.png` | 추론 토큰 + 보이는 출력, max_tokens 상한 | PR 700은 추론 669 + 출력 27로 상한에 걸려 잘림 |
| `04_temperature_runs.png` | temperature 0과 1에서 두 번씩 만든 PR 본문 길이 | temperature 0에서도 396자와 578자로 달랐음 |
| `05_temperature_support.png` | 모델별로 받는 temperature(HTTP 응답 코드) | `gpt-5-mini`·`gpt-5.5`는 0·0.2에 502 |
| `06_commit_prefixes.png` | 이 저장소의 커밋 제목 접두사 | 병합 커밋을 뺀 모든 제목이 Conventional Commits 형식 |

`03`~`05`는 [docs/generation-parameters.md](../../docs/generation-parameters.md)의 표를 그대로 읽는다. 표본이 조건당 1~2회라 경향이 아니라 기본값을 정한 근거로만 본다.
