"""생성 흐름 전체: 재생성 정책, 호출 횟수 상한, 클립보드, 최종 요청의 안전 처리."""

import json
from urllib.error import HTTPError, URLError

import pytest
from support import COMMIT_JSON, PR_JSON, TEST_API_KEY, chat_response, git

from ai_gitgen.cli import main

INVALID = chat_response("JSON이 아닙니다")


def run(capsys, *args):
    code = main(list(args))
    output = capsys.readouterr()
    return code, output.out, output.err


# --- 정상 흐름과 클립보드 ---


def test_commit_success_uses_one_call_and_copies_only_message(
    repo, fake_api, clipboard, capsys
):
    api = fake_api(chat_response(COMMIT_JSON))
    code, out, _ = run(capsys, "commit")
    assert code == 0
    assert len(api.requests) == 1
    assert "AI API 호출 횟수: 1" in out
    assert "--- Commit Message ---\nfix: 음수 금액 입력 검증\n---" in out
    assert clipboard.copies == ["fix: 음수 금액 입력 검증"]
    assert "클립보드에 복사했습니다" in out


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ((), "full"),
        (("--copy",), "full"),
        (("--copy", "full"), "full"),
        (("--copy", "title"), "title"),
        (("--copy", "body"), "body"),
        (("--no-copy",), None),
    ],
)
def test_pr_copy_targets(repo, fake_api, clipboard, capsys, args, expected):
    fake_api(chat_response(PR_JSON))
    code, out, _ = run(capsys, "pr", *args)
    assert code == 0
    title = "fix: 지출 금액 유효성 검증"
    body = out.split("--- PR Body ---\n", 1)[1].split("\n[INFO]", 1)[0].strip()
    texts = {"full": f"{title}\n\n{body}", "title": title, "body": body}
    assert clipboard.copies == ([texts[expected]] if expected else [])
    if expected:
        copied = clipboard.copies[0]
        assert "---" not in copied and "[INFO]" not in copied


def test_config_can_disable_auto_copy_and_cli_overrides_it(
    repo, fake_api, clipboard, capsys
):
    rules = _packaged_rules().replace("auto_copy: true", "auto_copy: false")
    rules = rules.replace("copy_target: full", "copy_target: body")
    (repo / ".ai-gitgen.yml").write_text(rules, encoding="utf-8")
    fake_api(chat_response(PR_JSON), chat_response(PR_JSON))
    assert run(capsys, "pr")[0] == 0
    assert clipboard.copies == []
    assert run(capsys, "pr", "--copy")[0] == 0
    assert clipboard.copies[0].startswith("## Why")  # 설정의 copy_target: body


def test_clipboard_failure_keeps_terminal_output(repo, fake_api, clipboard, capsys):
    clipboard.result = (False, "사용할 수 있는 클립보드 명령이 없습니다.")
    fake_api(chat_response(COMMIT_JSON))
    code, out, err = run(capsys, "commit")
    assert code == 0
    assert "fix: 음수 금액 입력 검증" in out
    assert "클립보드 복사 실패" in err
    assert "클립보드에 복사했습니다" not in out


# --- 재생성 정책과 호출 횟수 ---


def test_invalid_response_is_regenerated_once_with_reasons(
    repo, fake_api, clipboard, capsys
):
    api = fake_api(
        chat_response('{"title": "update things"}'), chat_response(COMMIT_JSON)
    )
    code, out, err = run(capsys, "commit")
    assert code == 0
    assert len(api.requests) == 2
    assert "AI API 호출 횟수: 2" in out
    assert "1회 재요청" in err
    retry_messages = api.requests[1]["payload"]["messages"]
    assert retry_messages[:2] == api.requests[0]["payload"]["messages"]
    assert retry_messages[2] == {
        "role": "assistant",
        "content": '{"title": "update things"}',
    }
    assert "Conventional Commits" in retry_messages[3]["content"]
    assert clipboard.copies == ["fix: 음수 금액 입력 검증"]


