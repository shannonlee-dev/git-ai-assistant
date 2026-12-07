"""AI 요청에 들어갈 Git 입력(파일 목록·status·diff)을 보호한다.

마스킹은 알려진 패턴만 가린다. 모든 민감정보 제거를 보장하지 않는다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import PurePosixPath

MASK = "<MASKED>"
DIFF_HEADER = "diff --git "

# 기본으로 diff 내용을 보내지 않는 파일. 파일 이름은 목록에 남겨 변경 사실만 알린다.
SENSITIVE_FILE_PATTERNS = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.crt",
    "*.cer",
    "*.der",
    "*.jks",
    "*.keystore",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    ".netrc",
    ".npmrc",
    ".pypirc",
    "credentials.json",
)
# .env.example 같은 템플릿은 실제 값을 담지 않는 것이 관례라 diff를 보낸다.
TEMPLATE_SUFFIXES = (".example", ".sample", ".template")

_SECRET_NAME = (
    r"(?:(?:api|access|secret|private)[_-]?key|secret|token|passw(?:or)?d|pwd"
    r"|credentials?)"
)
# 이름이 비밀 키워드로 끝나는 변수·필드의 값. 따옴표 안의 공백 포함 값도 가린다.
# 예: password="a b", "api_key": "x", TOKEN=abc, client_secret: abc
# 이름은 토큰 경계에서만 시작하고 길이를 제한한다. 그렇지 않으면 압축된 JS처럼
# 아주 긴 한 줄에서 모든 위치를 시작점으로 시도해 시간이 제곱으로 늘어난다.
SECRET_ASSIGNMENT = re.compile(
    rf"""(?i)(?<![\w.-])(?P<name>[\w.-]{{0,64}}?{_SECRET_NAME})"""
    r"""(?P<sep>["']?\s*[:=]\s*)"""
    r"""(?:"(?P<dq>[^"\n]*)"|'(?P<sq>[^'\n]*)'|(?P<bare>[^\s"',;]+))"""
)
PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"
)
BEARER_TOKEN = re.compile(r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/=-]{8,}")
TOKEN_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}"),  # OpenAI 형식
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),  # AWS access key id
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}"),  # Google API key
    re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),  # Slack
    re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}"),  # JWT
    # 이메일
    re.compile(r"\b[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}\b"),
)


@dataclass(frozen=True)
class SafetyResult:
    files: list[str]
    status: str
    diff: str
    masked_count: int = 0
    excluded_files: tuple[str, ...] = ()
    omitted_list_files: int = 0
    omitted_diff_files: int = 0
    omitted_lines: int = 0
    omitted_bytes: int = 0

    @property
    def truncated(self) -> bool:
        return bool(
            self.excluded_files
            or self.omitted_list_files
            or self.omitted_diff_files
            or self.omitted_lines
            or self.omitted_bytes
        )

    @property
    def input_bytes(self) -> int:
        """바이트 제한과 같은 기준: 파일 목록 + status + diff의 UTF-8 바이트."""
        parts = ("\n".join(self.files), self.status, self.diff)
        return sum(len(part.encode("utf-8")) for part in parts)


