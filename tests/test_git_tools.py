"""Git 수집: 스테이징 범위만 쓰고, --base는 파일 목록과 diff가 같은 범위를 쓴다."""

import pytest
from support import git, init_repo

from ai_gitgen.git_tools import GitError, collect_changes


@pytest.fixture
def committed(tmp_path):
    init_repo(tmp_path)
    (tmp_path / "keep.txt").write_text("keep\n", encoding="utf-8")
    (tmp_path / "old.txt").write_text("rename me\n" * 5, encoding="utf-8")
    (tmp_path / "gone.txt").write_text("delete me\n", encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "chore: init")
    return tmp_path


def test_staged_change_is_collected(committed):
    (committed / "keep.txt").write_text("keep\nmore\n", encoding="utf-8")
    git(committed, "add", "keep.txt")
    changes = collect_changes(committed)
    assert changes.branch == "main"
    assert changes.files == ["keep.txt"]
    assert changes.status == "M  keep.txt"
    assert "+more" in changes.diff
    assert changes.has_changes


def test_no_changes(committed):
    changes = collect_changes(committed)
    assert not changes.has_changes
    assert changes.diff == ""


def test_unstaged_changes_are_not_mixed_in(committed):
    (committed / "keep.txt").write_text("unstaged edit\n", encoding="utf-8")
    (committed / "new.txt").write_text("untracked\n", encoding="utf-8")
    changes = collect_changes(committed)
    assert not changes.has_changes
    assert changes.diff == ""
    assert sorted(changes.unstaged_files) == ["keep.txt", "new.txt"]


def test_partially_staged_file_uses_only_staged_hunk(committed):
    (committed / "keep.txt").write_text("keep\nstaged\n", encoding="utf-8")
    git(committed, "add", "keep.txt")
    (committed / "keep.txt").write_text("keep\nstaged\nunstaged\n", encoding="utf-8")
    changes = collect_changes(committed)
    assert "+staged" in changes.diff
    assert "unstaged" not in changes.diff


def test_added_deleted_and_renamed_files(committed):
    (committed / "새 파일.txt").write_text("new\n", encoding="utf-8")
    git(committed, "add", "새 파일.txt")
    git(committed, "rm", "-q", "gone.txt")
    git(committed, "mv", "old.txt", "renamed.txt")
    changes = collect_changes(committed)
    assert sorted(changes.files) == ["gone.txt", "renamed.txt", "새 파일.txt"]
    status = changes.status.splitlines()
    assert "A  새 파일.txt" in status
    assert "D  gone.txt" in status
    assert "R  old.txt -> renamed.txt" in status
    assert "새 파일.txt" in changes.diff  # core.quotepath=false: 이스케이프 없음


def test_initial_commit_without_head(tmp_path):
    init_repo(tmp_path)
    (tmp_path / "first.txt").write_text("hello\n", encoding="utf-8")
    git(tmp_path, "add", "first.txt")
    changes = collect_changes(tmp_path)
    assert changes.files == ["first.txt"]
    assert "+hello" in changes.diff


def test_must_run_from_repository_root(committed):
    sub = committed / "sub"
    sub.mkdir()
    with pytest.raises(GitError, match="루트"):
        collect_changes(sub)


def test_outside_any_repository(tmp_path):
    with pytest.raises(GitError, match="Git 저장소"):
        collect_changes(tmp_path)


def test_collection_does_not_modify_repository(committed):
    (committed / "keep.txt").write_text("keep\nmore\n", encoding="utf-8")
    git(committed, "add", "keep.txt")
    before = (
        git(committed, "status", "--porcelain"),
        git(committed, "rev-parse", "HEAD"),
    )
    collect_changes(committed)
    after = (
        git(committed, "status", "--porcelain"),
        git(committed, "rev-parse", "HEAD"),
    )
    assert before == after


# --- PR 기준 브랜치 비교 ---


@pytest.fixture
def feature_branch(committed):
    git(committed, "switch", "-q", "-c", "feature")
    (committed / "feature.txt").write_text("feature work\n", encoding="utf-8")
    git(committed, "add", "feature.txt")
    git(committed, "commit", "-q", "-m", "feat: feature")
    git(committed, "mv", "old.txt", "moved.txt")
    git(committed, "commit", "-q", "-m", "refactor: move")
    # main이 앞서 나가도 merge-base 기준이라 main의 새 변경은 포함되지 않는다.
    git(committed, "switch", "-q", "main")
    (committed / "main-only.txt").write_text("main\n", encoding="utf-8")
    git(committed, "add", "main-only.txt")
    git(committed, "commit", "-q", "-m", "chore: main only")
    git(committed, "switch", "-q", "feature")
    # 스테이징만 한 변경은 브랜치 비교 대상이 아니다.
    (committed / "keep.txt").write_text("staged only\n", encoding="utf-8")
    git(committed, "add", "keep.txt")
    return committed


def test_base_branch_uses_merge_base_range(feature_branch):
    changes = collect_changes(feature_branch, base="main")
    assert changes.base == "main"
    assert changes.branch == "feature"
    assert sorted(changes.files) == ["feature.txt", "moved.txt"]
    assert "R  old.txt -> moved.txt" in changes.status.splitlines()
    assert "main-only" not in changes.diff
    assert "staged only" not in changes.diff
    # 파일 목록과 diff가 같은 범위에서 나왔는지 확인한다.
    diff_files = {
        line.rsplit(" b/", 1)[1]
        for line in changes.diff.splitlines()
        if line.startswith("diff --git ")
    }
    assert diff_files == set(changes.files)


def test_base_branch_without_new_commits_has_no_changes(committed):
    git(committed, "branch", "feature")
    changes = collect_changes(committed, base="feature")
    assert not changes.has_changes


def test_unknown_base_branch_is_an_error(committed):
    with pytest.raises(GitError, match="기준 브랜치를 찾을 수 없습니다: nope"):
        collect_changes(committed, base="nope")
