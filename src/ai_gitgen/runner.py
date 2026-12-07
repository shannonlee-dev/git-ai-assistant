"""생성 명령의 실행 흐름: 수집 → 보호 → 요청 → 검증(최대 1회 재생성) → 출력 → 복사."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from .ai_client import AIClient, APIError
from .clipboard import copy_to_clipboard
from .config import ConfigError, describe_config, load_ai_gitgen_config
from .constants import AI_API_KEY_ENV, MAX_API_CALLS, MOCK_URL_PREFIX
from .git_tools import GitChangeSet, GitError, collect_changes
from .prompts import build_messages, build_retry_messages
from .responses import (
    ResponseError,
    commit_title_warning,
    format_commit_output,
    format_pr_output,
    parse_commit_response,
    parse_pr_response,
    pr_copy_text,
    validate_terminal_output,
)
from .safety import SafetyResult, mask_sensitive_text, protect_git_input
from .types import AIGitgenConfig, OutputConfig

EXIT_SUCCESS = 0
EXIT_FAILURE = 1  # AI 요청 실패, 응답 검증 실패
EXIT_USAGE = 2  # Git·설정·환경 변수 문제

T = TypeVar("T")


def run_generation(args: argparse.Namespace) -> int:
    mode = args.command
    base = getattr(args, "base", None)
    try:
        changes = collect_changes(Path.cwd(), base=base)
        config = load_ai_gitgen_config(changes.root, args.config)
    except GitError as exc:
        _error(str(exc))
        return EXIT_USAGE
    except ConfigError as exc:
        _error(f"{args.config} 설정 오류: {exc}")
        return EXIT_USAGE

    _report_changes(changes, mode)
    if not changes.has_changes:
        return EXIT_SUCCESS

    api_key = os.getenv(AI_API_KEY_ENV, "")
    safety = protect_git_input(
        changes.files,
        changes.status,
        changes.diff,
        enabled=args.safe_mode,
        max_files=args.max_files,
        max_lines=args.max_diff_lines,
        max_bytes=args.max_bytes,
        api_key=api_key,
    )
    _report_safety(safety, args.safe_mode)
    messages = build_messages(
        mode,
        config,
        safety.files,
        safety.status,
        safety.diff,
        base=changes.base,
        truncated=safety.truncated,
    )

    if args.dry_run:
        _print_dry_run(config, safety, messages, args)
        return EXIT_SUCCESS

    if not api_key and not args.api_base_url.startswith(MOCK_URL_PREFIX):
        _error(
            f"{AI_API_KEY_ENV} 환경변수가 설정되지 않았습니다. "
            f'예) export {AI_API_KEY_ENV}="YOUR_KEY"'
        )
        return EXIT_USAGE

    client = AIClient(api_key=api_key, base_url=args.api_base_url)
    _info(
        f"AI API 요청 중... (model={args.model}, temperature={args.temperature:g}, "
        f"max_tokens={args.max_tokens})"
    )
    try:
        if mode == "commit":
            title = _request_valid(
                client,
                messages,
                lambda raw: parse_commit_response(raw, config),
                args,
                api_key,
            )
        else:
            title, body = _request_valid(
                client,
                messages,
                lambda raw: parse_pr_response(raw, config),
                args,
                api_key,
            )
    except APIError as exc:
        _error(str(exc))
        return EXIT_FAILURE
    except ResponseError as exc:
        _error(
            f"AI 응답이 {MAX_API_CALLS}회 연속 출력 계약을 통과하지 못해 "
            f"결과를 출력하지 않습니다: {exc}"
        )
        return EXIT_FAILURE
    finally:
        _info(f"AI API 호출 횟수: {client.call_count}")

    copy_target = resolve_copy_target(args.copy, config["output"])
    if mode == "commit":
        _info("커밋 메시지 생성 완료")
        print()
        print(format_commit_output(title))
        warning = commit_title_warning(title)
        if warning:
            _warn(warning)
        copy_text = title
    else:
        _info("PR 초안 생성 완료")
        print()
        print(format_pr_output(title, body))
        copy_text = pr_copy_text(title, body, copy_target or "full")

    if copy_target:
        _copy_result(copy_text, copy_target if mode == "pr" else "commit")
    return EXIT_SUCCESS


def resolve_copy_target(
    cli_value: bool | str | None, output: OutputConfig
) -> str | None:
    """복사할 대상을 고른다. None이면 복사하지 않는다. CLI 옵션이 설정보다 우선한다."""
    if cli_value is False:
        return None
    if isinstance(cli_value, str):
        return cli_value
    if cli_value is None and not output["auto_copy"]:
        return None
    return output["copy_target"]


def validate_from_stdin(config_path: str) -> int:
    try:
        config = load_ai_gitgen_config(Path.cwd(), config_path)
    except ConfigError as exc:
        _error(f"{config_path} 설정 오류: {exc}")
        return EXIT_USAGE
    errors = validate_terminal_output(sys.stdin.read(), config)
    if errors:
        print("[FAIL] 출력 형식 검증 실패: " + "; ".join(errors))
        return EXIT_FAILURE
    print("[PASS] 출력 형식 검증 통과")
    return EXIT_SUCCESS


def _request_valid(
    client: AIClient,
    messages: list[dict[str, str]],
    parse: Callable[[str], T],
    args: argparse.Namespace,
    api_key: str,
) -> T:
    """정상이면 1회, 출력 계약 위반이면 이유를 붙여 1회만 더 요청한다.

    APIError(인증·네트워크·잘린 응답 등)는 다시 요청해도 같은 결과일 가능성이 크고
    비용만 늘리므로 재요청하지 않고 그대로 올린다.
    """
    request = messages
    for attempt in range(1, MAX_API_CALLS + 1):
        raw = client.generate(
            messages=request,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
        )
        try:
            return parse(raw)
        except ResponseError as exc:
            if attempt == MAX_API_CALLS:
                raise
            _warn(f"AI 응답이 출력 계약을 통과하지 못해 1회 재요청합니다: {exc}")
            if args.safe_mode:
                raw = mask_sensitive_text(raw, api_key)[0]
            request = build_retry_messages(messages, raw, exc.errors)
    raise AssertionError("unreachable")


def _report_changes(changes: GitChangeSet, mode: str) -> None:
    _info(f"현재 브랜치: {changes.branch}")
    if changes.base:
        _info(
            f"비교 범위: {changes.base}와 HEAD의 merge-base..HEAD "
            "(커밋되지 않은 변경은 포함하지 않음)"
        )
    _info(f"Git status 수집 완료: {len(changes.files)}개 파일 변경 감지")
    if not changes.has_changes:
        target = "커밋 메시지" if mode == "commit" else "PR 초안"
        _info(f"변경 사항이 없습니다. {target}을 생성하지 않고 종료합니다.")
    if changes.unstaged_files:
        _info(
            f"스테이징되지 않은 변경 {len(changes.unstaged_files)}개는 대상에서 "
            "제외합니다. 포함하려면 git add 후 다시 실행하세요."
        )
    if changes.has_changes:
        _info(f"Git diff 수집 완료: {changes.diff_line_count}줄")


def _report_safety(safety: SafetyResult, enabled: bool) -> None:
    if not enabled:
        _warn(
            "safe-mode 비활성화: 패턴 마스킹·민감 파일 제외·크기 제한 없이 "
            "Git 입력 원문을 보냅니다(현재 API Key 원문만 가립니다)."
        )
        return
    _info(
        f"safe-mode 적용: 마스킹 {safety.masked_count}건, "
        f"민감 파일 제외 {len(safety.excluded_files)}개, "
        f"diff 생략 파일 {safety.omitted_diff_files}개, "
        f"생략 줄 {safety.omitted_lines}줄, 생략 바이트 {safety.omitted_bytes}"
    )
    if safety.excluded_files:
        _info("내용을 보내지 않은 민감 파일: " + ", ".join(safety.excluded_files))
    if safety.omitted_list_files or safety.omitted_diff_files or safety.omitted_lines:
        _warn(
            "전송 제한으로 일부 변경이 AI 입력에서 빠졌습니다. 결과가 변경 전체를 "
            "반영하지 않을 수 있습니다(--max-files, --max-diff-lines로 조정)."
        )
    if safety.omitted_bytes:
        _warn(
            f"Git 입력이 바이트 제한을 넘어 {safety.omitted_bytes}바이트를 잘랐습니다"
            "(--max-bytes로 조정)."
        )


def _print_dry_run(
    config: AIGitgenConfig,
    safety: SafetyResult,
    messages: list[dict[str, str]],
    args: argparse.Namespace,
) -> None:
    _info("dry-run 모드: AI API를 호출하지 않습니다.")
    _info("AI API 호출 횟수: 0")
    print("--- Dry Run Summary ---")
    print(describe_config(config))
    print(
        f"request: model={args.model}, temperature={args.temperature:g}, "
        f"max_tokens={args.max_tokens}, max_api_calls={MAX_API_CALLS}"
    )
    print(
        f"git input: files={len(safety.files)}, "
        f"status_lines={len(safety.status.splitlines())}, "
        f"diff_lines={len(safety.diff.splitlines())}, bytes={safety.input_bytes}"
    )
    prompt_chars = sum(len(message["content"]) for message in messages)
    print(f"prompt: messages={len(messages)}, characters={prompt_chars}")
    if args.safe_mode:
        print("files sent:")
        print("\n".join(f"- {name}" for name in safety.files))
    else:
        print("files sent: (safe-mode 비활성화 상태에서는 파일 이름을 출력하지 않음)")


def _copy_result(text: str, label: str) -> None:
    ok, detail = copy_to_clipboard(text)
    if ok:
        _info(f"클립보드에 복사했습니다 (대상: {label}, {detail})")
    else:
        _warn(f"클립보드 복사 실패: {detail} 위 출력을 직접 복사하세요.")


def _info(message: str) -> None:
    print(f"[INFO] {message}")


def _warn(message: str) -> None:
    print(f"[WARN] {message}", file=sys.stderr)


def _error(message: str) -> None:
    print(f"[ERROR] {message}", file=sys.stderr)
