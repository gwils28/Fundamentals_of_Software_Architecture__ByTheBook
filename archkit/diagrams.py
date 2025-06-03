"""Architecture diagrams drawn with matplotlib, in the charter colours.

Examples::

    from archkit.diagrams import Diagram, Sequence

    d = Diagram(12, 5, title=t("c9_title"), subtitle=t("c9_sub"))
    d.zone(3.0, 2.5, 5.0, 4.0, t("server"))         # group, drawn behind the boxes
    ui = d.person(1.2, 2.5, t("customer"))
    app = d.box(4.0, 2.5, t("orders"), kind="primary")
    db = d.db(8.0, 2.5, t("orders_db"))
    d.arrow(ui, app, "HTTP")
    d.arrow(app, db)
    d.show()

``show()`` shrinks a text that does not fit its box and reports layout problems: overflowing text,
overlapping boxes, elements outside the canvas. With ``ARCHKIT_STRICT=1`` (set by the build) a
problem raises an error instead of producing a poor figure.
"""

import os
import warnings

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

from . import plotting as _pl
from .plotting import BG, BLUE, INK, INK2, MONO_FONT, NEUTRAL, PLUM, PRIMARY, RED, SECONDARY, TEAL, set_style

#: Box styles: (face, edge, text).
KINDS = {
    "neutral": (NEUTRAL[100], NEUTRAL[400], INK),
    "primary": (PRIMARY[100], PRIMARY[600], PRIMARY[900]),
    "accent": (SECONDARY[100], SECONDARY[600], SECONDARY[900]),
    "blue": ("#DCE6F1", BLUE, "#1E3A5A"),
    "plum": ("#EEDDEA", PLUM, "#4E2349"),
    "teal": ("#D5EFEC", TEAL, "#0A4B45"),
    "danger": ("#F2DAD8", RED, "#5E1F1B"),
    "dark": (PRIMARY[700], PRIMARY[800], "#FFFFFF"),
    "ghost": (BG, NEUTRAL[300], INK2),
}
MIN_FONT = 7.0


class LayoutError(RuntimeError):
    """A figure has unreadable or overlapping elements."""


class Box:
    """Rectangular anchor of a drawn element, centred on (x, y)."""

    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def left(self):
        return (self.x - self.w / 2, self.y)

    @property
    def right(self):
        return (self.x + self.w / 2, self.y)

    @property
    def top(self):
        return (self.x, self.y + self.h / 2)

    @property
    def bottom(self):
        return (self.x, self.y - self.h / 2)

    def overlaps(self, other, tol=0.02):
        return (abs(self.x - other.x) < (self.w + other.w) / 2 - tol
                and abs(self.y - other.y) < (self.h + other.h) / 2 - tol)