def is_sensitive_file(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    if name.endswith(TEMPLATE_SUFFIXES):
        return False
    return any(fnmatchcase(name, pattern) for pattern in SENSITIVE_FILE_PATTERNS)


def mask_sensitive_text(text: str, api_key: str = "") -> tuple[str, int]:
    total = 0
    if api_key and len(api_key) >= 8:
        total += text.count(api_key)
        text = text.replace(api_key, MASK)

    def replace_assignment(match: re.Match[str]) -> str:
        nonlocal total
        value = match.group("dq") or match.group("sq") or match.group("bare") or ""
        if not value or value == MASK:
            return match.group(0)
        total += 1
        quote = '"' if match.group("dq") else "'" if match.group("sq") else ""
        return f"{match.group('name')}{match.group('sep')}{quote}{MASK}{quote}"

    text, count = PRIVATE_KEY_BLOCK.subn(MASK, text)
    total += count
    text = SECRET_ASSIGNMENT.sub(replace_assignment, text)
    text, count = BEARER_TOKEN.subn(rf"\g<1>{MASK}", text)
    total += count
    for pattern in TOKEN_PATTERNS:
        text, count = pattern.subn(MASK, text)
        total += count
    return text, total


def protect_git_input(
    files: list[str],
    status: str,
    diff: str,
    *,
    enabled: bool,
    max_files: int,
    max_lines: int,
    max_bytes: int,
    api_key: str = "",
) -> SafetyResult:
    if not enabled:
        # 안전 모드를 꺼도 현재 API Key 원문은 어떤 경우에도 보내지 않는다.
        list_out, list_count = _mask_exact("\n".join(files), api_key)
        status_out, status_count = _mask_exact(status, api_key)
        diff_out, diff_count = _mask_exact(diff, api_key)
        return SafetyResult(
            files=list_out.splitlines(),
            status=status_out,
            diff=diff_out,
            masked_count=status_count + diff_count + list_count,
        )

    diff, excluded = _drop_sensitive_files(diff)
    labeled = [
        f"{name} (민감 파일: 내용 제외)" if is_sensitive_file(name) else name
        for name in files
    ]
    # 줄을 자르기 전에 마스킹해야 개인 키 블록이 중간에서 잘려 노출되지 않는다.
    masked_list, list_count = mask_sensitive_text("\n".join(labeled), api_key)
    masked_status, status_count = mask_sensitive_text(status, api_key)
    masked_diff, diff_count = mask_sensitive_text(diff, api_key)

    list_lines = masked_list.splitlines()
    status_lines = masked_status.splitlines()
    limited_diff, omitted_diff_files, omitted_lines = limit_diff(
        masked_diff, max_files, max_lines
    )

    budget = max_bytes
    list_text, cut_list = _fit_bytes("\n".join(list_lines[:max_files]), budget)
    budget -= len(list_text.encode("utf-8"))
    status_text, cut_status = _fit_bytes("\n".join(status_lines[:max_files]), budget)
    budget -= len(status_text.encode("utf-8"))
    diff_text, cut_diff = _fit_bytes(limited_diff, budget)

    return SafetyResult(
        files=list_text.splitlines(),
        status=status_text,
        diff=diff_text,
        masked_count=list_count + status_count + diff_count,
        excluded_files=tuple(excluded),
        omitted_list_files=max(0, len(list_lines) - max_files),
        omitted_diff_files=omitted_diff_files,
        omitted_lines=omitted_lines,
        omitted_bytes=cut_list + cut_status + cut_diff,
    )


def limit_diff(text: str, max_files: int, max_lines: int) -> tuple[str, int, int]:
    kept: list[str] = []
    seen_files = 0
    omitted_files = 0
    omitted_lines = 0
    include_current_file = True
    for line in text.splitlines():
        if line.startswith(DIFF_HEADER):
            seen_files += 1
            include_current_file = seen_files <= max_files
            if not include_current_file:
                omitted_files += 1
        if include_current_file and len(kept) < max_lines:
            kept.append(line)
        else:
            omitted_lines += 1
    return "\n".join(kept), omitted_files, omitted_lines


def _drop_sensitive_files(diff: str) -> tuple[str, list[str]]:
    kept: list[str] = []
    excluded: list[str] = []
    skipping = False
    for line in diff.splitlines():
        if line.startswith(DIFF_HEADER):
            path = _diff_header_path(line)
            skipping = is_sensitive_file(path)
            if skipping:
                excluded.append(path)
        if not skipping:
            kept.append(line)
    return "\n".join(kept), excluded


def _diff_header_path(header: str) -> str:
    """'diff --git a/old b/new'에서 새 경로를 꺼낸다."""
    rest = header[len(DIFF_HEADER) :].strip()
    marker = rest.rfind(" b/") if " b/" in rest else rest.rfind(' "b/')
    path = rest[marker + 1 :] if marker >= 0 else rest
    return path.strip('"')[2:]


def _mask_exact(text: str, api_key: str) -> tuple[str, int]:
    if not api_key or len(api_key) < 8:
        return text, 0
    return text.replace(api_key, MASK), text.count(api_key)


def _fit_bytes(text: str, budget: int) -> tuple[str, int]:
    """UTF-8 바이트 예산에 맞게 문자 경계에서 자른다. 긴 한 줄도 앞부분은 남긴다."""
    data = text.encode("utf-8")
    budget = max(budget, 0)
    if len(data) <= budget:
        return text, 0
    cut = data[:budget].decode("utf-8", errors="ignore")
    return cut, len(data) - len(cut.encode("utf-8"))
