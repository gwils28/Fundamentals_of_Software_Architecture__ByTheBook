"""Export the figures shown in the README from the executed notebooks, in both languages.

    .venv/bin/python tools/export_figures.py

Writes ``docs/figures/<lang>/<name>.png``.
"""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
#: name: (chapter folder, start of the notebook name, position of the figure in the notebook)
FIGURES = {
    "dependencies": ("09_style_foundations", "09_lecture_1", 2),
    "in_memory_grid": ("16_space_based", "16_lecture_1", 2),
    "saga": ("18_microservices", "18_lecture_3", 0),
    "slowness": ("07_scope_of_characteristics", "07_lecture_2", 2),
}


def figures(notebook):
    """PNG images of a notebook, in reading order."""
    cells = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
    images = [o.get("data", {}).get("image/png") for c in cells for o in c.get("outputs", [])]
    return [base64.b64decode(i) for i in images if i]


def main():
    for lang in ("fr", "en"):
        out = ROOT / "docs" / "figures" / lang
        out.mkdir(parents=True, exist_ok=True)
        for name, (folder, start, i) in FIGURES.items():
            notebook, = (ROOT / lang / folder).glob(f"{start}*.ipynb")
            (out / f"{name}.png").write_bytes(figures(notebook)[i])


if __name__ == "__main__":
    main()
