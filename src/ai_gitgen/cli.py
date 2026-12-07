"""명령행 입력을 해석하고 검증한다. 실행 흐름은 runner가 맡는다."""

from __future__ import annotations

import argparse
import math
import os

from .constants import (
    AI_API_BASE_URL_ENV,
    AI_MODEL_ENV,
    COPY_TARGETS,
    DEFAULT_API_BASE_URL,
    DEFAULT_CONFIG_FILE,
    DEFAULT_MAX_DIFF_LINES,
    DEFAULT_MAX_FILES,
    DEFAULT_MAX_INPUT_BYTES,
    DEFAULT_MAX_TOKENS,
    DEFAULT_MODEL,
    DEFAULT_TEMPERATURE,
    MAX_TOKENS_RANGE,
    TEMPERATURE_RANGE,
)
from .runner import run_generation, validate_from_stdin


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="git-ai",
        description="Git 변경으로 커밋 메시지와 PR 초안을 만듭니다. "
        "커밋·push·PR 생성은 하지 않습니다.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    commit = subparsers.add_parser("commit", help="스테이징된 변경으로 커밋 제목 생성")
    add_generation_options(commit)
    copy = commit.add_mutually_exclusive_group()
    copy.add_argument(
        "--copy",
        dest="copy",
        action="store_const",
        const=True,
        default=None,
        help="결과를 클립보드에 복사 (기본: 설정 output.auto_copy, 기본값 true)",
    )
    copy.add_argument("--no-copy", dest="copy", action="store_const", const=False)

    pr = subparsers.add_parser("pr", help="PR 제목과 본문 초안 생성")
    add_generation_options(pr)
    pr.add_argument(
        "--base",
        metavar="BRANCH",
        help="스테이징 영역 대신 BRANCH와 HEAD의 merge-base 이후 커밋을 대상으로 함",
    )
    copy = pr.add_mutually_exclusive_group()
    copy.add_argument(
        "--copy",
        dest="copy",
        nargs="?",
        const=True,
        default=None,
        type=parse_copy_target,
        metavar="{full,title,body}",
        help="복사 대상 지정. 값 없이 쓰면 설정 output.copy_target (기본 full)",
    )
    copy.add_argument("--no-copy", dest="copy", action="store_const", const=False)

    validate = subparsers.add_parser(
        "validate-output", help="표준 입력의 생성 결과가 출력 계약을 지키는지 검사"
    )
    validate.add_argument("--config", default=DEFAULT_CONFIG_FILE)
    return parser


def add_generation_options(parser: argparse.ArgumentParser) -> None:
    default_model = os.getenv(AI_MODEL_ENV) or DEFAULT_MODEL
    low_temp, high_temp = TEMPERATURE_RANGE
    low_tokens, high_tokens = MAX_TOKENS_RANGE
    parser.add_argument(
        "--model", default=default_model, help=f"모델 이름 (기본: {default_model})"
    )
    parser.add_argument(
        "--temperature",
        type=parse_temperature,
        default=DEFAULT_TEMPERATURE,
        help=f"{low_temp:g}~{high_temp:g} (기본: {DEFAULT_TEMPERATURE})",
    )
    parser.add_argument(
        "--max-tokens",
        type=parse_max_tokens,
        default=DEFAULT_MAX_TOKENS,
        help=f"생성 토큰 상한 {low_tokens}~{high_tokens} (기본: {DEFAULT_MAX_TOKENS})",
    )
    parser.add_argument(
        "--api-base-url",
        default=os.getenv(AI_API_BASE_URL_ENV) or DEFAULT_API_BASE_URL,
        help="OpenAI 호환 Chat Completions 주소. mock://commit, mock://pr은 모의 응답",
    )
    parser.add_argument("--config", default=DEFAULT_CONFIG_FILE, help="팀 규칙 파일")
    parser.add_argument(
        "--dry-run", action="store_true", help="AI API를 호출하지 않고 전송 요약만 출력"
    )
    safety = parser.add_mutually_exclusive_group()
    safety.add_argument(
        "--safe-mode",
        dest="safe_mode",
        action="store_true",
        default=True,
        help="마스킹·민감 파일 제외·전송량 제한 (기본: 켜짐)",
    )
    safety.add_argument(
        "--no-safe-mode",
        dest="safe_mode",
        action="store_false",
        help="안전 처리 없이 원문 전송 (현재 API Key 원문은 계속 가림)",
    )
    parser.add_argument(
        "--max-files",
        type=parse_positive_int,
        default=DEFAULT_MAX_FILES,
        help=f"안전 모드에서 보낼 최대 파일 수 (기본: {DEFAULT_MAX_FILES})",
    )
    parser.add_argument(
        "--max-diff-lines",
        type=parse_positive_int,
        default=DEFAULT_MAX_DIFF_LINES,
        help=f"안전 모드에서 보낼 최대 diff 줄 수 (기본: {DEFAULT_MAX_DIFF_LINES})",
    )
    parser.add_argument(
        "--max-bytes",
        type=parse_positive_int,
        default=DEFAULT_MAX_INPUT_BYTES,
        help=f"안전 모드에서 보낼 Git 입력 전체 바이트 (기본: {DEFAULT_MAX_INPUT_BYTES})",
    )


def parse_temperature(value: str) -> float:
    try:
        temperature = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("숫자여야 합니다") from exc
    low, high = TEMPERATURE_RANGE
    if not math.isfinite(temperature) or not low <= temperature <= high:
        raise argparse.ArgumentTypeError(f"{low:g} 이상 {high:g} 이하여야 합니다")
    return temperature


def parse_max_tokens(value: str) -> int:
    number = parse_positive_int(value)
    low, high = MAX_TOKENS_RANGE
    if not low <= number <= high:
        raise argparse.ArgumentTypeError(f"{low} 이상 {high} 이하여야 합니다")
    return number


def parse_positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("정수여야 합니다") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("1 이상이어야 합니다")
    return number


def parse_copy_target(value: str) -> str:
    if value not in COPY_TARGETS:
        raise argparse.ArgumentTypeError(
            f"{', '.join(COPY_TARGETS)} 중 하나여야 합니다"
        )
    return value


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "validate-output":
        return validate_from_stdin(args.config)
    return run_generation(args)
