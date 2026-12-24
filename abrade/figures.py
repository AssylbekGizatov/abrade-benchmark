"""Result figures. Each function takes the summary written by analysis.py and returns a figure.

Colour is assigned by what a thing is and never changes between figures: abductive claims are
orange, deductive and inductive claims blue, everything else grey. Verdicts run from blue (the
claim is still there) to red (it is gone). Models are told apart by rows and labels, not colour.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import HOME

FIGURES = HOME / "figures"
INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, GREY = "#257de0", "#f47230", "#8c8c8c"
BLUE_LIGHT, BLUE_DARK = "#84b9f3", "#1757ac"
VERDICT = {"kept": "#257de0", "blurred": "#9dc8f7", "altered": "#f5a3a3", "lost": "#ec4647"}
ROLE = {"abductive": ORANGE, "deductive": BLUE, "inductive": BLUE, "background": GREY, "puzzle": GREY, "method": GREY}
CONDITION = {
    "polish": "L1 polish",
    "rewrite": "L2 rewrite",
    "guarded": "L2g guarded rewrite",
    "condense": "L2c condense to half",
    "draft": "L3 draft from notes",
}
SHADE = {"polish": BLUE_LIGHT, "rewrite": BLUE, "condense": BLUE_DARK, "draft": GREY}
MODEL = {"claude-opus-5-5": "Opus 5.5", "claude-sonnet-5-6": "Sonnet 5.6", "claude-haiku-5-5": "Haiku 5.5"}
WIDTH = 6.3  # inches between A4 margins

mpl.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
        "font.size": 8.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 0.8,
        "axes.labelcolor": MUTED,
        "axes.titlesize": 9.5,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlecolor": INK,
        "axes.titlepad": 8,
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "axes.grid": False,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "legend.frameon": False,
        "legend.fontsize": 8.5,
        "figure.dpi": 110,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.06,
        "svg.fonttype": "none",
        "lines.solid_capstyle": "round",
    }
)


def label(model: str) -> str:
    return MODEL.get(model, model)


def save(fig, name: str, folder: Path = FIGURES) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / f"{name}.svg", metadata={"Date": None})
    path = folder / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path


def _grid(ax, axis="x"):
    ax.grid(True, axis=axis)
    ax.set_axisbelow(True)


def _percent(ax, axis="x"):
    (ax.xaxis if axis == "x" else ax.yaxis).set_major_formatter(mpl.ticker.PercentFormatter(1, decimals=0))


def _dot(ax, x, y, lo, hi, color, size=6.5, zorder=3):
    ax.plot([lo, hi], [y, y], color=color, lw=2, zorder=zorder)
    ax.plot([x], [y], "o", ms=size + 2, color="white", zorder=zorder + 1)
    ax.plot([x], [y], "o", ms=size, color=color, zorder=zorder + 2)


def spread(values: dict[str, float], gap: float) -> dict[str, float]:
    """Positions for end labels: as close to the values as possible, at least `gap` apart."""
    names = sorted(values, key=values.get)
    place = np.array([values[n] for n in names], float)
    for _ in range(200):
        moved = False
        for i in range(len(place) - 1):
            lack = gap - (place[i + 1] - place[i])
            if lack > 1e-9:
                place[i], place[i + 1], moved = place[i] - lack / 2, place[i + 1] + lack / 2, True
        if not moved:
            break
    return dict(zip(names, map(float, place), strict=True))


def verdict_shares(summary: dict):
    """What happened to the claims, by condition and model."""
    d = pd.DataFrame(summary["verdict_shares"])
    order = [c for c in CONDITION if c in set(d["condition"])]
    models = [m for m in MODEL if m in set(d["model"])] or sorted(set(d["model"]))
    fig, ax = plt.subplots(figsize=(WIDTH, 0.27 * len(order) * (len(models) + 1.2) + 0.7))
    y, ticks, names = 0.0, [], []
    for condition in order:
        ax.text(
            -0.01, y - 0.85, CONDITION[condition], ha="right", va="center", fontweight="bold", transform=ax.get_yaxis_transform()
        )
        for model in models:
            row, left = d[(d["condition"] == condition) & (d["model"] == model)].iloc[0], 0.0
            for verdict, color in VERDICT.items():
                share = float(row.get(verdict, 0) or 0)
                ax.barh(y, share, left=left, height=0.72, color=color, edgecolor="white", linewidth=1.2)
                if share >= 0.06:
                    ax.text(
                        left + 0.008,
                        y,
                        f"{share:.0%}",
                        va="center",
                        ha="left",
                        fontsize=7.5,
                        color="white" if verdict in ("kept", "lost") else INK,
                    )
                left += share
            ticks.append(y)
            names.append(label(model))
            y += 1
        y += 1.2
    ax.set_yticks(ticks, names)
    ax.set_ylim(y - 1.6, -1.5)
    ax.set_xlim(0, 1)
    _percent(ax)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Share of claims")
    handles = [mpl.patches.Patch(color=c, label=v) for v, c in VERDICT.items()]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0, 1.0), ncols=4, handlelength=1, columnspacing=1.4)
    return fig


def roles_and_novelty(summary: dict):
    """Left: retention by inferential role in both rewrites. Right: share of claims kept against their novelty."""
    fig = plt.figure(figsize=(WIDTH, 2.75))
    left = fig.add_gridspec(1, 2, left=0.0, right=0.6, wspace=0.1)
    a, b = left.subplots(sharey=True)
    c = fig.add_gridspec(1, 1, left=0.71, right=1.0).subplots()
    table = pd.DataFrame(summary["roles"])
    for ax, condition, title in ((a, "rewrite", "a  Retention, L2 rewrite"), (b, "condense", "b  Retention, L2c condense")):
        d = table[table["condition"] == condition].set_index("role")
        order = [r for r in ("abductive", "deductive", "inductive", "puzzle", "background", "method") if r in d.index]
        for i, role in enumerate(order):
            r = d.loc[role]
            _dot(ax, r["estimate"], i, r["lo"], r["hi"], ROLE[role])
        ax.set_yticks(range(len(order)), [f"{r}  (n = {int(d.loc[r, 'claims']):,})" for r in order])
        ax.set_ylim(len(order) - 0.4, -0.6)
        ax.set_xlabel("Mean retention, 95% interval")
        ax.set_title(title, fontsize=8.5)
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(4))
        _grid(ax)
    curve = pd.DataFrame(summary["novelty_curve"])
    ends = {}
    for name, color in SHADE.items():
        g = curve[curve["condition"] == name].sort_values("novelty")
        if g.empty:
            continue
        low, high = g["mean"] - 1.96 * g["sem"], (g["mean"] + 1.96 * g["sem"]).clip(upper=1)
        c.fill_between(g["novelty"], low, high, color=color, alpha=0.12, lw=0)
        c.plot(g["novelty"], g["mean"], color=color, lw=2)
        ends[name] = (float(g["novelty"].iloc[-1]), float(g["mean"].iloc[-1]), color)
    bottom, top = c.get_ylim()
    place = spread({n: e[1] for n, e in ends.items()}, 0.075 * (top - bottom))
    for name, (x, y, color) in ends.items():
        c.plot([x + 0.015, 1.05], [y, place[name]], color=color, lw=0.9, clip_on=False)
        c.text(1.07, place[name], CONDITION[name].split(" from")[0].split(" to")[0], va="center", fontsize=8)
    c.set_ylim(bottom, top)
    c.set_xlim(0, 1)
    c.set_xticks([0, 0.5, 1], ["least\nnovel", "median", "most\nnovel"])
    _percent(c, "y")
    c.set_title("c  Claims kept, by novelty", fontsize=8.5)
    _grid(c, "y")
    return fig


def damage(summary: dict):
    """How the claims that did not stay intact were changed, by role, with room for every claim and without it."""
    d = pd.DataFrame(summary["changes"]["by_group"])
    other = [c for c in ("scope", "quantity", "weaker", "detail", "none") if c in d]
    d["other"] = d[other].sum(axis=1)
    parts = {
        "stronger": (BLUE_DARK, "stated with more force"),
        "mechanism": (BLUE, "mechanism gone or vaguer"),
        "other": ("#c9d6e4", "another change"),
        "lost": (VERDICT["lost"], "lost altogether"),
    }
    groups = ["abductive", "deductive or inductive", "background, puzzle or method"]
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 1.55), sharey=True, gridspec_kw={"wspace": 0.12})
    for ax, condition, title in zip(axes, ("rewrite", "condense"), ("a  L2 rewrite", "b  L2c condense to half"), strict=True):
        t = d[d["condition"] == condition].set_index("group")
        total = float((1 - t["kept"]).max())
        for i, group in enumerate(groups):
            left = 0.0
            for part, (color, _) in parts.items():
                share = float(t.loc[group, part])
                ax.barh(i, share, left=left, height=0.62, color=color, edgecolor="white", linewidth=1.2)
                if share > 0.085 * total:
                    dark = part in ("stronger", "mechanism", "lost")
                    ax.text(
                        left + share / 2,
                        i,
                        f"{100 * share:.1f}",
                        ha="center",
                        va="center",
                        fontsize=7.5,
                        color="white" if dark else INK,
                    )
                left += share
        ax.set_xlim(0, total * 1.04)
        ax.set_ylim(len(groups) - 0.45, -0.55)
        ax.set_yticks(range(len(groups)), groups)
        ax.set_title(title, fontsize=8.5)
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(4))
        _percent(ax)
        ax.set_xlabel("Share of claims")
    handles = [mpl.patches.Patch(color=c, label=t) for c, t in parts.values()]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.11, 0.99), ncols=4, handlelength=1, columnspacing=1.2)
    return fig


def chain_curves(summary: dict):
    """Claims that are intact in the text after each round of rewriting."""
    curves = {k: pd.DataFrame(v) for k, v in summary["chain"]["curves"].items() if k != "all"}
    fig, ax = plt.subplots(figsize=(WIDTH * 0.72, 2.7))
    colors = {"abductive": ORANGE, "deductive or inductive": BLUE, "background, puzzle or method": GREY}
    low = min(float(d["lo"].min()) for d in curves.values())
    bottom = max(0.0, np.floor(low * 10) / 10)
    place = spread({n: float(d["estimate"].iloc[-1]) for n, d in curves.items()}, 0.075 * (1 - bottom))
    for name, d in curves.items():
        x, y = d["round"].to_numpy(float), d["estimate"].to_numpy(float)
        ax.fill_between(x, d["lo"], d["hi"], color=colors[name], alpha=0.12, lw=0)
        ax.plot(x, y, "-o", ms=5, color=colors[name], lw=2, clip_on=False, zorder=3)
        ax.plot([x[-1] + 0.1, x[-1] + 0.22], [y[-1], place[name]], color=AXIS, lw=0.9, clip_on=False)
        ax.text(x[-1] + 0.27, place[name], f"{name}, {y[-1]:.0%}", va="center")
    rounds = int(max(d["round"].max() for d in curves.values()))
    ax.set_xlim(0, rounds)
    ax.set_xticks(range(rounds + 1))
    ax.set_ylim(bottom, 1.0)
    _percent(ax, "y")
    ax.set_xlabel("Rounds of rewriting")
    ax.set_ylabel("Claims intact")
    _grid(ax, "y")
    return fig


def abduction_gap(summary: dict):
    """Choosing the authors' explanation against writing it, by model and by epoch."""
    a = summary["abduction"]
    rows = [(label(m), v) for m, v in a["by_model"].items()] + [None]
    rows += [
        ({"pre_llm": "Papers of 2018-2019", "post_cutoff": "Papers of Nov-Dec 2026"}[e], v) for e, v in a["by_epoch"].items()
    ]
    parts = (
        ("creative_top1", BLUE_LIGHT, "writes it first"),
        ("creative_any5", BLUE, "writes it among five"),
        ("selective_corrected", BLUE_DARK, "chooses it among four, corrected for guessing"),
    )
    fig, ax = plt.subplots(figsize=(WIDTH * 0.95, 3.3))
    ticks, names, y = [], [], 0
    for row in rows:
        if row is None:
            y += 0.5
            continue
        name, v = row
        for shift, (part, color, _) in zip((-0.24, 0, 0.24), parts, strict=True):  # intervals overlap, so one line each
            _dot(ax, v[part]["estimate"], y + shift, v[part]["lo"], v[part]["hi"], color, size=6)
        ticks.append(y)
        names.append(name)
        y += 1
    ax.set_yticks(ticks, names)
    ax.set_ylim(y - 0.45, -0.55)
    ax.set_xlim(0, 1)
    _percent(ax)
    ax.set_xlabel("Share of papers, 95% interval")
    ax.spines["left"].set_visible(False)
    _grid(ax)
    handles = [mpl.lines.Line2D([], [], marker="o", ls="", ms=7, color=c, label=t) for _, c, t in parts]
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncols=3, handletextpad=0.3, columnspacing=1.2)
    return fig


