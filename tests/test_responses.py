"""AI 응답 계약: 잘못된 응답을 기본 문구로 보정하지 않고 이유와 함께 거부한다."""

import json

import pytest

from ai_gitgen.config import load_ai_gitgen_config
from ai_gitgen.responses import (
    ResponseError,
    commit_title_warning,
    format_commit_output,
    format_pr_output,
    parse_commit_response,
    parse_pr_response,
    validate_terminal_output,
)


@pytest.fixture
def config(tmp_path):
    return load_ai_gitgen_config(tmp_path)


def pr_json(**overrides):
    data = {
        "title": "fix: 지출 금액 유효성 검증",
        "why": ["잘못된 지출 금액 저장을 방지하기 위해"],
        "what": ["음수 금액 입력을 검사하는 조건 추가"],
        "how_to_test": ["음수 금액 입력 시 예외가 발생하는지 확인"],
    }
    data.update(overrides)
    return json.dumps({k: v for k, v in data.items() if v is not ...})


def title_of_length(length, prefix="feat: "):
    return prefix + "가" * (length - len(prefix))


# --- 커밋 ---


@pytest.mark.parametrize(("length", "ok"), [(72, True), (73, False)])
def test_commit_title_hard_limit(config, length, ok):
    raw = json.dumps({"title": title_of_length(length)})
    if ok:
        assert len(parse_commit_response(raw, config)) == 72
    else:
        with pytest.raises(ResponseError, match="72자를 초과"):
            parse_commit_response(raw, config)


def test_commit_title_over_recommended_length_only_warns():
    assert commit_title_warning(title_of_length(50)) is None
    assert "50자" in commit_title_warning(title_of_length(51))


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "feat: JSON이 아닌 응답",
        "[]",
        "{}",
        '{"title": null}',
        '{"title": 42}',
        '{"title": "   "}',
        '{"title": "feat: 첫 줄\\n둘째 줄"}',
        '{"title": "update stuff"}',
        '{"title": "feature: 허용되지 않은 접두사"}',
        '{"title": "feat:공백 없음"}',
        '{"message": "feat: 다른 키"}',
    ],
)
def test_invalid_commit_responses_are_rejected(config, raw):
    with pytest.raises(ResponseError) as caught:
        parse_commit_response(raw, config)
    assert caught.value.errors


def test_rejection_never_invents_a_title(config):
    # 이전 구현은 내용이 없으면 'chore: update <파일>'을 만들어 성공 처리했다.
    with pytest.raises(ResponseError):
        parse_commit_response('{"title": ""}', config)


@pytest.mark.parametrize(
    "title",
    ["feat: 추가", "fix(api): 수정", "refactor!: 계약 변경", "docs(readme): 갱신"],
)
def test_conventional_commit_titles_are_accepted(config, title):
    assert parse_commit_response(json.dumps({"title": title}), config) == title


def test_scope_required_by_team(config):
    config["commit"]["scope_required"] = True
    with pytest.raises(ResponseError, match="scope"):
        parse_commit_response('{"title": "feat: 범위 없음"}', config)
    assert parse_commit_response('{"title": "feat(cli): 범위"}', config)


def test_whole_response_code_fence_is_accepted(config):
    raw = '```json\n{"title": "fix: 코드 블록 응답"}\n```'
    assert parse_commit_response(raw, config) == "fix: 코드 블록 응답"


# --- PR ---


def test_pr_renders_required_sections_in_order(config):
    title, body = parse_pr_response(pr_json(), config)
    assert title == "fix: 지출 금액 유효성 검증"
    headings = [line for line in body.splitlines() if line.startswith("## ")]
    assert headings == ["## Why", "## What", "## How to Test", "## Checklist"]
    assert "- 음수 금액 입력을 검사하는 조건 추가" in body
    assert "- [ ] Conflicts resolved" in body


@pytest.mark.parametrize(("length", "ok"), [(80, True), (81, False)])
def test_pr_title_hard_limit(config, length, ok):
    raw = pr_json(title=title_of_length(length))
    if ok:
        assert len(parse_pr_response(raw, config)[0]) == 80
    else:
        with pytest.raises(ResponseError, match="80자를 초과"):
            parse_pr_response(raw, config)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"title": ...}, "title 필드가 없습니다"),
        ({"why": ...}, "why 필드가 없습니다"),
        ({"how_to_test": ...}, "how_to_test 필드가 없습니다"),
        ({"what": "문자열 하나"}, "what는 문자열 배열"),
        ({"what": [1]}, r"what\[1\]는 문자열"),
        ({"why": []}, "why 배열이 비어"),
        ({"why": [""]}, r"why\[1\]에 내용이 없습니다"),
        ({"why": ["   "]}, r"why\[1\]에 내용이 없습니다"),
        ({"why": ["-"]}, r"why\[1\]에 내용이 없습니다"),
        ({"why": ["<Why 불릿>"]}, r"why\[1\]에 내용이 없습니다"),
        ({"what": ["첫 줄\n## Why"]}, "줄바꿈"),
        ({"title": "제목\n둘째 줄"}, "한 줄"),
        ({"title": 3}, "문자열"),
    ],
)
def test_invalid_pr_responses_are_rejected(config, overrides, message):
    with pytest.raises(ResponseError, match=message):
        parse_pr_response(pr_json(**overrides), config)


def test_pr_rejection_never_inserts_placeholder_bullets(config):
    with pytest.raises(ResponseError) as caught:
        parse_pr_response(pr_json(why=[], how_to_test=[]), config)
    assert len(caught.value.errors) == 2


def test_markdown_inside_strings_cannot_break_sections(config):
    raw = pr_json(what=["- ## How to Test", "# 가짜 제목"])
    _, body = parse_pr_response(raw, config)
    headings = [line for line in body.splitlines() if line.startswith("## ")]
    assert headings == ["## Why", "## What", "## How to Test", "## Checklist"]
    assert "- \\## How to Test" in body
    assert "- \\# 가짜 제목" in body


def test_team_added_section_is_part_of_contract(config):
    config["pr"]["sections"] = ("Why", "What", "How to Test", "Risks")
    with pytest.raises(ResponseError, match="risks 필드가 없습니다"):
        parse_pr_response(pr_json(), config)
    _, body = parse_pr_response(pr_json(risks=["배포 영향 없음으로 보임"]), config)
    assert "## Risks\n- 배포 영향 없음으로 보임" in body


# --- 터미널 출력 검증(validate-output) ---


def test_generated_terminal_output_passes_validation(config):
    title, body = parse_pr_response(pr_json(), config)
    assert validate_terminal_output(format_pr_output(title, body), config) == []
    commit = format_commit_output("fix: 음수 금액 입력 검증")
    assert validate_terminal_output(commit, config) == []


@pytest.mark.parametrize(
    "body",
    [
        "## What\n- a\n\n## Why\n- b\n\n## How\n- c",  # 이전 계약
        "## Why\n- a\n\n## What\n- b",  # 섹션 누락
        "## Why\n- a\n\n## What\n\n## How to Test\n- c",  # 빈 섹션
        "## Why\n- a\n\n## What\n- b\n\n## How to Test\n- c",  # 체크리스트 누락
    ],
)
def test_terminal_validation_rejects_broken_pr_bodies(config, body):
    errors = validate_terminal_output(format_pr_output("feat: 제목", body), config)
    assert errors


def test_terminal_validation_rejects_multiline_commit(config):
    assert validate_terminal_output("feat: 제목\n둘째 줄\n", config)
