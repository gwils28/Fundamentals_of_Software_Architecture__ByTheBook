"""Shared figure style for every notebook, matching the gwils28.github.io colour charter.

Typical notebook header::

    from archkit.plotting import set_style, title, finish, COLORS, GREEN, BLUE, AMBER
    set_style()

Palette
-------
The charter defines two hues: **moss green** (primary, hue 102 deg) and **amber**
(secondary, reserved for key figures and highlights), plus **tinted neutrals** pulled
towards green. Multi-series charts add four compatible hues. The categorical order was
validated (protan / deutan / tritan separation, contrast >= 3:1 on the light background):
always take colours in this order, never rotate it.
"""

from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, ListedColormap

# --------------------------------------------------------------------------- charter
#: Moss green scale (primary-50 ... primary-900). The source colour is 700.
PRIMARY = {
    50: "#F3F9F0", 100: "#E4F2DE", 200: "#C9E5BD", 300: "#9FD18A", 400: "#73C251",
    500: "#54A630", 600: "#418523", 700: "#2E6218", 800: "#244E12", 900: "#1B390E",
}
#: Amber scale (secondary-50 ... secondary-900).
SECONDARY = {
    50: "#FEF8EC", 100: "#FDF0D3", 200: "#FADE9E", 300: "#F7CE6E", 400: "#F3B73F",
    500: "#EC9C13", 600: "#C57D11", 700: "#9B5E0D", 800: "#79460C", 900: "#5C330A",
}
#: Neutrals tinted towards green (hue 100 deg): a pure grey muddies the green.
NEUTRAL = {
    50: "#F7F8F6", 100: "#ECEFEB", 200: "#D7DDD5", 300: "#B5BEB1", 400: "#919C8B",
    500: "#687463", 600: "#3B4338", 700: "#272D25", 800: "#181D16", 900: "#0F110D",
}

# --------------------------------------------------------------------------- roles
GREEN = PRIMARY[600]       #: main series
BLUE = "#3A6EA5"           #: second series, slate
AMBER = SECONDARY[600]     #: third series / highlight
PLUM = "#8E4585"
TEAL = "#0F9A8C"
RED = "#B8413B"            #: brick

#: Categorical palette, fixed order (validated: CVD dE >= 11, contrast >= 3:1).
COLORS = [GREEN, BLUE, AMBER, PLUM, TEAL, RED]

BG = NEUTRAL[50]           #: figure background (blog light background)
INK = NEUTRAL[900]         #: main text
INK2 = NEUTRAL[600]        #: secondary text, axis labels
GRAY = NEUTRAL[400]        #: discreet elements (ticks, context series)
LIGHT = NEUTRAL[200]       #: grid, background fills
HIGHLIGHT = SECONDARY[500] #: key figure, notable point (always with a label)

#: Two groups: green / slate (well separated for every type of colour vision).
TWO_CLASS = ListedColormap([GREEN, BLUE])
#: Three groups: green / slate / amber.
THREE_CLASS = ListedColormap([GREEN, BLUE, AMBER])
#: Pale fills for decision regions or bands (same hues, lightened).
REGION_LIGHT = ListedColormap([PRIMARY[100], "#DCE6F1", SECONDARY[100], "#EEDDEA", "#D5EFEC",
                               "#F2DAD8"])

#: Sequential map (one hue, light to dark): the charter green.
SEQ = LinearSegmentedColormap.from_list(
    "archkit_seq", [NEUTRAL[50], PRIMARY[200], PRIMARY[400], PRIMARY[600], PRIMARY[900]])
#: Diverging map: amber <-> neutral <-> green.
DIV = LinearSegmentedColormap.from_list(
    "archkit_div", [SECONDARY[800], SECONDARY[400], NEUTRAL[100], PRIMARY[400], PRIMARY[800]])

_FONT_DIR = Path(__file__).parent / "fonts"
TITLE_FONT = "Archivo"  # replaced by the actual family name once loaded
BODY_FONT = "IBM Plex Sans"
MONO_FONT = "IBM Plex Mono"


def _register_fonts():
    global TITLE_FONT
    for f in _FONT_DIR.glob("*.ttf"):
        try:
            font_manager.fontManager.addfont(str(f))
            if f.name.startswith("Archivo"):
                TITLE_FONT = font_manager.FontProperties(fname=str(f)).get_name()
        except Exception:  # pragma: no cover - unreadable font: keep the fallback
            pass


