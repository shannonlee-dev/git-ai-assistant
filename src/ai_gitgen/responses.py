"""AI 응답 파싱·검증과 최종 출력 형식.

AI는 JSON 데이터만 만든다. 검증을 통과한 데이터만 Python이 Markdown으로 조립한다.
빠진 내용을 기본 문구나 임의 제목으로 채우지 않고 ResponseError로 거부한다.
"""

from __future__ import annotations

import json
import re

from .config import section_key
from .constants import (
    COMMIT_OUTPUT_FOOTER,
    COMMIT_OUTPUT_HEADER,
    COMMIT_TITLE_RECOMMENDED,
    PR_BODY_MARKER,
    PR_TITLE_MARKER,
)
from .types import AIGitgenConfig

# 응답 전체가 코드 블록 하나로 감싸진 경우만 벗긴다. 본문 중간의 JSON은 찾지 않는다.
CODE_FENCE = re.compile(r"^```[A-Za-z]*\s*\n(?P<body>.*)\n\s*```$", re.DOTALL)
LIST_MARKER = re.compile(r"^(?:[-*+•]|\d+[.)])\s+")
PLACEHOLDER = re.compile(r"^<[^<>]*>$")
CHECKLIST_HEADING = "Checklist"


class ResponseError(ValueError):
    """AI 응답이 출력 계약을 어겼다. errors는 재생성 요청에 그대로 전달된다."""

    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


def parse_commit_response(raw: str, config: AIGitgenConfig) -> str:
    data = _load_json_object(raw)
    errors = _check_title_value(
        data.get("title"), "title", config["commit"]["subject_max_length"]
    )
    if not errors:
        errors = check_commit_title(data["title"].strip(), config)
    if errors:
        raise ResponseError(errors)
    return data["title"].strip()


def parse_pr_response(raw: str, config: AIGitgenConfig) -> tuple[str, str]:
    pr = config["pr"]
    data = _load_json_object(raw)
    errors = _check_title_value(data.get("title"), "title", pr["title_max_length"])
    sections: list[tuple[str, list[str]]] = []
    for name in pr["sections"]:
        bullets, section_errors = _parse_bullets(data, section_key(name))
        errors += section_errors
        sections.append((name, bullets))
    if errors:
        raise ResponseError(errors)

    title = data["title"].strip()
    body = render_pr_body(sections, pr["checklist"])
    # 조립 결과도 사용자에게 보여 줄 최종 형식 그대로 한 번 더 검사한다.
    errors = validate_pr_markdown(title, body, config)
    if errors:
        raise ResponseError(errors)
    return title, body


def render_pr_body(
    sections: list[tuple[str, list[str]]], checklist: tuple[str, ...]
) -> str:
    parts: list[str] = []
    for name, bullets in sections:
        parts.append(f"## {name}")
        parts.extend(f"- {_escape_line_start(bullet)}" for bullet in bullets)
        parts.append("")
    if checklist:
        parts.append(f"## {CHECKLIST_HEADING}")
        parts.extend(f"- [ ] {item}" for item in checklist)
    return "\n".join(parts).strip()


def check_commit_title(title: str, config: AIGitgenConfig) -> list[str]:
    commit = config["commit"]
    errors = _check_title_value(title, "커밋 제목", commit["subject_max_length"])
    if errors:
        return errors
    prefixes = "|".join(re.escape(prefix) for prefix in commit["prefixes"])
    scope = r"\([^()\s][^()]*\)"
    scope = scope if commit["scope_required"] else f"(?:{scope})?"
    if not re.match(rf"^(?:{prefixes}){scope}!?: \S", title):
        allowed = ", ".join(commit["prefixes"])
        need_scope = " 범위(scope) 필수," if commit["scope_required"] else ""
        errors.append(
            "커밋 제목이 Conventional Commits 형식이 아닙니다 "
            f"(허용 접두사: {allowed},{need_scope} '<접두사>: <요약>')."
        )
    return errors


def commit_title_warning(title: str) -> str | None:
    if len(title) > COMMIT_TITLE_RECOMMENDED:
        return (
            f"커밋 제목이 권장 길이 {COMMIT_TITLE_RECOMMENDED}자를 넘습니다"
            f"({len(title)}자). 필요하면 직접 줄이세요."
        )
    return None


def validate_commit_message(text: str, config: AIGitgenConfig) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return ["커밋 제목이 없습니다."]
    errors = check_commit_title(lines[0], config)
    if len(lines) > 1:
        errors.append("커밋 메시지는 제목 한 줄만 허용됩니다.")
    return errors


