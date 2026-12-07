"""Git 변경 데이터를 읽기 전용 명령으로 수집한다."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

# 모든 명령에 붙는 공통 옵션.
# --no-optional-locks: git status가 인덱스 갱신(쓰기)을 하지 않게 한다.
# core.quotepath=false: 한글 파일명을 8진수 이스케이프 없이 그대로 받는다.
GIT_BASE = ("git", "--no-optional-locks", "-c", "core.quotepath=false")
DIFF_OPTIONS = ("--no-color", "--no-ext-diff", "-M")


class GitError(RuntimeError):
    """Raised when Git data cannot be collected for generation."""


@dataclass(frozen=True)
class GitChangeSet:
    root: Path
    branch: str
    # 파일 목록·status·diff는 항상 같은 비교 범위에서 나온다.
    # 기본: 스테이징 영역 vs HEAD, --base: merge-base vs HEAD
    files: list[str]
    status: str
    diff: str
    base: str | None = None
    unstaged_files: list[str] = field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return bool(self.files)

    @property
    def diff_line_count(self) -> int:
        return len(self.diff.splitlines())


def _run_git(args: list[str], cwd: Path) -> str:
    try:
        result = subprocess.run(
            [*GIT_BASE, *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitError("git 명령을 찾을 수 없습니다. Git을 설치하세요.") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown git error"
        raise GitError(detail)
    return result.stdout


def ensure_project_root(cwd: Path) -> Path:
    try:
        output = _run_git(["rev-parse", "--show-toplevel"], cwd)
    except GitError as exc:
        raise GitError(f"Git 저장소 안에서 실행해야 합니다: {exc}") from exc
    root = Path(output.strip()).resolve()
    if cwd.resolve() != root:
        raise GitError(
            f"Git 프로젝트 루트에서 실행해야 합니다. 현재: {cwd.resolve()} / 루트: {root}"
        )
    return root


def collect_changes(cwd: Path, base: str | None = None) -> GitChangeSet:
    root = ensure_project_root(cwd)
    branch = _run_git(["branch", "--show-current"], root).strip() or "detached"
    if base:
        return _collect_branch_changes(root, branch, base)
    return _collect_staged_changes(root, branch)


def _collect_staged_changes(root: Path, branch: str) -> GitChangeSet:
    entries = _parse_porcelain_status(
        _run_git(["status", "--porcelain=v1", "-z"], root)
    )
    files: list[str] = []
    status_lines: list[str] = []
    unstaged: list[str] = []
    for code, path, original in entries:
        index, worktree = code[0], code[1]
        if index not in " ?!":
            files.append(path)
            status_lines.append(_status_line(index, path, original))
        if index == "?" or worktree not in " !":
            unstaged.append(path)
    diff = _run_git(["diff", "--cached", *DIFF_OPTIONS, "--"], root).rstrip()
    return GitChangeSet(
        root=root,
        branch=branch,
        files=files,
        status="\n".join(status_lines),
        diff=diff,
        unstaged_files=unstaged,
    )


def _collect_branch_changes(root: Path, branch: str, base: str) -> GitChangeSet:
    try:
        _run_git(["rev-parse", "--verify", "--quiet", f"{base}^{{commit}}"], root)
    except GitError as exc:
        raise GitError(f"기준 브랜치를 찾을 수 없습니다: {base}") from exc
    try:
        _run_git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"], root)
    except GitError as exc:
        raise GitError("HEAD 커밋이 없어 브랜치 비교를 할 수 없습니다.") from exc
    try:
        merge_base = _run_git(["merge-base", base, "HEAD"], root).strip()
    except GitError as exc:
        raise GitError(f"{base}와 HEAD의 공통 조상 커밋이 없습니다.") from exc

    name_status = _run_git(
        ["diff", "--name-status", "-z", *DIFF_OPTIONS, merge_base, "HEAD", "--"], root
    )
    files: list[str] = []
    status_lines: list[str] = []
    for code, path, original in _parse_name_status(name_status):
        files.append(path)
        status_lines.append(_status_line(code[0], path, original))
    diff = _run_git(["diff", *DIFF_OPTIONS, merge_base, "HEAD", "--"], root).rstrip()
    return GitChangeSet(
        root=root,
        branch=branch,
        files=files,
        status="\n".join(status_lines),
        diff=diff,
        base=base,
    )


def _status_line(code: str, path: str, original: str | None) -> str:
    if original:
        return f"{code}  {original} -> {path}"
    return f"{code}  {path}"


def _parse_porcelain_status(output: str) -> list[tuple[str, str, str | None]]:
    """`git status --porcelain=v1 -z`: 'XY 경로', 이름 변경은 다음 필드가 원래 경로."""
    fields = output.split("\0")
    entries: list[tuple[str, str, str | None]] = []
    index = 0
    while index < len(fields):
        item = fields[index]
        index += 1
        if len(item) < 4:
            continue
        code, path = item[:2], item[3:]
        original = None
        if code[0] in "RC" or code[1] in "RC":
            original = fields[index]
            index += 1
        entries.append((code, path, original))
    return entries


def _parse_name_status(output: str) -> list[tuple[str, str, str | None]]:
    """`git diff --name-status -z`: 상태, 경로 순이며 이름 변경은 원래·새 경로가 온다."""
    fields = [item for item in output.split("\0") if item]
    entries: list[tuple[str, str, str | None]] = []
    index = 0
    while index < len(fields):
        code = fields[index]
        if code[0] in "RC":
            entries.append((code, fields[index + 2], fields[index + 1]))
            index += 3
        else:
            entries.append((code, fields[index + 1], None))
            index += 2
    return entries