class Diagram:
    """Diagram canvas in data coordinates (0..width, 0..height).

    Several diagrams can share a figure: pass ``ax`` and call ``check()`` on each of them, then
    ``plt.show()``; ``show()`` is for a diagram alone in its figure.
    """

    def __init__(self, width=10, height=5, title=None, subtitle=None, scale=0.9, ax=None):
        set_style()
        if ax is None:
            self.fig, self.ax = plt.subplots(figsize=(width * scale, height * scale))
        else:
            self.fig, self.ax = ax.figure, ax
        self.width, self.height = width, height
        self._texts = []      # (text artist, Box): texts that must stay inside their box
        self._boxes = []      # (Box, label): elements that must not overlap
        self.ax.set_xlim(0, width)
        self.ax.set_ylim(0, height)
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        if title:
            self.ax.set_title(title, fontfamily=_pl.TITLE_FONT, fontweight=800, fontsize=13,
                              color=INK, loc="left", pad=20 if subtitle else 8)
        if subtitle:
            self.ax.text(0, 1.01, subtitle, transform=self.ax.transAxes, fontsize=9.5,
                         color=INK2, va="bottom")

    # ------------------------------------------------------------------ elements
    def _width(self, text, fontsize):
        return max(1.2, 0.13 * max(len(s) for s in str(text).split("\n")) * fontsize / 10 + 0.5)

    def _label(self, x, y, text, room, fontsize, color, mono=False, bold=False, zorder=4):
        art = self.ax.text(x, y, text, ha="center", va="center", fontsize=fontsize, color=color,
                           fontfamily=MONO_FONT if mono else None, zorder=zorder,
                           fontweight="bold" if bold else "normal")
        self._texts.append((art, room))

    def _register(self, box, text, overlap=False):
        if not overlap:
            self._boxes.append((box, str(text).replace("\n", " ")))
        return box

    def box(self, x, y, text, w=None, h=0.8, kind="neutral", fontsize=10, mono=False, bold=False,
            ls="-", overlap=False):
        """Rounded box centred on (x, y): a component, a service, a step.

        ``overlap=True`` skips the overlap check (a box placed on purpose over another one).
        """
        w = w or self._width(text, fontsize)
        h = max(h, 0.3 * str(text).count("\n") + 0.5)
        face, edge, color = KINDS[kind]
        self.ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                         boxstyle="round,pad=0,rounding_size=0.12",
                                         fc=face, ec=edge, lw=1.3, ls=ls, zorder=3))
        b = Box(x, y, w, h)
        self._label(x, y, text, b, fontsize, color, mono, bold)
        return self._register(b, text, overlap)

    def db(self, x, y, text, w=None, h=1.1, kind="blue", fontsize=9, overlap=False):
        """Cylinder: a database or a persistent store."""
        w = w or self._width(text, fontsize)
        h = max(h, 0.3 * str(text).count("\n") + 0.9)
        face, edge, color = KINDS[kind]
        cap = 0.28
        self.ax.add_patch(Rectangle((x - w / 2, y - h / 2 + cap / 2), w, h - cap, fc=face, ec="none", zorder=3))
        self.ax.add_patch(Ellipse((x, y - h / 2 + cap / 2), w, cap, fc=face, ec=edge, lw=1.3, zorder=2.9))
        self.ax.add_patch(Ellipse((x, y + h / 2 - cap / 2), w, cap, fc=face, ec=edge, lw=1.3, zorder=3.1))
        for side in (-1, 1):
            self.ax.plot([x + side * w / 2] * 2, [y - h / 2 + cap / 2, y + h / 2 - cap / 2], color=edge, lw=1.3,
                         zorder=3.1)
        self._label(x, y - cap / 2, text, Box(x, y, w, h - cap), fontsize, color)
        return self._register(Box(x, y, w, h), text, overlap)

    def queue(self, x, y, text="", w=1.8, h=0.6, kind="accent", fontsize=9, slots=4, overlap=False):
        """Horizontal tube with message slots: a queue, a topic, a stream. Text goes underneath."""
        face, edge, _ = KINDS[kind]
        self.ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.25",
                                         fc=face, ec=edge, lw=1.3, zorder=3))
        for i in range(slots):
            sx = x - w / 2 + (i + 1) * w / (slots + 1)
            self.ax.add_patch(Rectangle((sx - 0.08, y - h / 4), 0.16, h / 2, fc=edge, ec="none", zorder=4))
        if text:
            self.ax.text(x, y - h / 2 - 0.08, text, ha="center", va="top", fontsize=fontsize, color=INK2, zorder=5,
                         bbox=dict(fc=BG, ec="none", pad=0.6, alpha=0.85))
        return self._register(Box(x, y, w, h), text or "queue", overlap)

    def person(self, x, y, text="", kind="neutral", fontsize=9, size=1.0):
        """Actor: head and shoulders, with the name underneath."""
        face, edge, _ = KINDS[kind]
        self.ax.add_patch(Circle((x, y + 0.27 * size), 0.17 * size, fc=face, ec=edge, lw=1.3, zorder=3))
        self.ax.add_patch(FancyBboxPatch((x - 0.27 * size, y - 0.3 * size), 0.54 * size, 0.34 * size,
                                         boxstyle=f"round,pad=0,rounding_size={0.15 * size}", fc=face, ec=edge,
                                         lw=1.3, zorder=3))
        if text:
            self.ax.text(x, y - 0.38 * size, text, ha="center", va="top", fontsize=fontsize, color=INK2, zorder=5)
        return self._register(Box(x, y, 0.7 * size, 0.9 * size), text or "person")

    def zone(self, x, y, w, h, text="", kind="ghost", ls="--", fontsize=9, fill=0.35, align="left"):
        """Container drawn behind the boxes: a deployment unit, a layer, a quantum, a team."""
        face, edge, color = KINDS[kind]
        self.ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.18",
                                         fc=face, ec="none", alpha=fill, zorder=1))
        self.ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.18",
                                         fc="none", ec=edge, lw=1.2, ls=ls, zorder=1.1))
        if text:
            tx = x - w / 2 + 0.15 if align == "left" else x
            self.ax.text(tx, y + h / 2 - 0.12, text, ha=align, va="top", fontsize=fontsize,
                         color=color, fontweight="bold", zorder=2)
        return Box(x, y, w, h)

    def arrow(self, a, b, text=None, color=None, curve=0.0, style="-|>", lw=1.4, ls="-",
              text_offset=(0, 0.1), fontsize=8.5, src=None, dst=None):
        """Arrow from ``a`` to ``b`` (boxes or (x, y) points). Convention: solid = synchronous call,
        dashed (``ls="--"``) = asynchronous message."""
        p, q = self._anchor(a, b, src, dst)
        arr = FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=12, lw=lw, ls=ls,
                              color=color or NEUTRAL[500], connectionstyle=f"arc3,rad={curve}",
                              shrinkA=2, shrinkB=2, zorder=2.5)
        self.ax.add_patch(arr)
        if text:
            # the middle of an arc3 curve is shifted by rad / 2 times the chord, on its right side
            mx = (p[0] + q[0]) / 2 + curve * (q[1] - p[1]) / 2 + text_offset[0]
            my = (p[1] + q[1]) / 2 - curve * (q[0] - p[0]) / 2 + text_offset[1]
            self.ax.text(mx, my, text, ha="center", va="bottom", fontsize=fontsize, color=color or INK2,
                         fontstyle="italic", zorder=5, bbox=dict(fc=BG, ec="none", pad=0.8, alpha=0.85))
        return arr

    def text(self, x, y, s, fontsize=9, color=INK2, **kw):
        kw.setdefault("ha", "center")
        kw.setdefault("va", "center")
        return self.ax.text(x, y, s, fontsize=fontsize, color=color, zorder=kw.pop("zorder", 5), **kw)

    def note(self, x, y, s, fontsize=8.5):
        """Small amber note (for a point of attention)."""
        return self.ax.text(x, y, s, fontsize=fontsize, color=SECONDARY[800], ha="center", va="center", zorder=6,
                            bbox=dict(boxstyle="round,pad=0.35", fc=SECONDARY[50], ec=SECONDARY[400], lw=0.8))

    def cross(self, x, y, size=0.22, color=RED):
        """Red cross: a failure, a forbidden link."""
        for s in (-1, 1):
            self.ax.plot([x - size, x + size], [y - s * size, y + s * size], color=color, lw=3,
                         solid_capstyle="round", zorder=7)

    def legend(self, items, x=0.1, y=0.18, dx=None, fontsize=8.5):
        """Key at the bottom of the diagram. ``items``: list of ``(kind, text)``, where ``kind`` is a
        box style, or ``"sync"`` / ``"async"`` for the two arrow types."""
        for kind, text in items:
            if kind in ("sync", "async"):
                self.ax.add_patch(FancyArrowPatch((x, y), (x + 0.5, y), arrowstyle="-|>", mutation_scale=10,
                                                  lw=1.4, ls="-" if kind == "sync" else "--", color=NEUTRAL[500]))
                gap = 0.58
            else:
                face, edge, _ = KINDS[kind]
                self.ax.add_patch(Rectangle((x, y - 0.1), 0.3, 0.2, fc=face, ec=edge, lw=1.1, zorder=3))
                gap = 0.4
            self.ax.text(x + gap, y, text, ha="left", va="center", fontsize=fontsize, color=INK2)
            x += dx or gap + 0.105 * len(text) * fontsize / 8.5 + 0.35

    # ------------------------------------------------------------------ geometry
    @staticmethod
    def _anchor(a, b, src=None, dst=None):
        ca = (a.x, a.y) if isinstance(a, Box) else a
        cb = (b.x, b.y) if isinstance(b, Box) else b
        pa = Diagram._side(a, cb, src) if isinstance(a, Box) else a
        pb = Diagram._side(b, ca, dst) if isinstance(b, Box) else b
        return pa, pb

    @staticmethod
    def _side(box, toward, side=None):
        if side:
            return getattr(box, side)
        dx, dy = toward[0] - box.x, toward[1] - box.y
        if abs(dx) * box.h >= abs(dy) * box.w:
            return box.right if dx > 0 else box.left
        return box.top if dy > 0 else box.bottom

    # ------------------------------------------------------------------ checks
    def check(self):
        """Fit the texts to their boxes and list the layout problems."""
        problems = []
        self.fig.canvas.draw()
        inv = self.ax.transData.inverted()

        def size(art):
            bb = art.get_window_extent().transformed(inv)
            return bb.width, bb.height

        for art, room in self._texts:
            while True:
                w, h = size(art)
                if w <= room.w - 0.1 and h <= room.h - 0.04:
                    break
                if art.get_fontsize() <= MIN_FONT:
                    problems.append(f"text overflows its box: {art.get_text()!r}")
                    break
                art.set_fontsize(art.get_fontsize() - 0.5)
        for i, (a, ta) in enumerate(self._boxes):
            for b, tb in self._boxes[i + 1:]:
                if a.overlaps(b):
                    problems.append(f"boxes overlap: {ta!r} and {tb!r}")
        for art in self.ax.texts:
            if art.get_transform() == self.ax.transAxes or not art.get_text():
                continue
            bb = art.get_window_extent().transformed(inv)
            if bb.x0 < -0.3 or bb.x1 > self.width + 0.3 or bb.y0 < -0.3 or bb.y1 > self.height + 0.3:
                problems.append(f"text outside the canvas: {art.get_text()!r}")
        for b, text in self._boxes:
            if (b.left[0] < -0.05 or b.right[0] > self.width + 0.05
                    or b.bottom[1] < -0.05 or b.top[1] > self.height + 0.05):
                problems.append(f"box outside the canvas: {text!r}")
        if problems:
            message = "; ".join(problems)
            if os.environ.get("ARCHKIT_STRICT"):
                raise LayoutError(message)
            warnings.warn(message, stacklevel=2)
        return problems

    def show(self):
        """Check and show the diagram (returns nothing, to avoid a double display in Jupyter)."""
        self.fig.tight_layout()
        self.check()
        plt.show()


