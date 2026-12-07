"""여러 모듈이 함께 쓰는 기본값과 바꿀 수 없는 출력 계약."""

# AI 요청 기본값. 모델 제공 여부는 공급자 계정에서 확인해야 한다.
DEFAULT_MODEL = "gemini-3.5-flash"
DEFAULT_API_BASE_URL = (
    "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
)
DEFAULT_TEMPERATURE = 0.2
DEFAULT_MAX_TOKENS = 2048
TEMPERATURE_RANGE = (0.0, 2.0)
MAX_TOKENS_RANGE = (50, 8192)
DEFAULT_API_TIMEOUT = 30.0

AI_API_KEY_ENV = "AI_API_KEY"
AI_API_BASE_URL_ENV = "AI_API_BASE_URL"
AI_MODEL_ENV = "AI_MODEL"

# 생성 명령 1회가 보낼 수 있는 최대 요청 수: 최초 1회 + 형식 오류 재생성 1회.
MAX_API_CALLS = 2

# 안전 모드 기본값. 16,000바이트는 200줄 x 80자 정도라서 보통의 diff는
# 행 제한이 먼저 걸리고, 한 줄이 비정상적으로 긴 경우에만 바이트 제한이 걸린다.
DEFAULT_MAX_FILES = 10
DEFAULT_MAX_DIFF_LINES = 200
DEFAULT_MAX_INPUT_BYTES = 16_000

DEFAULT_CONFIG_FILE = ".ai-gitgen.yml"

# 미션 출력 계약. 팀 설정은 이 상한을 낮출 수만 있다.
COMMIT_TITLE_HARD_LIMIT = 72
COMMIT_TITLE_RECOMMENDED = 50
PR_TITLE_HARD_LIMIT = 80
REQUIRED_PR_SECTIONS = ("Why", "What", "How to Test")

COPY_TARGETS = ("full", "title", "body")

MOCK_URL_PREFIX = "mock://"

# 터미널 출력 구분선. validate-output 명령이 같은 구분선을 읽는다.
COMMIT_OUTPUT_HEADER = "--- Commit Message ---"
COMMIT_OUTPUT_FOOTER = "----------------------"
PR_TITLE_MARKER = "--- PR Title ---"
PR_BODY_MARKER = "--- PR Body ---"
