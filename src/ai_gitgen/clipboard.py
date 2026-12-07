"""운영체제 클립보드 명령으로 텍스트를 복사한다. 복사 동작만 담당한다."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Mapping

COPY_TIMEOUT_SECONDS = 5


def find_copy_command(
    platform: str | None = None, env: Mapping[str, str] | None = None
) -> list[str] | None:
    """사용할 수 있는 첫 번째 클립보드 명령을 실행 경로와 함께 돌려준다."""
    platform = platform or sys.platform
    env = os.environ if env is None else env
    if platform == "darwin":
        candidates = [["pbcopy"]]
    elif platform in {"win32", "cygwin"}:
        candidates = [["clip.exe"]]
    else:
        candidates = []
        if env.get("WAYLAND_DISPLAY"):
            candidates.append(["wl-copy"])
        if env.get("DISPLAY"):
            candidates.append(["xclip", "-selection", "clipboard"])
            candidates.append(["xsel", "--clipboard", "--input"])
        # WSL에서는 리눅스 클립보드 도구가 없어도 Windows의 clip.exe를 쓸 수 있다.
        candidates.append(["clip.exe"])
    for command in candidates:
        path = shutil.which(command[0])
        if path:
            return [path, *command[1:]]
    return None


def copy_to_clipboard(text: str) -> tuple[bool, str]:
    """(성공 여부, 사용한 명령 이름 또는 실패 이유)를 돌려준다. 예외를 던지지 않는다."""
    command = find_copy_command()
    if command is None:
        return False, (
            "사용할 수 있는 클립보드 명령이 없습니다 "
            "(macOS: pbcopy, Windows/WSL: clip.exe, "
            "Linux: 그래픽 환경의 wl-copy·xclip·xsel)."
        )
    name = os.path.basename(command[0])
    data, env = _encode_for(name, text)
    try:
        # xclip·wl-copy는 선택 영역을 유지하려고 자식 프로세스를 남긴다.
        # 출력을 파이프로 잡으면 그 자식이 끝날 때까지 기다리게 되므로 버린다.
        result = subprocess.run(
            command,
            input=data,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=COPY_TIMEOUT_SECONDS,
            env=env,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"{name} 실행 실패: {exc}"
    if result.returncode != 0:
        return False, f"{name} 종료 코드 {result.returncode}"
    return True, name


def _encode_for(name: str, text: str) -> tuple[bytes, dict[str, str] | None]:
    if name.lower() == "clip.exe":
        # clip.exe는 UTF-16LE로 받아야 한글이 깨지지 않는다.
        # BOM을 붙이면 BOM 문자(U+FEFF)까지 클립보드에 들어가므로 붙이지 않는다.
        return text.replace("\n", "\r\n").encode("utf-16-le"), None
    if name == "pbcopy":
        # pbcopy는 로캘로 인코딩을 정하므로 UTF-8을 명시한다.
        return text.encode("utf-8"), {**os.environ, "LC_CTYPE": "UTF-8"}
    return text.encode("utf-8"), None
