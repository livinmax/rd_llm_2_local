"""Draw the jobless component map for the README.

Run from the project root:

    .venv\\Scripts\\python.exe scripts\\draw_solution.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "docs" / "solution.png"

GROUPS = {
    "user": ("#d8f3ef", "#0f6f76", "#14343a"),
    "ui": ("#c7ebe6", "#14656c", "#14343a"),
    "api": ("#d6e4f5", "#2c5f8a", "#14343a"),
    "chat": ("#e4f0d4", "#4d7a2a", "#14343a"),
    "rag": ("#fde8c8", "#b86a12", "#14343a"),
    "agent": ("#f8d6d0", "#a33b32", "#14343a"),
    "llm": ("#e6d9f2", "#6b3d8a", "#14343a"),
    "store": ("#ece7df", "#6b5b4b", "#14343a"),
    "index": ("#dce8d4", "#3f6b3a", "#14343a"),
}

# id, label, note, group, x, y, w, h
NODES = [
    ("user", "User", "", "user", 22.0, 88.0, 22.0, 9.0),
    ("ui", "Chat window", "tray icon", "ui", 58.0, 88.0, 26.0, 9.0),
    ("launch", "Launcher", "run.py", "ui", 94.0, 88.0, 22.0, 9.0),
    ("api", "FastAPI", "127.0.0.1:8765", "api", 58.0, 72.0, 26.0, 9.0),
    ("chat", "Chat service", "one reply", "chat", 22.0, 54.0, 24.0, 9.5),
    ("router", "Router", "RAG / agent / both", "chat", 54.0, 54.0, 26.0, 9.5),
    ("rag", "RAG", "e5, FTS, reranker", "rag", 90.0, 60.0, 28.0, 9.5),
    ("agents", "Agents", "web, SAP, desktop", "agent", 90.0, 46.0, 28.0, 9.5),
    ("llm", "Qwen GGUF", "7B, optional 3B", "llm", 128.0, 53.0, 26.0, 9.5),
    ("folder", "Project folder", "Office, PDF, scans", "index", 22.0, 20.0, 28.0, 9.5),
    ("sync", "Folder sync", "watcher + extract", "index", 58.0, 20.0, 26.0, 9.5),
    ("ocr", "OCR", "RapidOCR", "index", 90.0, 20.0, 20.0, 9.5),
    ("index", "Index", "FTS + FAISS", "store", 118.0, 20.0, 24.0, 9.5),
    ("sqlite", "SQLite", "registry + chats", "store", 148.0, 20.0, 24.0, 9.5),
    ("models", "Model files", "models_cache", "store", 176.0, 20.0, 22.0, 9.5),
]


def _node_map() -> dict[str, dict]:
    found = {}
    for node_id, label, note, group, x, y, w, h in NODES:
        found[node_id] = {
            "id": node_id,
            "label": label,
            "note": note,
            "group": group,
            "x": x,
            "y": y,
            "w": w,
            "h": h,
        }
    return found


def _box(ax, node: dict) -> None:
    fill, edge, text = GROUPS[node["group"]]
    x, y, w, h = node["x"], node["y"], node["w"], node["h"]
    ax.add_patch(
        FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.22,rounding_size=0.6",
            linewidth=1.5,
            facecolor=fill,
            edgecolor=edge,
            zorder=3,
        )
    )
    title_y = y + (1.25 if node["note"] else 0)
    ax.text(
        x,
        title_y,
        node["label"],
        ha="center",
        va="center",
        fontsize=13.5,
        color=text,
        fontweight="semibold",
        zorder=4,
    )
    if node["note"]:
        ax.text(x, y - 1.95, node["note"], ha="center", va="center", fontsize=9.2, color=text, alpha=0.82, zorder=4)


def _poly(ax, points: list[tuple[float, float]]) -> None:
    color = "#3d5c62"
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    ax.plot(xs[:-1], ys[:-1], color=color, lw=1.8, zorder=2, solid_capstyle="round")
    ax.add_patch(
        FancyArrowPatch(
            points[-2],
            points[-1],
            arrowstyle="-|>",
            mutation_scale=12,
            color=color,
            lw=1.8,
            shrinkA=0,
            shrinkB=0,
            zorder=2,
        )
    )


def _side(node: dict, side: str) -> tuple[float, float]:
    if side == "left":
        return node["x"] - node["w"] / 2, node["y"]
    if side == "right":
        return node["x"] + node["w"] / 2, node["y"]
    if side == "top":
        return node["x"], node["y"] + node["h"] / 2
    return node["x"], node["y"] - node["h"] / 2


def draw_edges(ax, nodes: dict[str, dict]) -> None:
    n = nodes
    _poly(ax, [_side(n["user"], "right"), _side(n["ui"], "left")])
    _poly(ax, [_side(n["launch"], "left"), _side(n["ui"], "right")])
    _poly(ax, [_side(n["ui"], "bottom"), _side(n["api"], "top")])
    _poly(
        ax,
        [
            _side(n["api"], "bottom"),
            (n["api"]["x"], 64.0),
            (n["chat"]["x"], 64.0),
            _side(n["chat"], "top"),
        ],
    )
    _poly(ax, [_side(n["chat"], "right"), _side(n["router"], "left")])
    _poly(
        ax,
        [
            _side(n["router"], "right"),
            (72.0, n["router"]["y"]),
            (72.0, n["rag"]["y"]),
            _side(n["rag"], "left"),
        ],
    )
    _poly(
        ax,
        [
            (72.0, n["router"]["y"]),
            (72.0, n["agents"]["y"]),
            _side(n["agents"], "left"),
        ],
    )
    _poly(
        ax,
        [
            _side(n["rag"], "right"),
            (110.0, n["rag"]["y"]),
            (110.0, n["llm"]["y"] + 2.0),
            (n["llm"]["x"] - n["llm"]["w"] / 2, n["llm"]["y"] + 2.0),
        ],
    )
    _poly(
        ax,
        [
            _side(n["agents"], "right"),
            (110.0, n["agents"]["y"]),
            (110.0, n["llm"]["y"] - 2.0),
            (n["llm"]["x"] - n["llm"]["w"] / 2, n["llm"]["y"] - 2.0),
        ],
    )
    _poly(
        ax,
        [
            _side(n["llm"], "top"),
            (n["llm"]["x"], 80.0),
            (n["ui"]["x"] + 8.0, 80.0),
            (n["ui"]["x"] + 8.0, n["ui"]["y"] - n["ui"]["h"] / 2),
        ],
    )
    _poly(ax, [_side(n["folder"], "right"), _side(n["sync"], "left")])
    _poly(ax, [_side(n["sync"], "right"), _side(n["ocr"], "left")])
    _poly(ax, [_side(n["ocr"], "right"), _side(n["index"], "left")])
    _poly(
        ax,
        [
            (n["rag"]["x"] + n["rag"]["w"] / 2, n["rag"]["y"] - 2.0),
            (108.0, n["rag"]["y"] - 2.0),
            (108.0, 32.0),
            (n["index"]["x"], 32.0),
            _side(n["index"], "top"),
        ],
    )
    _poly(
        ax,
        [
            _side(n["chat"], "bottom"),
            (n["chat"]["x"], 34.0),
            (n["sqlite"]["x"], 34.0),
            _side(n["sqlite"], "top"),
        ],
    )
    _poly(ax, [_side(n["llm"], "bottom"), (n["llm"]["x"], 32.5), (n["models"]["x"], 32.5), _side(n["models"], "top")])


def render(out: Path, dpi: int) -> Path:
    plt.rcParams["font.family"] = "Segoe UI"
    plt.rcParams["axes.unicode_minus"] = False

    nodes = _node_map()
    fig = plt.figure(figsize=(20.5, 11.0), dpi=dpi, facecolor="#f7fbfa")
    ax = fig.add_subplot(111)
    ax.set_facecolor("#f7fbfa")
    ax.set_xlim(0, 192)
    ax.set_ylim(6, 100)
    ax.axis("off")

    layers = (
        (82.0, 14.0, "#e7f6f4", "1. Desktop"),
        (38.0, 40.0, "#f7f1e8", "2. Assistant"),
        (10.0, 24.0, "#eeeae3", "3. Documents, index, and models"),
    )
    for y, h, color, title in layers:
        ax.add_patch(
            FancyBboxPatch(
                (2.0, y),
                188.0,
                h,
                boxstyle="round,pad=0.25,rounding_size=0.8",
                linewidth=0,
                facecolor=color,
                zorder=0,
            )
        )
        ax.text(5.0, y + h - 2.2, title, fontsize=12.5, color="#14656c", fontweight="bold", zorder=1)

    draw_edges(ax, nodes)
    for node in nodes.values():
        _box(ax, node)

    fig.suptitle("Components", fontsize=22, fontweight="bold", color="#14343a", y=0.97)
    fig.subplots_adjust(left=0.02, right=0.985, top=0.91, bottom=0.04)

    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Component map of the local assistant.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="PNG output path")
    parser.add_argument("--dpi", type=int, default=140)
    args = parser.parse_args()
    path = render(args.out, args.dpi)
    print(path)


if __name__ == "__main__":
    main()