def test_two_invalid_responses_fail_without_output_or_copy(
    repo, fake_api, clipboard, capsys
):
    api = fake_api(INVALID, chat_response('{"title": ""}'), chat_response(COMMIT_JSON))
    code, out, err = run(capsys, "commit")
    assert code == 1
    assert len(api.requests) == 2  # 세 번째 응답이 준비돼 있어도 쓰지 않는다.
    assert "AI API 호출 횟수: 2" in out
    assert "--- Commit Message ---" not in out
    assert "2회 연속" in err
    assert clipboard.copies == []


def test_pr_missing_section_is_not_filled_with_default_text(
    repo, fake_api, clipboard, capsys
):
    broken = json.loads(PR_JSON)
    broken["how_to_test"] = []
    fake_api(chat_response(json.dumps(broken)), chat_response(json.dumps(broken)))
    code, out, err = run(capsys, "pr")
    assert code == 1
    assert "## How to Test" not in out
    assert "how_to_test 배열이 비어" in err
    assert clipboard.copies == []


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (HTTPError("u", 401, "x", {}, None), "401"),
        (HTTPError("u", 429, "x", {}, None), "429"),
        (URLError("offline"), "네트워크 오류"),
        (chat_response(None), "null"),
        (chat_response('{"title": "feat: 잘', "length"), "--max-tokens"),
    ],
)
def test_api_failures_are_not_retried(
    repo, fake_api, clipboard, capsys, response, message
):
    api = fake_api(response, chat_response(COMMIT_JSON))
    code, out, err = run(capsys, "commit")
    assert code == 1
    assert len(api.requests) == 1
    assert "AI API 호출 횟수: 1" in out
    assert message in err
    assert clipboard.copies == []


def test_missing_api_key_stops_before_request(
    repo, fake_api, clipboard, capsys, monkeypatch
):
    monkeypatch.delenv("AI_API_KEY")
    api = fake_api()
    code, _, err = run(capsys, "commit")
    assert code == 2
    assert "AI_API_KEY" in err
    assert api.requests == [] and clipboard.copies == []


def test_no_staged_changes_skips_api_and_clipboard(repo, fake_api, clipboard, capsys):
    git(repo, "commit", "-q", "-m", "chore: commit staged")
    (repo / "sample.txt").write_text("unstaged only\n", encoding="utf-8")
    api = fake_api()
    code, out, _ = run(capsys, "commit")
    assert code == 0
    assert "변경 사항이 없습니다" in out
    assert "git add" in out
    assert api.requests == [] and clipboard.copies == []


def test_dry_run_skips_api_and_clipboard(repo, fake_api, clipboard, capsys):
    api = fake_api()
    code, out, _ = run(capsys, "pr", "--dry-run")
    assert code == 0
    assert "AI API 호출 횟수: 0" in out
    assert api.requests == [] and clipboard.copies == []


def test_not_repository_root_is_usage_error(repo, fake_api, capsys, monkeypatch):
    (repo / "sub").mkdir()
    monkeypatch.chdir(repo / "sub")
    api = fake_api()
    assert run(capsys, "commit")[0] == 2
    assert api.requests == []


def test_config_over_mission_cap_is_reported(repo, fake_api, capsys):
    (repo / ".ai-gitgen.yml").write_text(
        _packaged_rules().replace("subject_max_length: 72", "subject_max_length: 100"),
        encoding="utf-8",
    )
    api = fake_api()
    code, _, err = run(capsys, "commit")
    assert code == 2
    assert "72" in err and api.requests == []


def test_pr_base_branch_flow(repo, fake_api, clipboard, capsys):
    git(repo, "commit", "-q", "-m", "chore: base")
    git(repo, "switch", "-q", "-c", "feature")
    (repo / "feature.txt").write_text("기능\n", encoding="utf-8")
    git(repo, "add", "feature.txt")
    git(repo, "commit", "-q", "-m", "feat: 기능")
    api = fake_api(chat_response(PR_JSON))
    code, out, _ = run(capsys, "pr", "--base", "main")
    assert code == 0
    assert "merge-base" in out
    user = api.requests[0]["payload"]["messages"][1]["content"]
    assert "feature.txt" in user and "sample.txt" not in user
    assert run(capsys, "pr", "--base", "missing-branch")[0] == 2


