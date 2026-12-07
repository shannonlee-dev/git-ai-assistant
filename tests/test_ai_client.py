"""HTTP 클라이언트: 요청 구성과 공급자 오류·비정상 응답 처리."""

import io
import json
from urllib.error import HTTPError, URLError

import pytest
from support import chat_response

from ai_gitgen.ai_client import AIClient, APIError

KEY = "sk-test-client-key-123456"
URL = "https://api.example.test/v1/chat/completions"
MESSAGES = [{"role": "user", "content": "hi"}]


def generate(client=None, max_tokens=300):
    client = client or AIClient(KEY, URL)
    return client.generate(
        MESSAGES, model="m-1", temperature=0.7, max_tokens=max_tokens
    )


def http_error(code, body=b"{}", headers=None):
    return HTTPError(URL, code, "error", headers or {}, io.BytesIO(body))


def test_request_carries_parameters_and_auth(fake_api):
    api = fake_api(chat_response('{"title": "feat: x"}'))
    assert generate() == '{"title": "feat: x"}'
    request = api.requests[0]
    assert request["url"] == URL
    assert request["payload"] == {
        "model": "m-1",
        "messages": MESSAGES,
        "temperature": 0.7,
        "max_tokens": 300,
    }
    assert request["headers"]["Authorization"] == f"Bearer {KEY}"
    assert request["headers"]["Content-type"] == "application/json"


def test_auth_failure_has_hint_and_never_echoes_key(fake_api):
    body = json.dumps({"error": {"message": f"Incorrect API key provided: {KEY}"}})
    fake_api(http_error(401, body.encode()))
    with pytest.raises(APIError) as caught:
        generate()
    message = str(caught.value)
    assert "401" in message and "AI_API_KEY" in message
    assert KEY not in message


def test_long_provider_error_is_flattened_and_shortened(fake_api):
    body = json.dumps({"error": {"message": "quota\n* detail " + "x" * 500}})
    fake_api(http_error(429, body.encode()))
    with pytest.raises(APIError) as caught:
        generate()
    message = str(caught.value)
    assert "\n" not in message and "…" in message and "안내:" in message


def test_gateway_502_suggests_temperature_workaround(fake_api):
    body = b'{"error": {"message": "Provider returned an error."}}'
    fake_api(http_error(502, body))
    with pytest.raises(APIError, match="--temperature 1"):
        generate()


def test_rate_limit_reports_retry_after_without_retrying(fake_api):
    api = fake_api(http_error(429, b'{"error": "quota"}', {"Retry-After": "17"}))
    client = AIClient(KEY, URL)
    with pytest.raises(APIError, match="Retry-After: 17"):
        generate(client)
    assert client.call_count == 1 and len(api.requests) == 1


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (URLError("Name or service not known"), "네트워크 오류"),
        (URLError(TimeoutError("timed out")), "타임아웃"),
        (TimeoutError("timed out"), "타임아웃"),
        (ConnectionResetError("reset"), "연결이 끊겼습니다"),
    ],
)
def test_network_failures(fake_api, error, message):
    fake_api(error)
    with pytest.raises(APIError, match=message):
        generate()


@pytest.mark.parametrize("url", ["ftp://example.test/x", "not a url", "https://"])
def test_invalid_url_fails_before_any_request(fake_api, url):
    api = fake_api()
    client = AIClient(KEY, url)
    with pytest.raises(APIError, match="잘못된 API URL"):
        generate(client)
    assert client.call_count == 0 and api.requests == []


@pytest.mark.parametrize(
    ("body", "message"),
    [
        (b"", "빈 응답"),
        (b"<html>gateway</html>", "JSON이 아닙니다"),
        (b"[]", "JSON 객체가 아님"),
        (b'{"choices": []}', "choices가 없습니다"),
        (b'{"choices": [{}]}', "message가 없습니다"),
        (b'{"error": {"message": "model overloaded"}}', "model overloaded"),
        (chat_response(None), "null"),
        (chat_response(""), "비어 있습니다"),
        (chat_response("   \n"), "비어 있습니다"),
        (chat_response([{"type": "text"}]), "문자열이 아닙니다"),
        (chat_response('{"title": "feat: 잘린', "length"), "--max-tokens"),
        (chat_response(None, "length"), "--max-tokens"),
        (chat_response("x", "content_filter"), "콘텐츠 필터"),
    ],
)
def test_abnormal_responses_are_errors_not_text(fake_api, body, message):
    fake_api(body)
    with pytest.raises(APIError, match=message):
        generate()


def test_null_content_is_never_turned_into_none_string(fake_api):
    fake_api(chat_response(None))
    with pytest.raises(APIError) as caught:
        generate()
    assert "None" not in str(caught.value)


def test_mock_url_uses_same_response_parser_without_network(fake_api):
    api = fake_api()
    client = AIClient("", "mock://pr")
    content = json.loads(generate(client))
    assert set(content) == {"title", "why", "what", "how_to_test"}
    assert client.call_count == 1 and api.requests == []