_register_fonts()


def set_style():
    """Apply the charter style to matplotlib figures."""
    _register_fonts()
    mpl.rcParams.update({
        "figure.figsize": (7.5, 4.5),
        "figure.dpi": 100,
        "savefig.dpi": 150,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
        "font.family": "sans-serif",
        "font.sans-serif": [BODY_FONT, "DejaVu Sans"],
        "font.monospace": [MONO_FONT, "DejaVu Sans Mono"],
        "mathtext.fontset": "dejavusans",
        "axes.unicode_minus": False,
        "axes.edgecolor": NEUTRAL[300],
        "axes.labelcolor": INK2,
        "axes.titlesize": 12.5,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "axes.titlelocation": "left",
        "axes.titlepad": 10,
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.prop_cycle": mpl.cycler(color=COLORS),
        "grid.color": NEUTRAL[200],
        "grid.linewidth": 0.6,
        "xtick.color": GRAY,
        "ytick.color": GRAY,
        "xtick.labelcolor": INK2,
        "ytick.labelcolor": INK2,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "legend.labelcolor": INK2,
        "lines.linewidth": 2,
        "lines.markersize": 5,
        "scatter.edgecolors": BG,
        "patch.edgecolor": BG,
        "image.cmap": "archkit_seq",
        "figure.titlesize": 14,
        "figure.titleweight": "bold",
    })
    for cmap in (SEQ, DIV):
        try:
            mpl.colormaps.register(cmap)
        except ValueError:  # already registered
            pass


def title(ax, main, sub=None):
    """Axes title in Archivo (the figure's message) plus a discreet subtitle (how to read it)."""
    ax.set_title(main, fontfamily=TITLE_FONT, fontweight=800, fontsize=12.5, color=INK,
                 loc="left", pad=22 if sub else 10)
    if sub:
        ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=9, color=INK2, va="bottom")
    return ax


def suptitle(fig, main, sub=None, y=1.0):
    """Left-aligned title for a multi-panel figure."""
    fig.suptitle(main, x=0.01, y=y, ha="left", fontfamily=TITLE_FONT, fontweight=900,
                 fontsize=14, color=INK)
    if sub:
        fig.text(0.01, y - 0.06, sub, ha="left", va="top", fontsize=9.5, color=INK2)
    return fig


def finish(fig, main=None, sub=None):
    """Final layout: optional figure title, then ``tight_layout``."""
    if main:
        suptitle(fig, main, sub)
        fig.tight_layout(rect=(0, 0, 1, 0.90 if sub else 0.95))
    else:
        fig.tight_layout()
    return fig


def key_figure(ax, value, legend, x=0.98, y=0.95, ha="right"):
    """Charter-style key figure: large number in Archivo, monospace caption."""
    ax.text(x, y, value, transform=ax.transAxes, ha=ha, va="top", fontfamily=TITLE_FONT,
            fontweight=900, fontsize=20, color=SECONDARY[700],
            bbox=dict(fc=BG, ec="none", alpha=0.85, pad=1))
    ax.text(x, y - 0.17, legend, transform=ax.transAxes, ha=ha, va="top",
            fontfamily=MONO_FONT, fontsize=8.5, color=INK2)


def annotate_bars(ax, bars, fmt="{:.2f}", inside=False, color=None, fontsize=8.5):
    """Label each bar with its value (only for a handful of bars).

    ``fmt`` is a ``str.format`` template; the decimal separator follows the notebook language.
    """
    from .i18n import get_lang

    for b in bars:
        h = b.get_height()
        w = b.get_width()
        text = fmt.format(h)
        if get_lang() == "fr":
            text = text.replace(",", "\u00a0").replace(".", ",")
        ax.annotate(text, (b.get_x() + w / 2, h), xytext=(0, -12 if inside else 3),
                    textcoords="offset points", ha="center", fontsize=fontsize,
                    color=color or INK2)
    return ax


def label_line(ax, x, y, text, color=None, dx=4, dy=0, **kw):
    """Direct label at the end of a curve (avoids a legend when there are few series)."""
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", va="center",
                fontsize=9, color=color or INK2, **kw)
