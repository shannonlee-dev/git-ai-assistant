"""pytest 공용 fixture: 가짜 HTTP, 환경 변수, 클립보드 기록기, 임시 저장소."""

from __future__ import annotations

from pathlib import Path

import pytest
from support import TEST_API_KEY, FakeAPI, git, init_repo

from ai_gitgen import ai_client, runner


@pytest.fixture
def fake_api(monkeypatch):
    def install(*responses: object) -> FakeAPI:
        api = FakeAPI(list(responses))
        monkeypatch.setattr(ai_client, "urlopen", api)
        return api

    return install


@pytest.fixture(autouse=True)
def api_env(monkeypatch):
    monkeypatch.setenv("AI_API_KEY", TEST_API_KEY)
    monkeypatch.delenv("AI_API_BASE_URL", raising=False)
    monkeypatch.delenv("AI_MODEL", raising=False)


@pytest.fixture(autouse=True)
def clipboard(monkeypatch):
    """실제 시스템 클립보드를 건드리지 않도록 runner의 복사 함수를 기록기로 바꾼다."""

    class Recorder:
        def __init__(self) -> None:
            self.copies: list[str] = []
            self.result = (True, "fake-clipboard")

        def __call__(self, text: str) -> tuple[bool, str]:
            self.copies.append(text)
            return self.result

    recorder = Recorder()
    monkeypatch.setattr(runner, "copy_to_clipboard", recorder)
    return recorder


@pytest.fixture
def repo(tmp_path, monkeypatch) -> Path:
    """첫 커밋이 있고 sample.txt 변경이 스테이징된 저장소에서 실행한다."""
    init_repo(tmp_path)
    (tmp_path / "sample.txt").write_text("처음\n", encoding="utf-8")
    git(tmp_path, "add", "sample.txt")
    git(tmp_path, "commit", "-q", "-m", "chore: init")
    (tmp_path / "sample.txt").write_text("처음\n변경\n", encoding="utf-8")
    git(tmp_path, "add", "sample.txt")
    monkeypatch.chdir(tmp_path)
    return tmp_path
