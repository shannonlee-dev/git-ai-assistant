"""테스트 공용 함수: 임시 Git 저장소 조작과 가짜 HTTP 응답."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

TEST_API_KEY = "test-key-0123456789abcdef"


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout


def init_repo(root: Path) -> Path:
    git(root, "init", "-q", "--initial-branch=main")
    git(root, "config", "user.email", "tester@example.invalid")
    git(root, "config", "user.name", "tester")
    git(root, "config", "commit.gpgsign", "false")
    return root


def chat_response(content: object, finish_reason: str | None = "stop") -> bytes:
    choice = {"message": {"role": "assistant", "content": content}}
    if finish_reason is not None:
        choice["finish_reason"] = finish_reason
    return json.dumps({"choices": [choice]}, ensure_ascii=False).encode("utf-8")


COMMIT_JSON = json.dumps({"title": "fix: 음수 금액 입력 검증"}, ensure_ascii=False)
PR_JSON = json.dumps(
    {
        "title": "fix: 지출 금액 유효성 검증",
        "why": ["잘못된 지출 금액 저장을 방지하기 위해"],
        "what": ["음수 금액 입력을 검사하는 조건 추가"],
        "how_to_test": ["음수 금액 입력 시 예외가 발생하는지 확인"],
    },
    ensure_ascii=False,
)


class FakeAPI:
    """urlopen 대체: 요청을 기록하고 준비된 응답(bytes 또는 예외)을 차례로 돌려준다."""

    def __init__(self, responses: list[object]) -> None:
        self.responses = list(responses)
        self.requests: list[dict[str, object]] = []

    def __call__(self, request, timeout):
        self.requests.append(
            {
                "url": request.full_url,
                "headers": dict(request.header_items()),
                "payload": json.loads(request.data.decode("utf-8")),
                "timeout": timeout,
            }
        )
        if not self.responses:
            raise AssertionError("준비된 응답보다 많은 API 요청이 발생했습니다.")
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return io.BytesIO(item)

    def sent_text(self, index: int = 0) -> str:
        """index번째 요청 payload 전체(모든 메시지)를 문자열로 돌려준다."""
        return json.dumps(self.requests[index]["payload"], ensure_ascii=False)
