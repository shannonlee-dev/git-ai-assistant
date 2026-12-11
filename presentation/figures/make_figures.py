"""발표용 그래프를 저장소의 코드, 테스트, 문서, Git 기록에서 다시 그린다.

저장소 맨 위에서 실행한다(presentation/figures/README.md 참고):
    uv run --frozen --with-requirements presentation/figures/requirements.txt \
        python presentation/figures/make_figures.py
AI API와 네트워크를 쓰지 않는다. 테스트 개수는 `uv run pytest --collect-only`로 센다.
"""

import re
import subprocess
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "presentation" / "figures"
PARAMS_DOC = ROOT / "docs" / "generation-parameters.md"

# 덱(presentation/DESIGN.md)과 같은 값만 쓴다.
TEXT, SUB, GRID = "#111827", "#6b7280", "#e5e7eb"
BLUE, BLUE_SOFT, ORANGE, GRAY = "#257de0", "#9cc3ef", "#f47230", "#bdbdbd"

MODULES = [
    "responses",
    "safety",
    "runner",
    "ai_client",
    "config",
    "clipboard",
    "git_tools",
    "cli",
]


def setup_style():
    for name in ("NanumGothic.ttf", "NanumGothicBold.ttf"):
        path = Path("/usr/share/fonts/truetype/nanum") / name
        if path.exists():
            font_manager.fontManager.addfont(str(path))
    plt.rcParams.update(
        {
            "font.family": "NanumGothic",
            "axes.unicode_minus": False,
            "axes.edgecolor": "#d1d5db",
            "axes.labelcolor": SUB,
            "axes.grid": True,
            "grid.color": GRID,
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": SUB,
            "ytick.color": TEXT,
            "text.color": TEXT,
        }
    )


def header(fig, title, subtitle):
    """제목과 부제를 위에 두고, 그래프 영역의 윗변(그림 높이 비율)을 돌려준다."""
    h = fig.get_figheight()
    fig.text(0.01, 1 - 0.12 / h, title, va="top", fontsize=15, fontweight="bold")
    fig.text(0.01, 1 - 0.45 / h, subtitle, va="top", fontsize=10, color=SUB)
    return 1 - 0.8 / h


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, facecolor="white")
    plt.close(fig)
    print(OUT / name)


def markdown_table(text, marker):
    """marker가 나온 뒤 첫 Markdown 표의 본문 행을 칸 목록으로 돌려준다."""
    rows = []
    for line in text[text.index(marker) :].splitlines()[1:]:
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if not set("".join(cells)) <= set("-: "):
                rows.append(cells)
        elif rows:
            break
    return rows[1:]  # 머리글 제외