class Sequence:
    """Sequence diagram: who calls whom, in which order, and who waits.

    ``Sequence([t("ui"), t("orders")], title=...)`` then ``call(0, 1, text)`` (synchronous, solid),
    ``reply(1, 0, text)`` (thin), ``send(0, 1, text)`` (asynchronous, dashed), ``work(1, text)``,
    ``gap(text)`` and finally ``show()``. Time flows downwards.
    """

    def __init__(self, actors, title=None, subtitle=None, width=11, kinds=None, step=0.62):
        self.actors, self.title, self.subtitle = list(actors), title, subtitle
        self.width, self.step = width, step
        self.kinds = kinds or ["primary"] * len(self.actors)
        self.items = []

    def call(self, a, b, text="", color=None):
        self.items.append(("call", a, b, text, color))
        return self

    def reply(self, a, b, text="", color=None):
        self.items.append(("reply", a, b, text, color))
        return self

    def send(self, a, b, text="", color=None):
        self.items.append(("send", a, b, text, color))
        return self

    def work(self, a, text, kind="accent"):
        self.items.append(("work", a, None, text, kind))
        return self

    def fail(self, a, text):
        """Failure on one lifeline."""
        self.items.append(("work", a, None, text, "danger"))
        return self

    def gap(self, text=""):
        self.items.append(("gap", None, None, text, None))
        return self

    def show(self):
        n = len(self.actors)
        height = self.step * (len(self.items) + 1) + 1.0
        d = Diagram(self.width, height, title=self.title, subtitle=self.subtitle, scale=0.85)
        col = self.width / n
        xs = [col * (i + 0.5) for i in range(n)]
        for x, name, kind in zip(xs, self.actors, self.kinds):
            d.box(x, height - 0.4, name, w=col * 0.86, h=0.7, kind=kind, fontsize=9.5, bold=True)
            d.ax.plot([x, x], [0.1, height - 0.78], color=NEUTRAL[300], lw=1.1, zorder=1)
        y = height - 0.8 - self.step
        for what, a, b, text, style in self.items:
            if what == "work":
                d.box(xs[a], y, text, w=col * 0.94, h=0.42, kind=style, fontsize=8.5)
            elif what == "gap":
                d.text(self.width / 2, y, text, fontsize=8.5, fontstyle="italic",
                       bbox=dict(fc=BG, ec=NEUTRAL[300], boxstyle="round,pad=0.3", lw=0.8))
            else:
                d.arrow((xs[a], y), (xs[b], y), text, ls="--" if what == "send" else "-", color=style,
                        lw=0.9 if what == "reply" else 1.6, style="->" if what == "reply" else "-|>",
                        text_offset=(0, 0.05))
            y -= self.step
        d.show()
