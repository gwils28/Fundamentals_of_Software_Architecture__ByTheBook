"""Build and execute notebooks from their jupytext (percent format) sources, in both languages.

    .venv/bin/python tools/build.py src/fr/01_introduction/01_lecture_1_what_is_architecture.py
    .venv/bin/python tools/build.py src/fr/01_introduction/        # a whole chapter
    .venv/bin/python tools/build.py --all                               # everything
    .venv/bin/python tools/build.py --check                             # parity only

Rules enforced:

- a source ``src/<lang>/<chapter>/<name>.py`` produces ``<lang>/<chapter>/<name>.ipynb``,
  executed from its output folder with its outputs saved; other files of the source folder
  (``README.md``) are copied as they are;
- giving a French source also builds its English twin (and vice versa);
- **parity**: every French file has an English twin with the same name, the same number of
  cells and the same cell types, and the code cells are identical except for the
  ``set_lang("fr")`` / ``set_lang("en")`` line. Text shown to the reader therefore goes
  through ``archkit.i18n.t``.
"""
import argparse
import os
import re
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import jupytext
import nbformat

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
LANGS = ("fr", "en")
SET_LANG = re.compile(r"""set_lang\(\s*["'](fr|en)["']\s*\)""")
EM_DASH = chr(0x2014)  # forbidden character in the whole repository


def twin(path, lang):
    """Same source file in the other language folder."""
    rel = path.resolve().relative_to(SRC)
    return SRC / lang / Path(*rel.parts[1:])


def output_of(src):
    rel = src.resolve().relative_to(SRC)
    return ROOT / rel.parts[0] / Path(*rel.parts[1:]).with_suffix(".ipynb")


def normalise_code(code):
    return SET_LANG.sub('set_lang("xx")', code).rstrip()


def parity_errors(fr_src):
    """List of parity problems between a French source and its English twin."""
    en_src = twin(fr_src, "en")
    if not en_src.exists():
        return [f"{en_src.relative_to(ROOT)} is missing"]
    a, b = jupytext.read(fr_src), jupytext.read(en_src)
    errs = []
    if len(a.cells) != len(b.cells):
        errs.append(f"{fr_src.name}: {len(a.cells)} cells (fr) vs {len(b.cells)} (en)")
    for i, (ca, cb) in enumerate(zip(a.cells, b.cells)):
        if ca.cell_type != cb.cell_type:
            errs.append(f"{fr_src.name}: cell {i} is {ca.cell_type} (fr) vs {cb.cell_type} (en)")
            break
        if ca.cell_type == "code" and normalise_code(ca.source) != normalise_code(cb.source):
            errs.append(f"{fr_src.name}: code cell {i} differs between fr and en")
    for nb, lang, src in ((a, "fr", fr_src), (b, "en", en_src)):
        found = {m.group(1) for c in nb.cells if c.cell_type == "code"
                 for m in SET_LANG.finditer(c.source)}
        if found != {lang}:
            errs.append(f"{src.name} ({lang}): must call set_lang('{lang}') (found {found or 'none'})")
        if any(EM_DASH in c.source for c in nb.cells):
            errs.append(f"{src.name} ({lang}): em dash found (forbidden)")
    return errs


def check_all():
    """Parity of the whole tree: same files on both sides, same structure."""
    errs = []
    for lang, other in (("fr", "en"), ("en", "fr")):
        for p in sorted((SRC / lang).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and not twin(p, other).exists():
                errs.append(f"{p.relative_to(ROOT)} has no {other} twin")
    for p in sorted((SRC / "fr").rglob("*.py")):
        if twin(p, "en").exists():
            errs += parity_errors(p)
    return errs


def execute(src, timeout):
    """Execute one source, trying again when parallel kernels pick the same port."""
    for _ in range(3):
        result = _execute(src, timeout)
        if not (result[2] and "Address already in use" in result[2]):
            break
    return result


def _execute(src, timeout):
    """Execute one source and write its notebook. Returns (path, seconds, error)."""
    from nbclient import NotebookClient

    out = output_of(src)
    out.parent.mkdir(parents=True, exist_ok=True)
    nb = jupytext.read(src)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nb.metadata["language_info"] = {"name": "python"}
    nb.metadata.pop("jupytext", None)
    for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(var, "2")
    os.environ["ARCHKIT_STRICT"] = "1"  # a badly laid out diagram fails the build
    t0 = time.time()
    try:
        NotebookClient(nb, timeout=timeout, kernel_name="archkit",
                       resources={"metadata": {"path": str(out.parent)}}).execute()
    except Exception as e:  # keep going with the other language, report the failure
        return str(src.relative_to(ROOT)), time.time() - t0, f"{type(e).__name__}: {str(e)[-1500:]}"
    for c in nb.cells:
        c.get("metadata", {}).pop("execution", None)
    nbformat.write(nb, out)
    return str(out.relative_to(ROOT)), time.time() - t0, None


def copy_extras(folder):
    """Copy non-source files (README.md...) of a source folder to the output folder."""
    for f in folder.iterdir():
        if f.is_file() and f.suffix != ".py":
            dst = ROOT / f.resolve().relative_to(SRC)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check", action="store_true", help="parity check only")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--lang", choices=LANGS, help="build only this language")
    a = ap.parse_args()

    if a.check:
        errs = check_all()
        print("\n".join(errs) or "parity OK")
        return 1 if errs else 0

    targets = [SRC / "fr"] if a.all else [Path(p) for p in a.paths]
    srcs = []
    for p in targets:
        p = p.resolve()
        files = sorted(p.rglob("*.py")) if p.is_dir() else [p]
        for f in files:
            for lang in ([a.lang] if a.lang else LANGS):
                srcs.append(twin(f, lang))
    srcs = list(dict.fromkeys(srcs))
    errs = []
    for f in sorted({twin(s, "fr") for s in srcs}):
        if f.exists():
            errs += parity_errors(f)
        else:
            errs.append(f"{f.relative_to(ROOT)} is missing")
    if errs:
        print("PARITY ERRORS:\n  " + "\n  ".join(errs))
        return 1
    for folder in {s.parent for s in srcs}:
        copy_extras(folder)
    failed = 0
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        for path, secs, err in ex.map(execute, srcs, [a.timeout] * len(srcs)):
            if err:
                failed += 1
                print(f"FAILED {path} after {secs:.0f} s\n{err}\n")
            else:
                print(f"ok {path} ({secs:.0f} s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
