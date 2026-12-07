"""팀 규칙 로딩: 미션 상한·필수 섹션을 완화할 수 없고 output 기본값이 적용되는지."""

import pytest

from ai_gitgen.config import (
    PACKAGED_RULES,
    ConfigError,
    load_ai_gitgen_config,
    resolve_config_path,
)
from ai_gitgen.config_parser import parse_rules

DEFAULT_TEXT = PACKAGED_RULES.read_text(encoding="utf-8")


def write_rules(tmp_path, text):
    (tmp_path / ".ai-gitgen.yml").write_text(text, encoding="utf-8")
    return tmp_path


def replace_sections(text, *names):
    old = "  sections:\n    - Why\n    - What\n    - How to Test\n"
    assert old in text
    return text.replace(old, "  sections:\n" + "".join(f"    - {n}\n" for n in names))


def test_packaged_defaults_follow_mission_contract(tmp_path):
    config = load_ai_gitgen_config(tmp_path)
    assert config["commit"]["subject_max_length"] == 72
    assert config["pr"]["title_max_length"] == 80
    assert config["pr"]["sections"] == ("Why", "What", "How to Test")
    assert config["output"] == {"auto_copy": True, "copy_target": "full"}


def test_missing_output_section_still_enables_auto_copy(tmp_path):
    text = DEFAULT_TEXT.split("output:")[0]
    config = load_ai_gitgen_config(write_rules(tmp_path, text))
    assert config["output"] == {"auto_copy": True, "copy_target": "full"}


@pytest.mark.parametrize(
    ("old", "new", "ok"),
    [
        ("subject_max_length: 72", "subject_max_length: 72", True),
        ("subject_max_length: 72", "subject_max_length: 50", True),
        ("subject_max_length: 72", "subject_max_length: 73", False),
        ("subject_max_length: 72", "subject_max_length: 100", False),
        ("title_max_length: 80", "title_max_length: 80", True),
        ("title_max_length: 80", "title_max_length: 81", False),
        ("copy_target: full", "copy_target: everything", False),
        ("auto_copy: true", "auto_copy: maybe", False),
    ],
)
def test_limits_cannot_exceed_mission_caps(tmp_path, old, new, ok):
    write_rules(tmp_path, DEFAULT_TEXT.replace(old, new))
    if ok:
        load_ai_gitgen_config(tmp_path)
    else:
        with pytest.raises(ConfigError):
            load_ai_gitgen_config(tmp_path)


@pytest.mark.parametrize(
    "sections",
    [
        ("What", "Why", "How"),  # 이전 계약
        ("What", "Why", "How to Test"),  # 순서 변경
        ("Why", "What"),  # 필수 섹션 제거
        ("why", "what", "how to test"),  # 이름 변경
        ("Why", "What", "How to Test", "Checklist"),  # 예약 이름
        ("Why", "What", "How to Test", "Why"),  # 중복
    ],
)
def test_required_pr_sections_cannot_be_relaxed(tmp_path, sections):
    write_rules(tmp_path, replace_sections(DEFAULT_TEXT, *sections))
    with pytest.raises(ConfigError):
        load_ai_gitgen_config(tmp_path)


def test_team_may_add_sections_and_drop_checklist(tmp_path):
    text = replace_sections(DEFAULT_TEXT, "Why", "What", "How to Test", "Risks")
    text = text.split("  # 선택 사항")[0] + "\noutput:\n  auto_copy: false\n"
    config = load_ai_gitgen_config(write_rules(tmp_path, text))
    assert config["pr"]["sections"][-1] == "Risks"
    assert config["pr"]["checklist"] == ()
    assert config["output"]["auto_copy"] is False


def test_repository_rules_override_packaged_defaults(tmp_path):
    assert resolve_config_path(tmp_path) == PACKAGED_RULES
    write_rules(tmp_path, DEFAULT_TEXT.replace("length: 72", "length: 60"))
    assert resolve_config_path(tmp_path) == tmp_path / ".ai-gitgen.yml"
    assert load_ai_gitgen_config(tmp_path)["commit"]["subject_max_length"] == 60


def test_explicit_missing_config_is_an_error(tmp_path):
    with pytest.raises(ConfigError):
        load_ai_gitgen_config(tmp_path, "missing.yml")


def test_parser_keeps_quoted_hash_and_inline_list():
    data = parse_rules('commit:\n  prefixes: [feat, fix]\n  label: "값#태그" # 주석\n')
    assert data["commit"]["prefixes"] == ["feat", "fix"]
    assert data["commit"]["label"] == "값#태그"
