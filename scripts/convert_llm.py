"""GGUF is loaded as-is. This script only checks that the file is in the project."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import GGUF_NAME, MODELS_DIR, gguf_file  # noqa: E402

REPO = "https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/tree/main"


def main() -> None:
    path = gguf_file()
    if path is None:
        print(f"В {MODELS_DIR} нет {GGUF_NAME}.")
        print(f"Скачайте один официальный файл и положите его в папку проекта: {REPO}")
        print("Части 00001-of-00002 не подходят. Сборка ONNX больше не нужна.")
        sys.exit(1)
    print(f"GGUF найден, конвертация не нужна: {path}")


if __name__ == "__main__":
    main()