def validate_pr_markdown(title: str, body: str, config: AIGitgenConfig) -> list[str]:
    pr = config["pr"]
    errors = _check_title_value(title.strip(), "PR 제목", pr["title_max_length"])
    expected = list(pr["sections"])
    if pr["checklist"]:
        expected.append(CHECKLIST_HEADING)

    lines = body.splitlines()
    headings = [
        (index, line[3:].strip())
        for index, line in enumerate(lines)
        if line.startswith("## ")
    ]
    found = [name for _, name in headings if name in expected]
    if found != expected:
        errors.append(
            f"PR 섹션은 {', '.join(expected)} 순서로 한 번씩 있어야 합니다 "
            f"(현재: {', '.join(found) or '없음'})."
        )
        return errors

    for position, (start, name) in enumerate(headings):
        end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        section_lines = [line.strip() for line in lines[start + 1 : end]]
        if name == CHECKLIST_HEADING:
            for item in pr["checklist"]:
                if not any(
                    re.fullmatch(rf"- \[[ xX]\] {re.escape(item)}", line)
                    for line in section_lines
                ):
                    errors.append(f"Checklist 항목이 없습니다: {item}")
        elif name in expected and not any(
            line.startswith(("- ", "* ")) and _has_content(line[2:])
            for line in section_lines
        ):
            errors.append(f"{name} 섹션에 내용 있는 불릿이 없습니다.")
    return errors


def validate_terminal_output(text: str, config: AIGitgenConfig) -> list[str]:
    """generate 명령이 출력한 구분선 포함 원문을 검사한다(validate-output 명령)."""
    if PR_BODY_MARKER in text:
        head, body = text.split(PR_BODY_MARKER, 1)
        title_lines = head.split(PR_TITLE_MARKER, 1)[-1].strip().splitlines()
        if len(title_lines) != 1:
            return ["PR 제목은 한 줄이어야 합니다."]
        return validate_pr_markdown(title_lines[0], body.strip(), config)
    if COMMIT_OUTPUT_HEADER in text:
        text = text.split(COMMIT_OUTPUT_HEADER, 1)[1]
        text = text.split(COMMIT_OUTPUT_FOOTER, 1)[0]
    return validate_commit_message(text, config)


def format_commit_output(message: str) -> str:
    return f"{COMMIT_OUTPUT_HEADER}\n{message}\n{COMMIT_OUTPUT_FOOTER}"


def format_pr_output(title: str, body: str) -> str:
    return f"{PR_TITLE_MARKER}\n{title}\n\n{PR_BODY_MARKER}\n{body}"


def pr_copy_text(title: str, body: str, target: str) -> str:
    if target == "title":
        return title
    if target == "body":
        return body
    return f"{title}\n\n{body}"


def _load_json_object(raw: str) -> dict[str, object]:
    text = raw.strip()
    fenced = CODE_FENCE.match(text)
    if fenced:
        text = fenced.group("body").strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ResponseError(
            [f"응답이 유효한 JSON이 아닙니다({exc.msg}, {exc.lineno}행 {exc.colno}열)."]
        ) from exc
    if not isinstance(data, dict):
        raise ResponseError(["응답의 최상위 값은 JSON 객체여야 합니다."])
    return data


def _check_title_value(value: object, label: str, limit: int) -> list[str]:
    if value is None:
        return [f"{label} 필드가 없습니다."]
    if not isinstance(value, str):
        return [f"{label}은 문자열이어야 합니다."]
    title = value.strip()
    if not title:
        return [f"{label}이 비어 있습니다."]
    errors: list[str] = []
    if "\n" in title or "\r" in title:
        errors.append(f"{label}은 줄바꿈 없는 한 줄이어야 합니다.")
    if len(title) > limit:
        errors.append(f"{label}이 {limit}자를 초과합니다({len(title)}자).")
    return errors


def _parse_bullets(data: dict[str, object], key: str) -> tuple[list[str], list[str]]:
    if key not in data:
        return [], [f"{key} 필드가 없습니다."]
    value = data[key]
    if not isinstance(value, list):
        return [], [f"{key}는 문자열 배열이어야 합니다."]
    if not value:
        return [], [f"{key} 배열이 비어 있습니다."]
    bullets: list[str] = []
    errors: list[str] = []
    for number, item in enumerate(value, start=1):
        label = f"{key}[{number}]"
        if not isinstance(item, str):
            errors.append(f"{label}는 문자열이어야 합니다.")
            continue
        text = LIST_MARKER.sub("", item.strip(), count=1).strip()
        if "\n" in text or "\r" in text:
            errors.append(f"{label}는 줄바꿈 없는 한 줄이어야 합니다.")
        elif not _has_content(text):
            errors.append(f"{label}에 내용이 없습니다.")
        else:
            bullets.append(text)
    return bullets, errors


def _has_content(text: str) -> bool:
    text = text.strip()
    return any(char.isalnum() for char in text) and not PLACEHOLDER.match(text)


def _escape_line_start(text: str) -> str:
    # '- # 제목'은 목록 안의 Markdown 제목으로 렌더링되어 섹션 구조를 흐린다.
    return f"\\{text}" if text.startswith("#") else text
