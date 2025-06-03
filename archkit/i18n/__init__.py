"""Bilingual label dictionary for every text shown to the reader.

Figure titles, axis labels, legends and printed messages never appear hard-coded in a
notebook: they are looked up here, so the French and English notebooks share the exact
same code cells and differ only by their first line, ``set_lang("fr")`` or ``set_lang("en")``.

Usage::

    from archkit.i18n import set_lang, t, fmt
    set_lang("fr")
    t("c1_cycle_title")                    # label in the current language
    t("c1_version", v=2)                # labels are str.format templates
    fmt(0.1234, 2)                     # '0,12' in French, '0.12' in English

Each chapter keeps its labels in ``archkit/i18n/chXX_<topic>.py`` as a dict
``LABELS = {key: {"fr": ..., "en": ...}}``; the module is registered on import.
"""

import importlib
import pkgutil

_LANG = "en"
LANGS = ("fr", "en")
_LABELS = {}


def register(labels, source="?"):
    """Add a ``{key: {"fr": str, "en": str}}`` dict; duplicate keys must be identical."""
    for key, val in labels.items():
        missing = [lg for lg in LANGS if lg not in val]
        if missing:
            raise ValueError(f"label {key!r} ({source}) lacks languages {missing}")
        if key in _LABELS and _LABELS[key] != val:
            raise ValueError(f"label {key!r} ({source}) redefined with a different text")
        _LABELS[key] = val


def _load_all():
    for m in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{m.name}")
        register(getattr(mod, "LABELS", {}), source=m.name)


def _decimal_comma(text):
    """'1,234.5' -> '1 234,5' (no-break space as thousands separator, present in the charter fonts)."""
    return text.replace(",", "\u00a0").replace(".", ",")


def _patch_matplotlib():
    """Make default tick labels follow the current language (decimal comma in French).

    Locale-independent: works even when no French locale is installed.
    """
    try:
        from matplotlib import ticker
    except ImportError:  # pragma: no cover
        return
    if getattr(ticker.ScalarFormatter, "_archkit_patched", False):
        return
    original = ticker.ScalarFormatter._format_maybe_minus_and_locale

    def patched(self, fmt_, arg):
        text = original(self, fmt_, arg)
        return _decimal_comma(text) if _LANG == "fr" and not self._useLocale else text

    ticker.ScalarFormatter._format_maybe_minus_and_locale = patched
    ticker.ScalarFormatter._archkit_patched = True


def _patch_pandas():
    """Display pandas floats with a decimal comma in French (default display in English)."""
    try:
        import pandas as pd
    except ImportError:  # pragma: no cover
        return
    if _LANG == "fr":
        def float_format(x):
            text = f"{x:,.{pd.get_option('display.precision')}f}"
            if "." in text:
                text = text.rstrip("0").rstrip(".")
            return _decimal_comma(text)
        pd.set_option("display.float_format", float_format)
    else:
        pd.reset_option("display.float_format")


def set_lang(lang):
    """Select the notebook language (``"fr"`` or ``"en"``).

    Also adapts number display: default matplotlib tick labels and pandas tables use a
    decimal comma in French.
    """
    global _LANG
    if lang not in LANGS:
        raise ValueError(f"unknown language {lang!r}; expected one of {LANGS}")
    _LANG = lang
    _patch_matplotlib()
    _patch_pandas()
    return lang


def get_lang():
    """Current language code."""
    return _LANG


def t(key, **kwargs):
    """Label ``key`` in the current language, formatted with ``kwargs``."""
    try:
        text = _LABELS[key][_LANG]
    except KeyError:
        raise KeyError(f"missing label {key!r}") from None
    return text.format(**kwargs) if kwargs else text


def fmt(x, digits=2, pct=False):
    """Format a number for display (decimal comma and no-break space in French)."""
    if pct:
        s = f"{100 * x:,.{digits}f}"
        s = s + (" %" if _LANG == "fr" else "%")
    else:
        s = f"{x:,.{digits}f}"
    if _LANG == "fr":
        s = s.replace(",", " ").replace(".", ",")
    return s


def labels():
    """Read-only view of all registered labels (used by the tests)."""
    return dict(_LABELS)


_load_all()
