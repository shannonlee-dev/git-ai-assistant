"""OpenAI 호환 Chat Completions REST 클라이언트. 표준 라이브러리만 사용한다.

HTTP 통신과 공급자 응답 봉투(choices/message/content) 해석만 맡는다.
content 안의 JSON 계약 검증은 responses 모듈이 한다.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .constants import DEFAULT_API_TIMEOUT, MOCK_URL_PREFIX

MAX_ERROR_DETAIL = 300

HTTP_STATUS_HINTS = {
    400: "요청 형식이 잘못되었습니다. 모델명, temperature, max_tokens 값을 확인하세요. "
    "일부 모델은 temperature 기본값(1)만 받습니다.",
    401: "인증에 실패했습니다. AI_API_KEY 값이 올바른지 확인하세요.",
    403: "API 키 권한, 결제 설정 또는 모델 접근 권한을 확인하세요.",
    404: "API URL 또는 모델명을 찾을 수 없습니다. --api-base-url과 --model 값을 확인하세요.",
    408: "요청 시간이 초과되었습니다. 잠시 후 다시 시도하세요.",
    413: "요청이 너무 큽니다. --max-files, --max-diff-lines, --max-bytes 값을 줄이세요.",
    422: "요청 파라미터를 처리할 수 없습니다. 모델명과 생성 옵션을 확인하세요.",
    429: "요청 제한 또는 할당량을 초과했습니다. 자동으로 재시도하지 않습니다. "
    "잠시 후 다시 실행하거나 API 쿼터를 확인하세요.",
    500: "AI 제공자 서버 오류입니다. 잠시 후 다시 시도하세요.",
    502: "게이트웨이 뒤의 AI 제공자가 요청을 거부했거나 일시적으로 실패했습니다. "
    "temperature를 지원하지 않는 모델(예: gpt-5-mini, gpt-5.5)이면 "
    "--temperature 1로 실행하거나 다른 모델을 쓰세요. 그 밖에는 잠시 후 다시 시도하세요.",
    503: "AI 서비스를 일시적으로 사용할 수 없습니다. 잠시 후 다시 시도하세요.",
    504: "AI 제공자 응답 시간이 초과되었습니다. 잠시 후 다시 시도하세요.",
}

# 로컬 모의 실행(mock://commit, mock://pr, mock://invalid, mock://error)의 content.
MOCK_CONTENTS = {
    "commit": json.dumps({"title": "feat: 모의 응답 기반 커밋 제목 생성"}),
    "pr": json.dumps(
        {
            "title": "feat: 모의 응답 기반 PR 초안 생성",
            "why": ["API 비용 없이 생성 흐름을 확인하기 위한 모의 응답"],
            "what": ["스테이징된 변경으로 PR 초안을 조립"],
            "how_to_test": ["git-ai pr --api-base-url mock://pr 실행 결과 확인"],
        },
        ensure_ascii=False,
    ),
    "invalid": "JSON이 아닌 모의 응답",
}


class APIError(RuntimeError):
    """AI API 요청이 실패했다. 형식 오류와 달리 재요청하지 않는다."""


class AIClient:
    def __init__(
        self, api_key: str, base_url: str, timeout: float = DEFAULT_API_TIMEOUT
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.strip()
        self.timeout = timeout
        self.call_count = 0

    def generate(
        self,
        messages: list[dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if self.base_url.startswith(MOCK_URL_PREFIX):
            self.call_count += 1
            raw = _mock_response(self.base_url[len(MOCK_URL_PREFIX) :])
        else:
            raw = self._post(payload)
        return self._read_content(raw, max_tokens)

    def _post(self, payload: dict[str, Any]) -> bytes:
        self._check_url()
        try:
            request = Request(
                self.base_url,
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
        except ValueError as exc:
            raise APIError(self._redact(f"잘못된 API URL입니다: {exc}")) from exc

        self.call_count += 1
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return response.read()
        except HTTPError as exc:
            raise APIError(self._http_error_message(exc)) from exc
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise APIError(self._timeout_message()) from exc
            raise APIError(
                self._redact(
                    f"네트워크 오류: {exc.reason}. "
                    "인터넷 연결, API URL, 프록시 설정을 확인하세요."
                )
            ) from exc
        except TimeoutError as exc:
            raise APIError(self._timeout_message()) from exc
        except (OSError, HTTPException) as exc:
            raise APIError(
                self._redact(f"네트워크 오류: 응답을 받는 중 연결이 끊겼습니다({exc}).")
            ) from exc

    def _check_url(self) -> None:
        parts = urlsplit(self.base_url)
        if parts.scheme not in {"http", "https"} or not parts.netloc:
            raise APIError(
                self._redact(
                    f"잘못된 API URL입니다: {self.base_url!r}. "
                    "http(s)://로 시작하는 Chat Completions 주소를 지정하세요."
                )
            )

    def _read_content(self, raw: bytes, max_tokens: int) -> str:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise APIError("AI API 응답을 UTF-8로 읽을 수 없습니다.") from exc
        if not text.strip():
            raise APIError("AI API가 빈 응답을 반환했습니다.")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise APIError(
                "AI API 응답이 JSON이 아닙니다. "
                "--api-base-url이 Chat Completions 주소인지 확인하세요."
            ) from exc
        if not isinstance(data, dict):
            raise APIError("AI API 응답 형식을 해석할 수 없습니다(JSON 객체가 아님).")
        if data.get("error"):
            detail = self._redact(_extract_error_message(data))
            raise APIError(f"AI API 오류 응답: {detail}")

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise APIError("AI API 응답에 choices가 없습니다.")
        choice = choices[0]
        message = choice.get("message") if isinstance(choice, dict) else None
        if not isinstance(message, dict):
            raise APIError("AI API 응답에 message가 없습니다.")

        finish_reason = str(choice.get("finish_reason") or "").lower()
        if finish_reason == "length":
            raise APIError(
                f"AI 응답이 max_tokens 한도({max_tokens})에서 잘렸습니다. "
                "잘린 결과는 사용하지 않습니다. --max-tokens 값을 늘려 다시 실행하세요."
            )
        if finish_reason == "content_filter":
            raise APIError("AI 공급자의 콘텐츠 필터가 응답을 차단했습니다.")

        content = message.get("content")
        if content is None:
            refusal = message.get("refusal")
            reason = f" 거부 사유: {refusal}" if refusal else ""
            raise APIError(f"AI 응답 본문이 null입니다.{reason}")
        if not isinstance(content, str):
            raise APIError("AI 응답 본문이 문자열이 아닙니다.")
        if not content.strip():
            raise APIError("AI 응답 본문이 비어 있습니다.")
        return content.strip()

    def _http_error_message(self, exc: HTTPError) -> str:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except OSError:
            body = ""
        detail = " ".join(_extract_error_message(body).split()) or "응답 본문 없음"
        if len(detail) > MAX_ERROR_DETAIL:
            detail = detail[:MAX_ERROR_DETAIL] + "…"
        parts = [f"AI API 오류({exc.code}): {detail}"]
        hint = HTTP_STATUS_HINTS.get(exc.code)
        if hint:
            parts.append(f"안내: {hint}")
        retry_after = _header(exc.headers, "Retry-After")
        if retry_after:
            parts.append(f"Retry-After: {retry_after}")
        return self._redact(" | ".join(parts))

    def _timeout_message(self) -> str:
        return (
            f"네트워크 타임아웃: {self.timeout:g}초 안에 응답이 없습니다. "
            "자동으로 재시도하지 않습니다."
        )

    def _redact(self, text: str) -> str:
        """오류 메시지에 API Key 원문이 섞여 나가지 않게 한다."""
        if self.api_key:
            text = text.replace(self.api_key, "<MASKED>")
        return text


def _mock_response(kind: str) -> bytes:
    kind = kind.strip("/") or "commit"
    if kind == "error":
        raise APIError(
            "AI API 오류(401): mock auth failed | 안내: " + HTTP_STATUS_HINTS[401]
        )
    content = MOCK_CONTENTS.get(kind, MOCK_CONTENTS["commit"])
    envelope = {"choices": [{"message": {"content": content}, "finish_reason": "stop"}]}
    return json.dumps(envelope, ensure_ascii=False).encode("utf-8")


def _header(headers: Mapping[str, str] | None, name: str) -> str:
    if not headers:
        return ""
    for key, value in headers.items():
        if key.lower() == name.lower():
            return str(value)
    return ""


def _extract_error_message(body: Any) -> str:
    data = body
    if isinstance(body, str):
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            return body.strip()
    if isinstance(data, list):
        return "; ".join(filter(None, (_extract_error_message(item) for item in data)))
    if not isinstance(data, dict):
        return str(data)
    error = data.get("error")
    if isinstance(error, dict):
        nested = _extract_error_message(error)
        if nested:
            return nested
    elif isinstance(error, str) and error:
        return error
    for key in ("message", "detail", "error_description", "code", "status"):
        if data.get(key):
            return str(data[key])
    return ""
