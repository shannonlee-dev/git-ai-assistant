.PHONY: setup check format test smoke build run pre

setup:
	uv sync --frozen

check:
	uv run --frozen python scripts/check.py
	uv run --frozen ruff check .
	uv run --frozen ruff format --check .

format:
	uv run --frozen ruff check --fix .
	uv run --frozen ruff format .

test:
	uv run --frozen pytest -q

smoke:
	uv run --frozen pytest -q -m smoke

build:
	uv build

run:
	uv run --frozen git-ai

# 발표 자료 열기: 20분 설명용 덱 (presentation/slides.html)
# WSL은 wslview로 Windows 기본 브라우저를, 리눅스는 xdg-open, macOS는 open을 쓴다.
DECK := $(CURDIR)/presentation/slides.html
OPEN := $(firstword $(shell command -v wslview xdg-open open 2>/dev/null))

pre:
	@test -n "$(OPEN)" || { echo "브라우저를 여는 명령(wslview, xdg-open, open)이 없습니다. $(DECK) 을 직접 여세요."; exit 1; }
	@echo "열기: $(DECK)"
	@$(OPEN) "$(DECK)"