def effects(summary: dict):
    """The contrasts on novelty, explanations and the claim list, pooled and by model."""
    c, by_model = summary["confirmatory"], summary["secondary"]["by_model"]
    both = (("a", "rewrite", -0.16), ("b", "condense", 0.16))
    panels = [
        ("a  Novelty premium", [(f"H1{part}", SHADE[name], shift) for part, name, shift in both]),
        ("b  Abductive gap", [(f"H2{part}", SHADE[name], shift) for part, name, shift in both]),
        ("c  Gain from the list", [("H5", SHADE["rewrite"], 0.0)]),
    ]
    rows = [("All models", c)] + [(label(m), v) for m, v in by_model.items()]
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 2.15), sharey=True, gridspec_kw={"wspace": 0.16})
    for ax, (title, series) in zip(axes, panels, strict=True):
        for i, (_, values) in enumerate(rows):
            for key, color, shift in series:
                r = values[key]
                _dot(ax, r["estimate"], i + shift, r["lo"], r["hi"], color, size=6.5 if i == 0 else 5)
        ax.axvline(0, color=MUTED, lw=1, zorder=1)
        ax.set_title(title, fontsize=8.5)
        ax.set_yticks(range(len(rows)), [r[0] for r in rows])
        ax.set_ylim(len(rows) - 0.4, -0.6)
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(4))
        _grid(ax)
    axes[1].set_xlabel("Difference, 95% interval")
    handles = [mpl.lines.Line2D([], [], marker="o", ls="", ms=6.5, color=SHADE[n], label=CONDITION[n]) for _, n, _ in both]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.11, 0.98), ncols=2, handletextpad=0.3, columnspacing=1.4)
    return fig


