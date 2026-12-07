"""안전 모드: 마스킹 패턴, 민감 파일 제외, 파일·줄·바이트 제한."""

import time

import pytest

from ai_gitgen.safety import (
    MASK,
    is_sensitive_file,
    mask_sensitive_text,
    protect_git_input,
)

API_KEY = "live-key-ABCDEFGHIJ0123456789"


def protect(files=(), status="", diff="", **overrides):
    options = dict(
        enabled=True, max_files=10, max_lines=200, max_bytes=16_000, api_key=API_KEY
    )
    options.update(overrides)
    return protect_git_input(list(files), status, diff, **options)


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ('+password = "correct horse battery"', "correct horse battery"),
        ("+PASSWORD='p@ss w0rd'", "p@ss w0rd"),
        ('+  "api_key": "abc123def456"', "abc123def456"),
        ("+db_password: hunter2", "hunter2"),
        ("+GITHUB_TOKEN=ghp_abcdefghijklmnopqrstuvwxyz0123456789", "ghp_abcdefghij"),
        ("+client_secret=xyz987", "xyz987"),
        ("+auth = 'Bearer abcdefghijklmnop'", "abcdefghijklmnop"),
        ("+key = sk-proj-abcdefghijklmnop", "sk-proj-abcdefghijklmnop"),
        ("+aws = AKIAABCDEFGHIJKLMNOP", "AKIAABCDEFGHIJKLMNOP"),
        ("+g = AIzaSyA1234567890abcdefghijklmnopqrstuv", "AIzaSyA1234567890"),
        ("+contact: dev.team@example.com", "dev.team@example.com"),
        (f"+header = {API_KEY}", API_KEY),
    ],
)
def test_masks_known_secret_patterns(text, secret):
    masked, count = mask_sensitive_text(text, API_KEY)
    assert secret not in masked
    assert MASK in masked
    assert count >= 1


def test_quoted_value_keeps_quotes_and_name():
    masked, _ = mask_sensitive_text('password = "a b c"')
    assert masked == f'password = "{MASK}"'


def test_private_key_block_is_masked_before_line_limit():
    diff = "\n".join(
        [
            "diff --git a/k b/k",
            "+-----BEGIN RSA PRIVATE KEY-----",
            *[f"+line{i}SECRETMATERIAL" for i in range(10)],
            "+-----END RSA PRIVATE KEY-----",
        ]
    )
    result = protect(["k"], "A  k", diff, max_lines=4)
    assert "SECRETMATERIAL" not in result.diff


@pytest.mark.parametrize(
    "text",
    [
        "+max_tokens=args.max_tokens",
        "+tokenizer = Tokenizer()",
        "+DEFAULT_MAX_TOKENS = 700",
    ],
)
def test_ordinary_code_is_not_over_masked(text):
    assert mask_sensitive_text(text) == (text, 0)


@pytest.mark.parametrize(
    ("path", "sensitive"),
    [
        (".env", True),
        ("config/.env.local", True),
        ("certs/server.pem", True),
        ("tls/site.crt", True),
        ("deploy/id_rsa", True),
        ("secret.key", True),
        (".env.example", False),
        ("environment.py", False),
        ("id_rsa.pub", False),
        ("README.md", False),
    ],
)
def test_sensitive_file_detection(path, sensitive):
    assert is_sensitive_file(path) is sensitive


def test_sensitive_file_diff_is_excluded_but_name_kept():
    diff = (
        "diff --git a/.env b/.env\n+TOKEN_VALUE_ONLY_IN_ENV\n"
        "diff --git a/app.py b/app.py\n+print('ok')"
    )
    result = protect([".env", "app.py"], "M  .env\nM  app.py", diff)
    assert "TOKEN_VALUE_ONLY_IN_ENV" not in result.diff
    assert "+print('ok')" in result.diff
    assert result.excluded_files == (".env",)
    assert result.files[0].startswith(".env (민감 파일")
    assert result.truncated


def test_file_and_line_limits_apply_to_all_inputs():
    files = [f"f{i}.txt" for i in range(12)]
    status = "\n".join(f"M  {name}" for name in files)
    diff = "\n".join(f"diff --git a/{n} b/{n}\n+a\n+b" for n in files)
    result = protect(files, status, diff, max_files=2, max_lines=5)
    assert result.files == ["f0.txt", "f1.txt"]
    assert result.status.splitlines() == ["M  f0.txt", "M  f1.txt"]
    assert len(result.diff.splitlines()) == 5
    assert "f2.txt" not in result.diff
    assert result.omitted_list_files == 10
    assert result.omitted_diff_files == 10


def test_byte_limit_cuts_single_huge_line_on_character_boundary():
    diff = "diff --git a/m.js b/m.js\n+" + "가" * 20_000
    result = protect(["m.js"], "M  m.js", diff, max_bytes=1_000)
    assert result.input_bytes <= 1_000
    assert result.omitted_bytes > 0
    result.diff.encode("utf-8")  # 잘린 결과도 올바른 UTF-8이어야 한다.
    assert result.diff.startswith("diff --git a/m.js b/m.js\n+가")


@pytest.mark.parametrize("char", ["x", "가", "a.", "a@"])
def test_masking_long_single_line_stays_fast(char):
    # 압축된 번들처럼 아주 긴 한 줄에서도 정규식이 제곱 시간으로 늘어나지 않아야 한다.
    started = time.perf_counter()
    mask_sensitive_text("+" + char * 100_000)
    assert time.perf_counter() - started < 2


def test_disabled_safe_mode_sends_raw_input_except_current_api_key():
    diff = f"+password = hunter2\n+email me@example.com\n+key {API_KEY}"
    result = protect(["user@example.com.txt"], "", diff, enabled=False, max_files=1)
    assert "hunter2" in result.diff
    assert "me@example.com" in result.diff
    assert result.files == ["user@example.com.txt"]
    assert API_KEY not in result.diff
    assert result.masked_count == 1
