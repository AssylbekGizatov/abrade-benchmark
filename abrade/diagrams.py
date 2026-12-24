"""Concept, data-flow and user-flow diagrams, drawn in code so that counts come from the data.

Coordinates are inches with the origin in the top left corner. Text is wrapped by measuring it,
and a box that is too small for its text raises an error instead of overflowing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

from . import figures
from .config import RESULTS
from .figures import AXIS, BLUE, INK, MUTED, ORANGE

FILL = {"process": "#eaf2fc", "store": "#f3f3f3", "model": "#fdeee5", "decision": "#ffffff", "plain": "#ffffff"}
EDGE = {"process": BLUE, "store": "#8c8c8c", "model": ORANGE, "decision": INK, "plain": AXIS}


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    def side(self, name: str, shift: float = 0.0) -> tuple[float, float]:
        return {
            "left": (self.x, self.y + self.h / 2 + shift),
            "right": (self.x + self.w, self.y + self.h / 2 + shift),
            "top": (self.x + self.w / 2 + shift, self.y),
            "bottom": (self.x + self.w / 2 + shift, self.y + self.h),
        }[name]


class Canvas:
    def __init__(self, width: float, height: float):
        margin = 0.03  # room for the outer lines; one unit stays one inch
        self.fig = plt.figure(figsize=(width + 2 * margin, height + 2 * margin))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(-margin, width + margin)
        self.ax.set_ylim(height + margin, -margin)
        self.ax.axis("off")
        self._renderer = self.fig.canvas.get_renderer()

    # --- text ----------------------------------------------------------------
    def measure(self, text: str, size: float, bold: bool = False) -> tuple[float, float]:
        t = self.ax.text(0, 0, text, fontsize=size, fontweight="bold" if bold else "normal")
        box = t.get_window_extent(self._renderer)
        t.remove()
        return box.width / self.fig.dpi, box.height / self.fig.dpi

    def wrap(self, text: str, width: float, size: float, bold: bool = False) -> list[str]:
        lines = []
        for paragraph in text.split("\n"):
            line = ""
            for word in paragraph.split():
                candidate = f"{line} {word}".strip()
                if line and self.measure(candidate, size, bold)[0] > width:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
            lines.append(line)
        return lines

    def text(self, x, y, text, size=8.0, color=INK, bold=False, ha="left", va="center", italic=False):
        self.ax.text(
            x,
            y,
            text,
            fontsize=size,
            color=color,
            fontweight="bold" if bold else "normal",
            ha=ha,
            va=va,
            fontstyle="italic" if italic else "normal",
        )

    def _fill(self, box: Box, title: str, body: str, size: float, pad: float, width: float | None = None):
        width = width or box.w - 2 * pad
        head = self.wrap(title, width, size, True) if title else []
        rest = self.wrap(body, width, size - 0.8) if body else []
        step, small = size * 1.22 / 72, (size - 0.8) * 1.24 / 72
        total = len(head) * step + len(rest) * small + (0.03 if head and rest else 0)
        if total > box.h - 0.06:
            raise ValueError(f"text of box {title!r} needs {total:.2f} in, box is {box.h:.2f} in high")
        y = box.y + (box.h - total) / 2
        for line in head:
            self.text(box.x + box.w / 2, y + step / 2, line, size, bold=True, ha="center")
            y += step
        y += 0.03 if head and rest else 0
        for line in rest:
            self.text(box.x + box.w / 2, y + small / 2, line, size - 0.8, MUTED, ha="center")
            y += small

    # --- shapes --------------------------------------------------------------
    def box(self, x, y, w, h, title, body="", kind="process", size=8.0) -> Box:
        b = Box(x, y, w, h)
        if kind == "store":  # data at rest: open on the right, as in data-flow notation
            self.ax.add_patch(Rectangle((x, y), w, h, facecolor=FILL[kind], edgecolor="none", zorder=2))
            for yy in (y, y + h):
                self.ax.plot([x, x + w], [yy, yy], color=EDGE[kind], lw=1, zorder=3)
            self.ax.plot([x, x], [y, y + h], color=EDGE[kind], lw=1, zorder=3)
            self.ax.plot([x + 0.05, x + 0.05], [y, y + h], color=EDGE[kind], lw=1, zorder=3)
        else:
            self.ax.add_patch(
                FancyBboxPatch(
                    (x, y),
                    w,
                    h,
                    boxstyle="round,pad=0,rounding_size=0.06",
                    facecolor=FILL[kind],
                    edgecolor=EDGE[kind],
                    lw=1,
                    zorder=2,
                )
            )
        self._fill(b, title, body, size, 0.09)
        return b

    def diamond(self, x, y, w, h, title, size=7.6) -> Box:
        b = Box(x, y, w, h)
        self.ax.add_patch(
            Polygon(
                [b.side("top"), b.side("right"), b.side("bottom"), b.side("left")],
                closed=True,
                facecolor=FILL["decision"],
                edgecolor=EDGE["decision"],
                lw=1,
                zorder=2,
            )
        )
        self._fill(b, title, "", size, 0, width=w * 0.62)
        return b

    def lane(self, x, y, w, h, title):
        self.ax.add_patch(Rectangle((x, y), w, h, facecolor="#fafafa", edgecolor=AXIS, lw=0.8, zorder=0))
        self.text(x + 0.1, y + 0.13, title, 8, MUTED, bold=True)

    # --- connections ---------------------------------------------------------
    def path(self, points: list[tuple[float, float]], label: str = "", at: int = 0, dashed: bool = False, offset=(0, -0.08)):
        """A line through the points with an arrow head at the end; the label sits on segment `at`."""
        xs, ys = zip(*points, strict=True)
        self.ax.plot(
            xs[:-1] + (xs[-1],), ys, color=MUTED, lw=1, ls=(0, (4, 3)) if dashed else "-", zorder=1, solid_capstyle="butt"
        )
        self.ax.annotate(
            "",
            xy=points[-1],
            xytext=points[-2],
            zorder=4,
            arrowprops={"arrowstyle": "-|>", "color": MUTED, "lw": 0, "mutation_scale": 8, "shrinkA": 0, "shrinkB": 0},
        )
        if label:
            (x0, y0), (x1, y1) = points[at], points[at + 1]
            self.ax.text(
                (x0 + x1) / 2 + offset[0],
                (y0 + y1) / 2 + offset[1],
                label,
                fontsize=7.2,
                color=MUTED,
                ha="center",
                va="center",
                zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6},
            )

    def link(self, a: Box, b: Box, out="right", into="left", label="", shift_a=0.0, shift_b=0.0, **kw):
        """Straight if the ends line up, otherwise with one step in the middle."""
        p, q = a.side(out, shift_a), b.side(into, shift_b)
        if abs(p[0] - q[0]) < 1e-6 or abs(p[1] - q[1]) < 1e-6:
            points = [p, q]
        elif out in ("left", "right") and into in ("left", "right"):
            mid = (p[0] + q[0]) / 2
            points = [p, (mid, p[1]), (mid, q[1]), q]
        elif out in ("top", "bottom") and into in ("top", "bottom"):
            mid = (p[1] + q[1]) / 2
            points = [p, (p[0], mid), (q[0], mid), q]
        elif out in ("left", "right"):
            points = [p, (q[0], p[1]), q]
        else:
            points = [p, (p[0], q[1]), q]
        self.path(points, label, **kw)


# --- figure 1: the idea ------------------------------------------------------
def concept():
    c = Canvas(6.3, 3.05)
    c.text(0.0, 0.12, "a  The cycle of inquiry", 9, bold=True)
    puzzle = c.box(0.72, 0.38, 1.36, 0.52, "Puzzle", "something unexpected", "plain")
    abduction = c.box(1.5, 1.22, 1.3, 0.62, "Abduction", "an explanation that would make it expected", "model")
    deduction = c.box(0.72, 2.2, 1.36, 0.52, "Deduction", "what follows from it", "process")
    induction = c.box(0.0, 1.22, 1.3, 0.62, "Induction", "what the evidence says about it", "process")
    c.path([puzzle.side("right"), (2.4, 0.64), (2.4, 1.22)])
    c.path([(2.4, 1.84), (2.4, 2.46), deduction.side("right")])
    c.path([deduction.side("left"), (0.4, 2.46), (0.4, 1.84)])
    c.path([(0.4, 1.22), (0.4, 0.64), puzzle.side("left")])
    _ = abduction, induction
    x0, y0, cw, rh = 3.96, 0.98, 0.585, 0.38
    c.text(3.2, 0.12, "b  Who supplies what at each level", 9, bold=True)
    for j, name in enumerate(("Explanation", "Results", "Structure", "Wording")):
        c.ax.text(x0 + cw * (j + 0.5), y0 - 0.1, name, fontsize=7.4, color=MUTED, ha="center", va="baseline")
    rows = [("L1  Polish", "HHHB"), ("L2  Rewrite", "HHBM"), ("L3  Draft", "HHMM"), ("L4  Complete", "MMMM")]
    colors = {"H": BLUE, "B": "#c9b5b1", "M": ORANGE}
    for i, (name, who) in enumerate(rows):
        c.text(3.2, y0 + rh * (i + 0.5), name, 8)
        for j, w in enumerate(who):
            c.ax.add_patch(
                Rectangle((x0 + cw * j + 0.02, y0 + rh * i + 0.02), cw - 0.04, rh - 0.04, facecolor=colors[w], edgecolor="none")
            )
            c.ax.text(
                x0 + cw * (j + 0.5),
                y0 + rh * (i + 0.5),
                {"H": "author", "B": "both", "M": "model"}[w],
                fontsize=7,
                ha="center",
                va="center",
                color="white" if w != "B" else INK,
            )
    c.text(3.2, 2.72, "Loss is measured in L1-L3, where the author's explanation", 7.4, MUTED)
    c.text(3.2, 2.86, "is given. Machine abduction is measured where it is not.", 7.4, MUTED)
    return c.fig


# --- figure 2: data flow -----------------------------------------------------
def data_flow(n: dict):
    """`n` holds the counts that appear in the boxes."""
    c = Canvas(6.3, 6.35)
    c.lane(0, 0, 6.3, 1.32, "1  Corpus")
    api = c.box(0.12, 0.44, 1.0, 0.62, "arXiv API", "public, no key", "plain")
    harvest = c.box(1.5, 0.44, 1.18, 0.62, "Harvest and filter", "length, language, type")
    candidates = c.box(3.06, 0.28, 1.5, 0.42, "Candidates", f"{n['candidates_passed']:,} abstracts", "store")
    reference = c.box(3.06, 0.8, 1.5, 0.42, "Earlier literature", f"{n['reference']:,} abstracts", "store")
    screen = c.box(4.98, 0.28, 1.2, 0.42, "Screening", "puzzle + explanation", "model")
    c.link(api, harvest)
    c.link(harvest, candidates)
    c.link(harvest, reference)
    c.link(candidates, screen)

    c.lane(0, 1.44, 6.3, 1.5, "2  Items")
    ledger = c.box(4.98, 1.86, 1.2, 0.62, "Claim ledger", "claims, passages, roles", "model")
    items = c.box(3.06, 1.76, 1.5, 0.52, f"{n['items']} papers", f"{n['claims']:,} claims", "store")
    weights = c.box(1.5, 2.34, 1.18, 0.5, "Novelty weights", "local embeddings")
    setups = c.box(1.5, 1.72, 1.18, 0.5, "Puzzle set-ups", f"{n['setups']} usable,\nleak check", "model")
    coder = c.box(0.12, 1.72, 1.0, 0.5, "Second coder", "roles, blind", "model")
    c.link(screen, ledger, "bottom", "top")
    c.link(ledger, items, "left", "right")
    c.link(items, setups, "left", "right", shift_a=-0.05)
    c.path([(3.6, 2.28), (3.6, 2.59), weights.side("right")])
    c.path([(3.2, 1.22), (3.2, 1.5), (2.86, 1.5), (2.86, 2.47), (2.68, 2.47)], dashed=True)
    c.path([(3.4, 1.76), (3.4, 1.6), (0.62, 1.6), (0.62, 1.72)], dashed=True)
    _ = coder

    c.lane(0, 3.06, 6.3, 1.34, "3  Two tracks")
    a = c.box(
        0.12,
        3.38,
        2.86,
        0.84,
        "Track A: co-authoring",
        "polish, rewrite, guarded rewrite, condense, draft from notes; five rounds of rewriting; three models",
        "model",
    )
    b = c.box(
        3.32,
        3.38,
        2.86,
        0.84,
        "Track B: abduction",
        "write five explanations, choose among four, choose blind, finish an abstract without its explanation",
        "model",
    )
    c.path([(2.09, 2.84), (2.09, 3.38)])
    c.path([(1.5, 1.97), (1.31, 1.97), (1.31, 2.97), (4.4, 2.97), (4.4, 3.38)], dashed=True)

    c.lane(0, 4.52, 6.3, 0.98, "4  Measurement")
    controls = c.box(0.12, 4.8, 1.2, 0.56, "Controls", "known verdicts", "store")
    judge = c.box(1.66, 4.8, 1.32, 0.56, "Judge", "claim by claim, blind", "model")
    match = c.box(3.32, 4.8, 1.32, 0.56, "Matching", "same, partial, different", "model")
    verdicts = c.box(4.98, 4.8, 1.2, 0.56, "Verdicts", f"{n['verdicts']:,} rows", "store")
    c.link(controls, judge)
    c.path([(2.32, 4.22), (2.32, 4.8)])
    c.path([(3.98, 4.22), (3.98, 4.8)])
    c.link(match, verdicts)
    c.path([(2.6, 5.36), (2.6, 5.45), (5.4, 5.45), (5.4, 5.36)])
    _ = a, b, judge

    c.lane(0, 5.62, 6.3, 0.73, "5  Analysis")
    stats = c.box(1.66, 5.74, 1.9, 0.48, "Bootstrap, GEE, hazard", "unit of analysis: the paper")
    out = c.box(4.0, 5.74, 2.18, 0.48, "summary.json", "every number in this paper", "store")
    c.path([(5.8, 5.36), (5.8, 5.53), (2.61, 5.53), (2.61, 5.74)])
    c.link(stats, out)
    return c.fig


# --- figure 3: user flow -----------------------------------------------------
def user_flow():
    c = Canvas(6.3, 5.0)
    c.lane(0, 0, 6.3, 2.42, "a  Testing a model")
    start = c.box(0.12, 0.42, 1.14, 0.56, "Install", "key and spending cap in a local file", "plain", 7.8)
    choose = c.box(1.56, 0.42, 1.14, 0.56, "Name the models", "one YAML file", "plain", 7.8)
    pilot = c.box(3.0, 0.42, 1.14, 0.56, "Pilot", "12 papers, measures cost", size=7.8)
    money = c.diamond(4.5, 0.3, 1.62, 0.8, "Forecast under the cap?")
    controls = c.box(4.74, 1.62, 1.14, 0.56, "Controls", "candidate judges", size=7.8)
    good = c.diamond(2.76, 1.5, 1.62, 0.8, "Judge passes four thresholds?")
    main = c.box(1.32, 1.62, 1.14, 0.56, "Main run", "cached, resumable", size=7.8)
    report = c.box(0.12, 1.62, 0.9, 0.56, "Report", "tables, figures", "store", 7.8)
    c.link(start, choose)
    c.link(choose, pilot)
    c.link(pilot, money)
    c.link(money, controls, "bottom", "top", "yes", offset=(0.16, 0))
    c.path([money.side("top"), (5.31, 0.2), (2.13, 0.2), (2.13, 0.42)], "no: fewer papers or models", 1, offset=(0, 0))
    c.link(controls, good, "left", "right")
    c.link(good, main, "left", "right", "yes", offset=(0, -0.09))
    c.path([good.side("bottom"), (3.57, 2.36), (5.31, 2.36), (5.31, 2.18)], "no: next judge", 1, offset=(0, 0))
    c.link(main, report, "left", "right")

    c.lane(0, 2.56, 6.3, 2.44, "b  Protecting a draft")
    draft = c.box(0.12, 2.98, 1.14, 0.56, "Draft", "written by the author", "plain", 7.8)
    ledger = c.box(1.56, 2.98, 1.14, 0.56, "Claim ledger", "extracted, author corrects it", "model", 7.8)
    mark = c.box(3.0, 2.98, 1.14, 0.56, "Mark claims", "what must not change", "plain", 7.8)
    write = c.box(4.74, 2.98, 1.14, 0.56, "Co-write", "ledger goes into the request", "model", 7.8)
    check = c.box(4.74, 4.18, 1.14, 0.56, "Check", "verdict for every claim", "model", 7.8)
    ok = c.diamond(2.76, 4.06, 1.62, 0.8, "All marked claims kept?")
    done = c.box(0.12, 4.18, 1.4, 0.56, "Final text", "with a record of what the model changed", "store", 7.8)
    c.link(draft, ledger)
    c.link(ledger, mark)
    c.link(mark, write)
    c.link(write, check, "bottom", "top")
    c.link(check, ok, "left", "right")
    c.link(ok, done, "left", "right", "yes", offset=(0, -0.09))
    c.path([ok.side("top"), (3.57, 3.8), (5.0, 3.8), (5.0, 3.54)], "no: restore the claim", 1, offset=(-0.1, 0))
    return c.fig


# --- all figures of the paper ------------------------------------------------
def draw_all(cfg: dict, split: str = "main", log=print) -> None:
    from . import report

    plt.switch_backend("Agg")
    summary = json.loads((RESULTS / split / "summary.json").read_text(encoding="utf-8"))
    years = pd.DataFrame(summary["markers"]["years"])
    drawings = {
        "fig1_concept": concept,
        "fig2_data_flow": lambda: data_flow(report.counts(split)),
        "fig3_user_flow": user_flow,
        "fig4_verdicts": lambda: figures.verdict_shares(summary),
        "fig5_effects": lambda: figures.effects(summary),
        "fig6_roles_novelty": lambda: figures.roles_and_novelty(summary),
        "fig7_damage": lambda: figures.damage(summary),
        "fig8_chain": lambda: figures.chain_curves(summary),
        "fig9_abduction": lambda: figures.abduction_gap(summary),
        "fig10_marker_years": lambda: figures.marker_years(years),
    }
    for name, draw in drawings.items():
        figures.save(draw(), name)
        log(f"figure {name}")
