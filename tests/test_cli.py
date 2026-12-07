"""실제 프로세스로 CLI를 실행하는 스모크 검증. 외부 API와 클립보드는 쓰지 않는다."""

import os
import subprocess
import sys

import pytest
from support import git, init_repo

pytestmark = pytest.mark.smoke


@pytest.fixture
def cli(tmp_path):
    init_repo(tmp_path)
    (tmp_path / "sample.txt").write_text("검증용 변경\n", encoding="utf-8")
    git(tmp_path, "add", "sample.txt")
    env = {key: value for key, value in os.environ.items() if not key.startswith("AI_")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    def run(args, input_text=None, expected=0):
        result = subprocess.run(
            [sys.executable, "-m", "ai_gitgen", *args],
            input=input_text,
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        assert result.returncode == expected, result.stdout + result.stderr
        return result

    return run


def test_dry_run_skips_api_calls(cli):
    result = cli(["commit", "--dry-run"])
    assert "AI API 호출 횟수: 0" in result.stdout
    assert "--- Dry Run Summary ---" in result.stdout


@pytest.mark.parametrize("command", ["commit", "pr"])
def test_mock_generation_satisfies_output_contract(cli, command):
    generated = cli([command, "--api-base-url", f"mock://{command}", "--no-copy"])
    assert "AI API 호출 횟수: 1" in generated.stdout
    assert "[PASS]" in cli(["validate-output"], generated.stdout).stdout


def test_repeated_invalid_mock_response_fails_after_two_calls(cli):
    result = cli(["commit", "--api-base-url", "mock://invalid"], expected=1)
    assert "AI API 호출 횟수: 2" in result.stdout
    assert "--- Commit Message ---" not in result.stdout


def test_missing_api_key_is_reported(cli):
    result = cli(["commit", "--no-copy"], expected=2)
    assert "AI_API_KEY 환경변수가 설정되지 않았습니다" in result.stderr


@pytest.mark.parametrize(
    "args",
    [
        ["commit", "--temperature", "2.5"],
        ["commit", "--temperature", "nan"],
        ["commit", "--max-tokens", "10"],
        ["commit", "--max-tokens", "abc"],
        ["pr", "--copy", "everything"],
        ["pr", "--copy", "--no-copy"],
    ],
)
def test_invalid_options_are_rejected(cli, args):
    cli(args, expected=2)


def test_validate_output_rejects_invalid_text(cli):
    result = cli(["validate-output"], "invalid title\nsecond line\n", expected=1)
    assert "[FAIL]" in result.stdout
