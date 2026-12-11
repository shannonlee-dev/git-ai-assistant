#!/usr/bin/env bash
# 발표 슬라이드에 실은 터미널 출력을 다시 만든다.
# 임시 저장소에 예제 변경(지출 검증 + 가짜 비밀값 + .env)을 스테이징하고
# mock:// 주소로 실행한다. API 키·네트워크·클립보드를 쓰지 않는다.
#
#   bash presentation/demo.sh
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
git_ai() { uv run --frozen --project "$ROOT" git-ai "$@"; }
section() { printf '\n===== %s\n' "$1"; }

cd "$WORK"
git init -q -b main
git config user.name demo
git config user.email demo@example.invalid

cat > expense.py <<'EOF'
ledger = []

def add_expense(amount, memo):
    ledger.append({"amount": amount, "memo": memo})
EOF
git add expense.py
git commit -qm "chore: init"

cat > expense.py <<'EOF'
ledger = []


class InvalidAmountError(ValueError):
    pass


def add_expense(amount, memo):
    if amount <= 0:
        raise InvalidAmountError(amount)
    ledger.append({"amount": amount, "memo": memo.strip()})
EOF
# 가짜 값이다. 안전 모드가 가리는지 보려고 넣는다.
cat > settings.py <<'EOF'
API_TOKEN = "abc123secretvalue"
ADMIN = "owner@example.com"
OPENAI = "sk-proj-AAAAAAAAAAAAAAAAAAAA"
EOF
printf 'DB_PASSWORD=hunter2\n' > .env
git add -f expense.py settings.py .env

unset AI_API_KEY
# 표준 출력과 표준 오류가 실제 순서대로 섞이게 한다.
export PYTHONUNBUFFERED=1

section "dry-run: API 호출 없이 보낼 입력 요약"
git_ai commit --dry-run 2>&1

section "안전 처리 뒤 AI에게 가는 diff"
uv run --frozen --project "$ROOT" python -c '
import subprocess
from ai_gitgen.safety import protect_git_input
diff = subprocess.run(["git", "diff", "--cached"], capture_output=True, text=True).stdout
files = [".env", "expense.py", "settings.py"]
result = protect_git_input(files, "", diff, enabled=True, max_files=10, max_lines=200, max_bytes=16000)
print(result.diff)
print(f"masked={result.masked_count} excluded={result.excluded_files}")
'

section "마스킹의 한계: 과잉과 누락"
uv run --frozen --project "$ROOT" python -c '
from ai_gitgen.safety import mask_sensitive_text
for line in ["token = get_token(user)", "auth_token: str", "conn = connect(\"admin\", \"hunter2\")"]:
    print(f"{line!r:42} -> {mask_sensitive_text(line)}")
'

section "PR 초안 (mock://pr)"
git_ai pr --api-base-url mock://pr --no-copy 2>&1
echo "exit=$?"

section "형식 위반이 두 번 (mock://invalid)"
git_ai pr --api-base-url mock://invalid --no-copy 2>&1
echo "exit=$?"
