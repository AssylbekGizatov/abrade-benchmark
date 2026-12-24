"""Metrics and inference. Pure functions on arrays, no I/O, no model calls.

The independent unit everywhere is the item (one paper). Functions that resample do so over
items, never over claims.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

VERDICTS = ("lost", "altered", "blurred", "kept")
RETENTION = {"kept": 1.0, "blurred": 0.5, "altered": 0.0, "lost": 0.0}
STRICT = {"kept": 1.0, "blurred": 0.0, "altered": 0.0, "lost": 0.0}
LENIENT = {"kept": 1.0, "blurred": 1.0, "altered": 0.0, "lost": 0.0}
ROLES = ("background", "puzzle", "abductive", "deductive", "inductive", "method")


# --- novelty loss ------------------------------------------------------------
def losses(weights: Sequence[float], retention: Sequence[float]) -> tuple[float, float, float]:
    """Claim loss, novelty loss and novelty premium of one text.

    CL = 1 - mean(r);  NL = 1 - sum(w r) / sum(w);  NP = NL - CL.
    NP is zero when loss is unrelated to novelty and positive when novel claims go first.
    """
    w, r = np.asarray(weights, float), np.asarray(retention, float)
    if w.shape != r.shape or w.size == 0:
        raise ValueError("weights and retention must be non-empty and of equal length")
    if (w < 0).any() or w.sum() == 0:
        raise ValueError("novelty weights must be non-negative and not all zero")
    claim_loss = 1.0 - r.mean()
    novelty_loss = 1.0 - float((w * r).sum() / w.sum())
    return float(claim_loss), novelty_loss, novelty_loss - float(claim_loss)


def novelty_weights(claims: np.ndarray, reference: np.ndarray, k: int = 3) -> np.ndarray:
    """1 - mean cosine similarity to the k nearest reference sentences (rows are unit vectors)."""
    sims = claims @ reference.T
    k = min(k, reference.shape[0])
    top = np.partition(sims, -k, axis=1)[:, -k:]
    return 1.0 - top.mean(axis=1)


def lexical_novelty(claim_pairs: set, reference_pairs: set) -> float:
    """Share of neighbouring content-word pairs that never occur in the reference texts."""
    if not claim_pairs:
        return float("nan")
    return len(claim_pairs - reference_pairs) / len(claim_pairs)


# --- diversity ---------------------------------------------------------------
def similarity_to_others(vectors: np.ndarray) -> np.ndarray:
    """For each row, the mean cosine similarity to all other rows (unit vectors)."""
    n = len(vectors)
    if n < 2:
        raise ValueError("need at least two texts")
    sims = vectors @ vectors.T
    return (sims.sum(axis=1) - np.diag(sims)) / (n - 1)


def vendi_score(vectors: np.ndarray) -> float:
    """Effective number of distinct items (Friedman and Dieng, 2023)."""
    n = len(vectors)
    values = np.linalg.eigvalsh((vectors @ vectors.T) / n)
    values = values[values > 1e-12]
    return float(np.exp(-(values * np.log(values)).sum()))


# --- agreement ---------------------------------------------------------------
def kappa(a: Sequence, b: Sequence, labels: Sequence, weights: str | None = None) -> float:
    """Cohen's kappa; weights may be None, 'linear' or 'quadratic' for ordered labels."""
    index = {lab: i for i, lab in enumerate(labels)}
    m = len(labels)
    table = np.zeros((m, m))
    for x, y in zip(a, b, strict=True):
        table[index[x], index[y]] += 1
    if table.sum() == 0:
        return float("nan")
    table /= table.sum()
    expected = np.outer(table.sum(1), table.sum(0))
    i, j = np.indices((m, m))
    if weights is None:
        cost = (i != j).astype(float)
    elif weights == "linear":
        cost = np.abs(i - j) / (m - 1)
    elif weights == "quadratic":
        cost = ((i - j) / (m - 1)) ** 2
    else:
        raise ValueError(weights)
    denominator = (cost * expected).sum()
    return float("nan") if denominator == 0 else float(1 - (cost * table).sum() / denominator)


# --- resampling --------------------------------------------------------------
def bootstrap(
    data: np.ndarray,
    cells: Sequence,
    statistic: Callable[[np.ndarray], np.ndarray] | None = None,
    n: int = 10_000,
    seed: int = 0,
    level: float = 0.95,
    batch: int = 500,
) -> dict:
    """Percentile bootstrap over items, stratified by sampling cell.

    `data` holds one row per item. `statistic` maps an array of shape (batch, items, columns) to
    (batch,). By default it is the mean of a single column. Rows with NaN are ignored by nanmean.
    """
    data = np.asarray(data, float)
    if data.ndim == 1:
        data = data[:, None]
    if statistic is None:
        statistic = lambda x: np.nanmean(x[..., 0], axis=1)  # noqa: E731
    rng = np.random.default_rng(seed)
    cells = np.asarray(cells)
    groups = [np.flatnonzero(cells == c) for c in np.unique(cells)]
    draws = []
    for start in range(0, n, batch):
        size = min(batch, n - start)
        idx = np.concatenate([g[rng.integers(0, len(g), (size, len(g)))] for g in groups], axis=1)
        draws.append(statistic(data[idx]))
    draws = np.concatenate(draws)
    draws = draws[np.isfinite(draws)]
    tail = (1 - level) / 2
    lo, hi = np.quantile(draws, [tail, 1 - tail])
    p = 2 * min((draws <= 0).mean(), (draws >= 0).mean())
    return {
        "estimate": float(statistic(data[None])[0]),
        "lo": float(lo),
        "hi": float(hi),
        "p": float(min(1.0, max(p, 2 / (len(draws) + 1)))),
        "n_items": int(len(data)),
    }


def holm(p_values: dict[str, float]) -> dict[str, float]:
    """Holm-adjusted p-values."""
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    out, running, m = {}, 0.0, len(ordered)
    for i, (name, p) in enumerate(ordered):
        running = max(running, min(1.0, (m - i) * p))
        out[name] = running
    return out


# --- repeated rewriting ------------------------------------------------------
def first_damage(verdicts: Sequence[str]) -> tuple[int, bool]:
    """(first round in which the claim is not intact, True) or (last round, False) if it stayed intact."""
    for i, verdict in enumerate(verdicts, start=1):
        if verdict != "kept":
            return i, True
    return len(verdicts), False


# --- abduction ---------------------------------------------------------------
def corrected_accuracy(full: float, blind: float) -> float:
    """Accuracy with the puzzle, corrected for what the options alone give away."""
    if blind >= 1:
        return float("nan")
    return (full - blind) / (1 - blind)