def marker_years(table: pd.DataFrame, event: tuple[float, str] = (2022.92, "ChatGPT released")):
    """Marker words per 1,000 words in random samples of arXiv abstracts."""
    fig, ax = plt.subplots(figsize=(WIDTH * 0.85, 2.5))
    t = table.sort_values("year")
    ax.fill_between(t["year"], t["lo"], t["hi"], color=BLUE, alpha=0.12, lw=0)
    ax.plot(t["year"], t["rate"], color=BLUE, lw=2)
    last = t.iloc[-1]
    ax.plot(last["year"], last["rate"], "o", ms=6.5, color=BLUE)
    ax.annotate(f"{last['rate']:.1f}", (last["year"], last["rate"]), xytext=(7, 0), textcoords="offset points", va="center")
    ax.axvline(event[0], color=MUTED, lw=1.2, dashes=(6, 4))
    ax.annotate(
        event[1],
        (event[0], ax.get_ylim()[1]),
        xytext=(-5, -2),
        textcoords="offset points",
        ha="right",
        va="top",
        color=MUTED,
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5},  # the text must not sit on a grid line
    )
    ax.set_ylim(0, None)
    ax.set_xlim(t["year"].min(), t["year"].max() + 0.4)
    ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(integer=True, nbins=9))
    ax.set_ylabel("Marker words per 1,000")
    _grid(ax, "y")
    return fig
