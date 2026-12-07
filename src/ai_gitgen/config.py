"""팀 규칙 파일을 읽고, 미션 출력 계약을 완화하지 않는지 검사한다."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .config_parser import parse_rules
from .constants import (
    COMMIT_TITLE_HARD_LIMIT,
    COPY_TARGETS,
    DEFAULT_CONFIG_FILE,
    PR_TITLE_HARD_LIMIT,
    REQUIRED_PR_SECTIONS,
)
from .types import AIGitgenConfig

PACKAGED_RULES = Path(__file__).resolve().parent / "default-rules.yml"
MIN_TITLE_LIMIT = 10
PREFIX_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")


class ConfigError(ValueError):
    """Raised when .ai-gitgen.yml cannot drive generation safely."""


def load_ai_gitgen_config(
    root: Path, config_path: str = DEFAULT_CONFIG_FILE
) -> AIGitgenConfig:
    path = resolve_config_path(root, config_path)
    if not path.is_file():
        raise ConfigError(f"설정 파일을 찾을 수 없습니다: {config_path}")

    data = parse_rules(path.read_text(encoding="utf-8"))
    commit = _section(data, "commit")
    pr = _section(data, "pr")
    # output은 나중에 추가된 항목이라 기존 설정 파일에 없어도 기본값으로 동작한다.
    output = data.get("output") or {}
    config: AIGitgenConfig = {
        "commit": {
            "prefixes": _as_tuple(_required(commit, "commit", "prefixes")),
            "scope_required": _as_bool(
                _required(commit, "commit", "scope_required"), "commit.scope_required"
            ),
            "subject_max_length": _as_int(
                _required(commit, "commit", "subject_max_length"),
                "commit.subject_max_length",
            ),
        },
        "pr": {
            "sections": _as_tuple(_required(pr, "pr", "sections")),
            "tone": str(_required(pr, "pr", "tone")),
            "title_max_length": _as_int(
                _required(pr, "pr", "title_max_length"), "pr.title_max_length"
            ),
            "checklist": _as_tuple(pr.get("checklist") or []),
        },
        "output": {
            "auto_copy": _as_bool(output.get("auto_copy", True), "output.auto_copy"),
            "copy_target": str(output.get("copy_target", "full")).strip().lower(),
        },
    }
    validate_config(config)
    return config


def resolve_config_path(root: Path, config_path: str = DEFAULT_CONFIG_FILE) -> Path:
    """명시한 경로 → 대상 저장소의 .ai-gitgen.yml → 패키지 기본 규칙 순으로 고른다."""
    path = Path(config_path)
    if path.is_absolute():
        return path
    repo_path = root / path
    if repo_path.exists() or config_path != DEFAULT_CONFIG_FILE:
        return repo_path
    return PACKAGED_RULES


def validate_config(config: AIGitgenConfig) -> None:
    commit = config["commit"]
    pr = config["pr"]
    output = config["output"]

    if not commit["prefixes"]:
        raise ConfigError("commit.prefixes에는 접두사가 하나 이상 필요합니다.")
    if any(not PREFIX_PATTERN.match(prefix) for prefix in commit["prefixes"]):
        raise ConfigError("commit.prefixes는 공백 없는 영어 소문자 단어여야 합니다.")
    _check_limit(
        "commit.subject_max_length",
        commit["subject_max_length"],
        COMMIT_TITLE_HARD_LIMIT,
    )
    _check_limit("pr.title_max_length", pr["title_max_length"], PR_TITLE_HARD_LIMIT)
    _check_sections(pr["sections"])
    if not pr["tone"].strip():
        raise ConfigError("pr.tone이 비어 있습니다.")
    if output["copy_target"] not in COPY_TARGETS:
        raise ConfigError(
            f"output.copy_target은 {', '.join(COPY_TARGETS)} 중 하나여야 합니다."
        )


def section_key(name: str) -> str:
    """PR 섹션 이름을 AI 응답 JSON의 키로 바꾼다. 예: 'How to Test' → 'how_to_test'."""
    return re.sub(r"\W+", "_", name.strip().lower()).strip("_")


def describe_config(config: AIGitgenConfig) -> str:
    commit = config["commit"]
    pr = config["pr"]
    output = config["output"]
    scope_rule = "required" if commit["scope_required"] else "optional"
    copy_rule = output["copy_target"] if output["auto_copy"] else "off"
    lines = [
        "Team convention:",
        f"- commit prefixes: {', '.join(commit['prefixes'])}",
        f"- commit scope: {scope_rule}",
        f"- commit title max length: {commit['subject_max_length']}",
        f"- PR title max length: {pr['title_max_length']}",
        f"- PR sections: {', '.join(pr['sections'])}",
        f"- PR tone: {pr['tone']}",
        f"- auto copy: {copy_rule}",
    ]
    if pr["checklist"]:
        lines.append(f"- PR checklist: {', '.join(pr['checklist'])}")
    return "\n".join(lines)


def _check_limit(name: str, value: int, hard_limit: int) -> None:
    if not MIN_TITLE_LIMIT <= value <= hard_limit:
        raise ConfigError(
            f"{name}는 {MIN_TITLE_LIMIT} 이상 {hard_limit} 이하여야 합니다 "
            f"(현재 {value}, 미션 상한 {hard_limit}자)."
        )


def _check_sections(sections: tuple[str, ...]) -> None:
    keys = [section_key(name) for name in sections]
    if any(not key for key in keys) or len(set(keys)) != len(keys):
        raise ConfigError("pr.sections의 이름은 비어 있거나 서로 겹칠 수 없습니다.")
    if "checklist" in keys:
        raise ConfigError(
            "Checklist는 pr.checklist로 설정합니다. pr.sections에 넣지 마세요."
        )
    # 팀은 섹션을 추가할 수 있지만 필수 섹션을 빼거나 이름·순서를 바꿀 수 없다.
    required = tuple(name for name in sections if name in REQUIRED_PR_SECTIONS)
    if required != REQUIRED_PR_SECTIONS:
        raise ConfigError(
            "pr.sections는 Why, What, How to Test를 이 이름과 순서로 포함해야 합니다."
        )


def _section(data: dict[str, dict[str, Any]], name: str) -> dict[str, Any]:
    section = data.get(name)
    if not section:
        raise ConfigError(f"{name} 항목이 필요합니다.")
    return section


def _required(section: dict[str, Any], section_name: str, key: str) -> Any:
    value = section.get(key)
    if value in (None, "", []):
        raise ConfigError(f"{section_name}.{key} 값이 필요합니다.")
    return value


def _as_tuple(value: Any) -> tuple[str, ...]:
    if isinstance(value, list):
        items = [str(item).strip() for item in value]
    else:
        items = [part.strip() for part in str(value).split(",")]
    return tuple(item for item in items if item)


def _as_bool(value: Any, name: str) -> bool:
    if isinstance(value, bool):
        return value
    cleaned = str(value).strip().lower()
    if cleaned in {"true", "yes", "1"}:
        return True
    if cleaned in {"false", "no", "0"}:
        return False
    raise ConfigError(f"{name}는 true 또는 false여야 합니다.")


def _as_int(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ConfigError(f"{name}는 정수여야 합니다.")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{name}는 정수여야 합니다.") from exc