# --- 최종 HTTP payload의 안전 처리 ---


@pytest.fixture
def secret_repo(repo):
    for index in range(12):
        (repo / f"user{index}@example.com.txt").write_text(
            f'password = "pa ss {index}"\napi_key=sk-secret1234567890123456789\n'
            f"key={TEST_API_KEY}\n",
            encoding="utf-8",
        )
    (repo / ".env").write_text("ONLY_IN_DOTENV=1\n", encoding="utf-8")
    git(repo, "add", ".")
    return repo


@pytest.mark.parametrize("command", ["commit", "pr"])
def test_safe_mode_protects_every_request_including_retry(
    secret_repo, fake_api, capsys, command
):
    valid = COMMIT_JSON if command == "commit" else PR_JSON
    api = fake_api(INVALID, chat_response(valid))
    code, out, err = run(
        capsys, command, "--max-files", "2", "--max-diff-lines", "12", "--no-copy"
    )
    assert code == 0
    for index in range(2):
        sent = api.sent_text(index)
        assert "@example.com" not in sent
        assert "sk-secret1234567890123456789" not in sent
        assert "pa ss" not in sent
        assert TEST_API_KEY not in sent
        assert "ONLY_IN_DOTENV" not in sent
        assert "user5" not in sent
    user = api.requests[0]["payload"]["messages"][1]["content"]
    files = user.split("<changed_files>\n", 1)[1].split("\n</changed_files>", 1)[0]
    status = user.split("<git_status>\n", 1)[1].split("\n</git_status>", 1)[0]
    diff = user.split("<git_diff>\n", 1)[1].split("\n</git_diff>", 1)[0]
    assert len(files.splitlines()) == 2
    assert len(status.splitlines()) == 2
    assert len(diff.splitlines()) <= 12
    assert "일부 파일이나 diff가 생략" in user
    for text in (out, err):
        assert TEST_API_KEY not in text and "@example.com" not in text


def test_byte_limit_applies_to_final_payload(repo, fake_api, capsys):
    (repo / "bundle.min.js").write_text("x" * 50_000, encoding="utf-8")
    git(repo, "add", "bundle.min.js")
    api = fake_api(chat_response(COMMIT_JSON))
    assert run(capsys, "commit", "--max-bytes", "2000", "--no-copy")[0] == 0
    user = api.requests[0]["payload"]["messages"][1]["content"]
    assert len(user.encode("utf-8")) < 2000 + 1000  # 고정 안내 문구 포함
    assert "x" * 3000 not in user


def test_disabled_safe_mode_sends_raw_diff_except_api_key(
    secret_repo, fake_api, capsys
):
    api = fake_api(chat_response(COMMIT_JSON))
    code, _, err = run(capsys, "commit", "--no-safe-mode", "--max-files", "1")
    assert code == 0
    sent = api.sent_text()
    assert "user9@example.com.txt" in sent
    assert "sk-secret1234567890123456789" in sent
    assert "ONLY_IN_DOTENV" in sent
    assert TEST_API_KEY not in sent
    assert "safe-mode 비활성화" in err


def test_dry_run_output_hides_sensitive_values(secret_repo, capsys):
    for flags in ((), ("--no-safe-mode",)):
        code, out, err = run(capsys, "commit", "--dry-run", *flags)
        assert code == 0
        for text in (out, err):
            assert "@example.com" not in text
            assert "sk-secret" not in text
            assert TEST_API_KEY not in text


def _packaged_rules():
    from ai_gitgen.config import PACKAGED_RULES

    return PACKAGED_RULES.read_text(encoding="utf-8")
