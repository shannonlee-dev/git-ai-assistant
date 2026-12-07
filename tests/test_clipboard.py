"""클립보드: 운영체제별 명령 선택과 실패 처리. 실제 클립보드는 쓰지 않는다."""

import subprocess

import pytest

from ai_gitgen import clipboard


@pytest.fixture
def available(monkeypatch):
    """shutil.which가 주어진 명령만 찾도록 한다."""

    def install(*names):
        monkeypatch.setattr(
            clipboard.shutil,
            "which",
            lambda name: f"/bin/{name}" if name in names else None,
        )

    return install


@pytest.mark.parametrize(
    ("platform", "env", "tools", "expected"),
    [
        ("darwin", {}, ["pbcopy"], ["/bin/pbcopy"]),
        ("win32", {}, ["clip.exe"], ["/bin/clip.exe"]),
        ("linux", {"WAYLAND_DISPLAY": "w"}, ["wl-copy", "xclip"], ["/bin/wl-copy"]),
        (
            "linux",
            {"DISPLAY": ":0"},
            ["xclip", "xsel"],
            ["/bin/xclip", "-selection", "clipboard"],
        ),
        ("linux", {"DISPLAY": ":0"}, ["xsel"], ["/bin/xsel", "--clipboard", "--input"]),
        ("linux", {"WAYLAND_DISPLAY": "w"}, ["clip.exe"], ["/bin/clip.exe"]),  # WSL
        ("linux", {}, ["xclip", "wl-copy"], None),  # 그래픽 환경 없음
        ("darwin", {}, [], None),
    ],
)
def test_command_selection(available, platform, env, tools, expected):
    available(*tools)
    assert clipboard.find_copy_command(platform, env) == expected


def test_copy_uses_argument_list_and_utf8(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(clipboard, "find_copy_command", lambda: ["/bin/xclip", "-i"])
    monkeypatch.setattr(clipboard.subprocess, "run", fake_run)
    assert clipboard.copy_to_clipboard("feat: 한글 ✓") == (True, "xclip")
    command, kwargs = calls[0]
    assert command == ["/bin/xclip", "-i"]
    assert kwargs["input"] == "feat: 한글 ✓".encode()
    assert "shell" not in kwargs
    assert kwargs["stdout"] is subprocess.DEVNULL


def test_clip_exe_gets_utf16_without_bom_and_crlf(monkeypatch):
    sent = []
    monkeypatch.setattr(clipboard, "find_copy_command", lambda: ["C:/clip.exe"])
    monkeypatch.setattr(
        clipboard.subprocess,
        "run",
        lambda command, **kw: (
            sent.append(kw["input"]) or subprocess.CompletedProcess(command, 0)
        ),
    )
    clipboard.copy_to_clipboard("제목\n본문")
    assert sent[0] == "제목\r\n본문".encode("utf-16-le")


def test_missing_command_is_reported_not_raised(monkeypatch):
    monkeypatch.setattr(clipboard, "find_copy_command", lambda: None)
    ok, reason = clipboard.copy_to_clipboard("x")
    assert not ok and "클립보드 명령이 없습니다" in reason


@pytest.mark.parametrize(
    "outcome",
    [
        subprocess.CompletedProcess(["x"], 1),
        OSError("exec format error"),
        subprocess.TimeoutExpired(["x"], 5),
    ],
)
def test_copy_failures_return_false(monkeypatch, outcome):
    def fake_run(command, **kwargs):
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    monkeypatch.setattr(clipboard, "find_copy_command", lambda: ["/bin/wl-copy"])
    monkeypatch.setattr(clipboard.subprocess, "run", fake_run)
    ok, reason = clipboard.copy_to_clipboard("x")
    assert not ok and "wl-copy" in reason