def collected_tests():
    result = subprocess.run(
        ["uv", "run", "--frozen", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return Counter(
        Path(line.split("::", 1)[0]).stem.removeprefix("test_")
        for line in result.stdout.splitlines()
        if "::" in line
    )


def line_count(path):
    return len(path.read_text(encoding="utf-8").splitlines())


def fig_tests(tests):
    names = sorted(tests, key=tests.get)
    fig, ax = plt.subplots(figsize=(9, 4.6))
    top = header(
        fig,
        f"모듈별 테스트 {sum(tests.values())}개",
        "pytest가 모은 테스트 수(매개변수별로 셈). API 키·네트워크·시스템 클립보드 없이 실행",
    )
    bars = ax.barh(names, [tests[n] for n in names], color=BLUE, height=0.62)
    ax.bar_label(bars, padding=4, fontsize=10)
    ax.set_xlabel("테스트 수")
    ax.grid(axis="y", visible=False)
    fig.tight_layout(rect=(0, 0, 1, top))
    save(fig, "01_tests_by_module.png")


def fig_module_size():
    src = ROOT / "src" / "ai_gitgen"
    code = {m: line_count(src / f"{m}.py") for m in MODULES}
    test = {m: line_count(ROOT / "tests" / f"test_{m}.py") for m in MODULES}
    names = sorted(MODULES, key=code.get)
    fig, ax = plt.subplots(figsize=(9, 5))
    top = header(
        fig,
        "모듈별 코드 줄 수와 테스트 줄 수",
        "src/ai_gitgen/*.py와 tests/test_*.py의 줄 수(빈 줄·주석 포함)",
    )
    y = range(len(names))
    a = ax.barh([i + 0.2 for i in y], [code[n] for n in names], 0.38, color=BLUE_SOFT)
    b = ax.barh([i - 0.2 for i in y], [test[n] for n in names], 0.38, color=BLUE)
    ax.bar_label(a, padding=3, fontsize=8, color=SUB)
    ax.bar_label(b, padding=3, fontsize=8, color=SUB)
    ax.set_yticks(list(y), names)
    ax.grid(axis="y", visible=False)
    ax.legend(
        handles=[
            Patch(color=BLUE_SOFT, label="코드"),
            Patch(color=BLUE, label="테스트"),
        ],
        loc="lower right",
        frameon=False,
    )
    fig.tight_layout(rect=(0, 0, 1, top))
    save(fig, "02_module_size.png")


def fig_max_tokens(doc):
    rows = markdown_table(doc, "**max_tokens에 추론 토큰이 포함됨**")
    labels = [f"{r[0]} · max_tokens {r[1]}" for r in rows]
    cap = [int(r[1]) for r in rows]
    visible = [int(r[3]) for r in rows]
    reasoning = [int(r[4]) for r in rows]
    cut = ["length" in r[2] for r in rows]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    top = header(
        fig,
        "max_tokens 상한 안에 보이지 않는 추론 토큰이 들어간다",
        "gemini-3.5-flash, 예제 diff(2개 파일, 29줄). 점선이 상한. "
        "PR 700은 상한에 걸려 잘림(finish_reason: length)",
    )
    y = list(range(len(rows)))[::-1]
    ax.barh(y, reasoning, color=BLUE_SOFT, height=0.55)
    ax.barh(
        y,
        visible,
        left=reasoning,
        color=[ORANGE if c else BLUE for c in cut],
        height=0.55,
    )
    for yi, r, v, c, x in zip(y, reasoning, visible, cap, cut):
        ax.plot([c, c], [yi - 0.38, yi + 0.38], color=TEXT, lw=1.5, ls="--")
        ax.text(
            max(r + v, c) + 25,
            yi,
            f"추론 {r} + 출력 {v}" + ("  잘림" if x else ""),
            va="center",
            fontsize=9,
            color=ORANGE if x else TEXT,
        )
    ax.set_yticks(y, labels)
    ax.set_xlim(0, max(cap) * 1.25)
    ax.set_xlabel("토큰")
    ax.grid(axis="y", visible=False)
    ax.legend(
        handles=[
            Patch(color=BLUE_SOFT, label="추론(보이지 않음)"),
            Patch(color=BLUE, label="보이는 출력"),
            Patch(color=ORANGE, label="잘린 출력"),
        ],
        loc="upper right",
        frameon=False,
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0, 1, top))
    save(fig, "03_max_tokens_budget.png")


def fig_temperature_runs(doc):
    rows = markdown_table(doc, "**temperature와 PR 결과**")
    fig, ax = plt.subplots(figsize=(9, 4))
    top = header(
        fig,
        "temperature 0에서도 두 번의 PR 초안 길이가 달랐다",
        "gemini-3.5-flash, max_tokens 2048, 조건당 2회. 막대 위 숫자는 체크리스트를 뺀 불릿 수",
    )
    width = 0.36
    for i, row in enumerate(rows):
        for run, cell in enumerate(row[1:]):
            bullets, chars = (int(n) for n in re.findall(r"\d+", cell))
            x = i + (run - 0.5) * (width + 0.04)
            bar = ax.bar(x, chars, width, color=BLUE if run == 0 else BLUE_SOFT)
            ax.bar_label(bar, [f"{chars}자 · 불릿 {bullets}"], padding=3, fontsize=9)
    ax.set_xticks(range(len(rows)), [f"temperature {r[0]}" for r in rows])
    ax.set_ylabel("본문 글자 수")
    ax.set_ylim(0, 700)
    ax.grid(axis="x", visible=False)
    ax.legend(
        handles=[
            Patch(color=BLUE, label="실행 1"),
            Patch(color=BLUE_SOFT, label="실행 2"),
        ],
        loc="upper right",
        frameon=False,
    )
    fig.tight_layout(rect=(0, 0, 1, top))
    save(fig, "04_temperature_runs.png")


def fig_temperature_support(doc):
    rows = markdown_table(doc, "**모델별 temperature 지원**")
    temps = ["0", "0.2", "1"]
    fig, ax = plt.subplots(figsize=(9, 2.9))
    top = header(
        fig,
        "모델마다 받는 temperature가 다르다",
        "Codyssey 게이트웨이 HTTP 응답 코드(2026-12-07). 200 정상, 502 거부",
    )
    ax.set_xlim(0, len(temps))
    ax.set_ylim(0, len(rows))
    for yi, row in enumerate(reversed(rows)):
        for xi, code in enumerate(row[1:]):
            ok = code == "200"
            ax.add_patch(
                plt.Rectangle(
                    (xi + 0.04, yi + 0.08),
                    0.92,
                    0.84,
                    color=BLUE if ok else ORANGE,
                )
            )
            ax.text(
                xi + 0.5,
                yi + 0.5,
                code,
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
            )
    ax.set_xticks([i + 0.5 for i in range(len(temps))], temps)
    ax.set_yticks(
        [i + 0.5 for i in range(len(rows))],
        [r[0].replace("`", "") for r in reversed(rows)],
    )
    ax.set_xlabel("temperature")
    ax.tick_params(length=0)
    ax.grid(False)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.tight_layout(rect=(0, 0, 1, top))
    save(fig, "05_temperature_support.png")


def fig_commit_prefixes():
    subjects = subprocess.run(
        ["git", "log", "--no-merges", "--format=%s"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    pattern = re.compile(r"^([a-z]+)(?:\([^()]*\))?!?: \S")
    counts = Counter(
        m.group(1) if (m := pattern.match(s)) else "형식 아님" for s in subjects
    )
    names = sorted(counts, key=counts.get)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    top = header(
        fig,
        f"이 저장소의 커밋 제목 {len(subjects)}개, 접두사별",
        "git log --no-merges. 형식: <접두사>[(<범위>)][!]: <요약>",
    )
    bars = ax.barh(
        names,
        [counts[n] for n in names],
        color=[ORANGE if n == "형식 아님" else BLUE for n in names],
        height=0.6,
    )
    ax.bar_label(bars, padding=4, fontsize=10)
    ax.set_xlabel("커밋 수")
    ax.grid(axis="y", visible=False)
    fig.tight_layout(rect=(0, 0, 1, top))
    save(fig, "06_commit_prefixes.png")


def main():
    setup_style()
    doc = PARAMS_DOC.read_text(encoding="utf-8")
    tests = collected_tests()
    fig_tests(tests)
    fig_module_size()
    fig_max_tokens(doc)
    fig_temperature_runs(doc)
    fig_temperature_support(doc)
    fig_commit_prefixes()


if __name__ == "__main__":
    main()
