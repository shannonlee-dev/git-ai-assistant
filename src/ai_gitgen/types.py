"""팀 규칙의 명시적인 데이터 계약."""

from __future__ import annotations

from typing import TypedDict


class CommitConfig(TypedDict):
    prefixes: tuple[str, ...]
    scope_required: bool
    subject_max_length: int


class PullRequestConfig(TypedDict):
    # 필수 섹션(Why, What, How to Test)을 순서대로 포함하고, 팀이 추가한 섹션을 더한다.
    sections: tuple[str, ...]
    tone: str
    title_max_length: int
    checklist: tuple[str, ...]


class OutputConfig(TypedDict):
    auto_copy: bool
    copy_target: str


class AIGitgenConfig(TypedDict):
    commit: CommitConfig
    pr: PullRequestConfig
    output: OutputConfig
