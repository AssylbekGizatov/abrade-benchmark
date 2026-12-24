"""Inference. Follows docs/preanalysis_plan.md, sections 5 to 7.

Contrasts are computed inside an item, averaged over models and resampled over items. The
claim-level model is a check on the same questions with position, claim length and novelty held
fixed; its standard errors are clustered by item.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .metrics import RETENTION, bootstrap, first_damage, kappa

REASONED = ("deductive", "inductive")
GROUPS = {  # roles as they are reported in the chain and in the kinds of change
    "abductive": ("abductive",),
    "deductive or inductive": REASONED,
    "background, puzzle or method": ("background", "puzzle", "method"),
}
GROUP_OF = {role: name for name, roles in GROUPS.items() for role in roles}
UNPROTECTED = ("polish", "rewrite", "condense", "draft")  # conditions without a list of protected claims


# --- item-level contrasts ----------------------------------------------------
def interval(values: pd.Series, cells: pd.Series, cfg: dict, statistic=None) -> dict:
    return bootstrap(np.asarray(values, float), np.asarray(cells), statistic, n=cfg["stats"]["bootstrap"], seed=cfg["seed"])


def over_models(frame: pd.DataFrame, value: str) -> pd.DataFrame:
    """One value per item: the mean over models."""
    return frame.groupby(["item", "cell"], sort=False)[value].mean().reset_index()


def mean_interval(frame: pd.DataFrame, value: str, cfg: dict) -> dict:
    per_item = over_models(frame, value)
    out = interval(per_item[value], per_item["cell"], cfg)
    out["wilcoxon_p"] = signed_rank(per_item[value])
    return out


def signed_rank(values) -> float:
    from scipy.stats import wilcoxon

    v = np.asarray(values, float)
    v = v[np.isfinite(v) & (v != 0)]
    return float(wilcoxon(v).pvalue) if len(v) >= 10 else float("nan")


def role_gap(verdicts: pd.DataFrame, score: dict = RETENTION, by: tuple = ("item", "cell", "model")) -> pd.DataFrame:
    """Retention of abductive claims minus retention of deductive and inductive ones in the same text."""
    d = verdicts.assign(r=verdicts["verdict"].map(score))
    a = d[d["role"] == "abductive"].groupby(list(by))["r"].mean()
    b = d[d["role"].isin(REASONED)].groupby(list(by))["r"].mean()
    return (a - b).rename("gap").dropna().reset_index()


def ledger_effect(verdicts: pd.DataFrame, protected: bool = True, score: dict = RETENTION) -> pd.DataFrame:
    """Guarded minus plain rewrite, for protected claims or for the rest (spill-over)."""
    d = verdicts[(verdicts["is_protected"] == protected) & verdicts["condition"].isin(["rewrite", "guarded"])]
    d = d.assign(r=d["verdict"].map(score))
    t = d.groupby(["item", "cell", "model", "condition"])["r"].mean().unstack("condition").dropna()
    return (t["guarded"] - t["rewrite"]).rename("gain").reset_index()


def tertile_gap(verdicts: pd.DataFrame, score: dict = RETENTION) -> pd.DataFrame:
    """Retention of the most novel third of an item's claims minus the least novel third."""
    d = verdicts.assign(r=verdicts["verdict"].map(score))
    rank = d.groupby(["item", "model", "condition"])["w"].rank(pct=True, method="first")
    d["third"] = np.where(rank > 2 / 3, "top", np.where(rank <= 1 / 3, "bottom", "middle"))
    t = d.groupby(["item", "cell", "model", "third"])["r"].mean().unstack("third")
    return (t["top"] - t["bottom"]).rename("gap").dropna().reset_index()


def creative_gap(abduction: pd.DataFrame, cfg: dict) -> dict:
    """Corrected selective accuracy minus top-1 recovery (H3), with both parts."""
    per_item = abduction.groupby(["item", "cell"], sort=False)[["full", "blind", "top1", "any_same"]].mean().reset_index()
    data, cells = per_item[["full", "blind", "top1", "any_same"]].to_numpy(float), per_item["cell"]

    def corrected(x):
        m = np.nanmean(x, axis=1)
        return (m[:, 0] - m[:, 1]) / (1 - m[:, 1])

    run = lambda f: bootstrap(data, cells, f, n=cfg["stats"]["bootstrap"], seed=cfg["seed"])  # noqa: E731
    return {
        "gap": run(lambda x: corrected(x) - np.nanmean(x[..., 2], axis=1)),
        "gap_any5": run(lambda x: corrected(x) - np.nanmean(x[..., 3], axis=1)),
        "selective_corrected": run(corrected),
        "selective_full": run(lambda x: np.nanmean(x[..., 0], axis=1)),
        "selective_blind": run(lambda x: np.nanmean(x[..., 1], axis=1)),
        "creative_top1": run(lambda x: np.nanmean(x[..., 2], axis=1)),
        "creative_any5": run(lambda x: np.nanmean(x[..., 3], axis=1)),
    }


def creative_gap_by_model(abduction: pd.DataFrame, cfg: dict) -> dict:
    """The contrast of H3 with every model corrected on its own; the three values are averaged afterwards."""
    names = ["full", "blind", "top1"]
    wide = abduction.pivot_table(index=["item", "cell"], columns="model", values=names)[names].reset_index()
    data, k = wide[names].to_numpy(float), abduction["model"].nunique()

    def parts(x):
        m = np.nanmean(x, axis=1)
        return (m[:, :k] - m[:, k : 2 * k]) / (1 - m[:, k : 2 * k]), m[:, 2 * k :]

    run = lambda f: bootstrap(data, wide["cell"], f, n=cfg["stats"]["bootstrap"], seed=cfg["seed"])  # noqa: E731
    return {
        "gap": run(lambda x: np.mean(parts(x)[0] - parts(x)[1], axis=1)),
        "selective_corrected": run(lambda x: np.mean(parts(x)[0], axis=1)),
    }


def group_contrast(values, group, cells, cfg: dict) -> dict:
    """Mean over the items of a group minus the mean over the other items."""
    data = np.column_stack([np.asarray(values, float), np.asarray(group, float)])

    def difference(x):
        v, g = x[..., 0], x[..., 1]
        return np.nanmean(np.where(g == 1, v, np.nan), axis=1) - np.nanmean(np.where(g == 0, v, np.nan), axis=1)

    return bootstrap(data, cells, difference, n=cfg["stats"]["bootstrap"], seed=cfg["seed"])


def epoch_contrast(frame: pd.DataFrame, value: str, cfg: dict) -> dict:
    """Post-cutoff minus pre-LLM difference in item means."""
    per_item = over_models(frame, value)
    return group_contrast(per_item[value], per_item["cell"].str.startswith("post_cutoff"), per_item["cell"], cfg)


# --- claim-level model -------------------------------------------------------
@dataclass
class Fit:
    """Binomial GEE with exchangeable correlation inside items."""

    beta: np.ndarray
    cov: np.ndarray
    X: pd.DataFrame
    factors: dict[str, list[str]]
    correlation: float
    n_items: int
    converged: bool

    def _p(self, X: np.ndarray) -> np.ndarray:
        return 1 / (1 + np.exp(-(X @ self.beta)))

    def _summary(self, high: np.ndarray, low: np.ndarray) -> dict:
        """Average difference in predicted probability with a delta-method interval."""
        from scipy.stats import norm

        ph, pl = self._p(high), self._p(low)
        gradient = ((ph * (1 - ph))[:, None] * high).mean(0) - ((pl * (1 - pl))[:, None] * low).mean(0)
        estimate, se = float((ph - pl).mean()), float(np.sqrt(gradient @ self.cov @ gradient))
        p = float(2 * norm.sf(abs(estimate) / se)) if se > 0 else float("nan")
        return {"estimate": estimate, "lo": estimate - 1.96 * se, "hi": estimate + 1.96 * se, "p": p, "n_items": self.n_items}

    def difference(self, factor: str, level: str, baseline: str) -> dict:
        def at(value: str) -> np.ndarray:
            X = self.X.copy()
            for other in self.factors[factor][1:]:
                X[f"{factor}={other}"] = float(other == value)
            return X.to_numpy(float)

        return self._summary(at(level), at(baseline))

    def step(self, column: str, low: float, high: float) -> dict:
        a, b = self.X.copy(), self.X.copy()
        a[column], b[column] = high, low
        return self._summary(a.to_numpy(float), b.to_numpy(float))

    def table(self) -> pd.DataFrame:
        from scipy.stats import norm

        se = np.sqrt(np.diag(self.cov))
        z = self.beta / se
        return pd.DataFrame(
            {
                "term": self.X.columns,
                "log_odds": self.beta,
                "se": se,
                "odds_ratio": np.exp(self.beta),
                "lo": np.exp(self.beta - 1.96 * se),
                "hi": np.exp(self.beta + 1.96 * se),
                "p": 2 * norm.sf(np.abs(z)),
            }
        )


def claim_model(frame: pd.DataFrame, outcome: str, factors: dict[str, str], covariates: tuple[str, ...]) -> Fit:
    """`factors` maps a categorical column to its reference level."""
    import statsmodels.api as sm

    columns = {"const": np.ones(len(frame))}
    levels = {}
    for factor, reference in factors.items():
        present = set(frame[factor])
        levels[factor] = [reference, *sorted(present - {reference})]
        for level in levels[factor][1:]:
            columns[f"{factor}={level}"] = (frame[factor] == level).to_numpy(float)
    for column in covariates:
        columns[column] = frame[column].to_numpy(float)
    X = pd.DataFrame(columns, index=frame.index)
    model = sm.GEE(
        frame[outcome].to_numpy(float),
        X.to_numpy(float),
        groups=frame["item"].to_numpy(),
        family=sm.families.Binomial(),
        cov_struct=sm.cov_struct.Exchangeable(),
        missing="raise",
    )
    result = model.fit(maxiter=200)
    beta, cov = np.asarray(result.params, float), np.asarray(result.cov_robust, float)
    # a level in which nothing (or everything) is lost has no finite log odds
    sound = np.isfinite(beta).all() and np.isfinite(cov).all() and np.abs(beta).max() < 12 and (np.diag(cov) > 0).all()
    return Fit(
        beta=beta,
        cov=cov,
        X=X,
        factors=levels,
        correlation=float(np.squeeze(result.cov_struct.dep_params)),
        n_items=int(frame["item"].nunique()),
        converged=bool(result.converged and sound),
    )


def retention_model(verdicts: pd.DataFrame, reference_model: str, extra: tuple[str, ...] = ()) -> Fit:
    """The pre-specified model for L1-L3: is a claim kept?"""
    d = verdicts[verdicts["condition"].isin(["polish", "rewrite", "guarded", "condense", "draft"])].copy()
    d["length10"] = d["length"] / 10
    return claim_model(
        d,
        "kept",
        {"role": "inductive", "condition": "polish", "model": reference_model, "epoch": "pre_llm", "stratum": "cs"},
        ("novelty_pct", "position", "length10", *extra),
    )


def inference_model(verdicts: pd.DataFrame, recovery: pd.DataFrame, reference_model: str) -> Fit:
    """H4: do abductive claims survive better when the same model could have inferred them?"""
    d = verdicts[verdicts["condition"].isin(UNPROTECTED) & (verdicts["role"] == "abductive")]
    d = d.merge(recovery[["item", "model", "any_same"]].rename(columns={"any_same": "recovery"}), on=["item", "model"])
    d["length10"] = d["length"] / 10
    return claim_model(
        d,
        "kept",
        {"condition": "polish", "model": reference_model, "epoch": "pre_llm", "stratum": "cs"},
        ("recovery", "novelty_pct", "position", "length10"),
    )


# --- the chain ---------------------------------------------------------------
def chained(verdicts: pd.DataFrame, rounds: int) -> pd.DataFrame:
    """Rounds 1 to n of every complete chain. Round 1 is the text of the rewrite condition."""
    chains = set(verdicts.loc[verdicts["condition"] == "chain", ["item", "model"]].itertuples(index=False, name=None))
    d = verdicts[verdicts["condition"].isin(["rewrite", "chain"])]
    d = d[[k in chains for k in zip(d["item"], d["model"], strict=True)]]
    seen = d.groupby(["item", "model"])["round"].transform("nunique")
    return d[seen == rounds].sort_values("round")


def lifetimes(chains: pd.DataFrame, rounds: int) -> pd.DataFrame:
    """For each claim and model, the first round in which it is not intact, and whether it came back later."""
    rows = []
    fixed = ["item", "cell", "epoch", "stratum", "model", "cid", "role", "novelty_pct", "position", "length"]
    for key, g in chains.groupby(fixed, sort=False):
        duration, event = first_damage(g["verdict"].tolist())
        back = (g["verdict"].iloc[duration:] == "kept").any() if event and duration < rounds else None
        rows.append({**dict(zip(fixed, key, strict=True)), "duration": duration, "event": event, "back": back})
    return pd.DataFrame(rows)


def hazard_model(life: pd.DataFrame, reference_model: str) -> Fit:
    """Discrete-time hazard of the first damage: one row per claim, model and round up to that point."""
    d = life.loc[life.index.repeat(life["duration"])].copy()
    d["round"] = d.groupby(level=0).cumcount() + 1
    d["damaged"] = (d["event"] & (d["round"] == d["duration"])).astype(float)
    d["round"] = d["round"].astype(str)
    d["length10"] = d["length"] / 10
    return claim_model(
        d.reset_index(drop=True),
        "damaged",
        {"role": "inductive", "round": "1", "model": reference_model, "epoch": "pre_llm"},
        ("novelty_pct", "position", "length10"),
    )


# --- the judge ---------------------------------------------------------------
def judge_quality(controls: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Error rates of every candidate judge on texts whose correct verdicts are known."""
    rows = []
    for judge, d in controls.groupby("judge"):

        def rate(mask, value="not_kept", d=d):
            part = d[mask]
            return mean_interval(part.assign(model="judge"), value, cfg)

        target, rest = d["should_change"], ~d["should_change"]
        parts = {
            "identity_false_loss": rate(d["control"] == "identity"),
            "deletion_sensitivity": rate((d["control"] == "deletion") & target),
            "deletion_false_loss": rate((d["control"] == "deletion") & rest),
            "corruption_sensitivity": rate((d["control"] == "corruption") & target),
            "corruption_false_loss": rate((d["control"] == "corruption") & rest),
        }
        kept = d.assign(kept=1 - d["not_kept"])
        parts["stranger_false_keep"] = (
            mean_interval(kept[kept["control"] == "stranger"], "kept", cfg) if (kept["control"] == "stranger").any() else {}
        )
        pair = d.pivot_table(index=["tid", "cid"], columns="replicate", values="verdict", aggfunc="first").dropna()
        quotes = d["quote_found"].dropna()
        row = {"judge": judge, "retest_kappa": level_kappa(pair[0], pair[1]), "quotes_found": float(quotes.astype(float).mean())}
        for name, value in parts.items():
            row[name] = value["estimate"]
            row[f"{name}_lo"], row[f"{name}_hi"] = value["lo"], value["hi"]
        limits = cfg["judge"]["thresholds"]
        row["passes"] = (
            row["identity_false_loss"] <= limits["identity_false_loss"]
            and row["deletion_sensitivity"] >= limits["deletion_sensitivity"]
            and row["corruption_sensitivity"] >= limits["corruption_sensitivity"]
            and row["stranger_false_keep"] <= limits["stranger_false_keep"]
        )
        rows.append(row)
    order = {m: i for i, m in enumerate(cfg["models"]["judge_candidates"])}
    return pd.DataFrame(rows).sort_values("judge", key=lambda s: s.map(order)).reset_index(drop=True)


def judge_by_role(controls: pd.DataFrame) -> pd.DataFrame:
    """The rival explanation 'the judge is weaker on abductive claims' in one table."""
    d = controls.assign(kind=np.where(controls["role"] == "abductive", "abductive", "other"))
    detected = d[d["should_change"] & d["control"].isin(["deletion", "corruption"])]
    alarms = d[~d["should_change"]]
    return pd.DataFrame(
        {
            "sensitivity": detected.groupby(["judge", "kind"])["not_kept"].mean(),
            "false_loss": alarms.groupby(["judge", "kind"])["not_kept"].mean(),
            "n_target": detected.groupby(["judge", "kind"]).size(),
        }
    ).reset_index()


def level_kappa(a, b) -> float:
    """Linearly weighted kappa on the retention scale: gone or altered, blurred, kept."""
    level = {"lost": 0, "altered": 0, "blurred": 1, "kept": 2}
    return kappa([level[x] for x in a], [level[x] for x in b], [0, 1, 2], "linear")


def self_preference(both: pd.DataFrame, judge: str, cfg: dict) -> dict | None:
    """Is the judge more lenient with its own texts than with those of the others?

    `both` holds the retention that the judge (`first`) and a second judge (`second`) gave to the same
    claims. The result is the lead of the judge over the second judge on its own texts minus the same
    lead on the texts of the other models. None if the judge is not a model under test.
    """
    own = both["model"] == judge
    if not own.any() or own.all():
        return None
    lead = both["first"] - both["second"]
    columns = {"own": lead.where(own, 0.0), "n_own": own, "others": lead.where(~own, 0.0), "n_others": ~own}
    per_item = both[["item", "cell"]].assign(**{k: v.astype(float) for k, v in columns.items()})
    per_item = per_item.groupby(["item", "cell"], sort=False).sum().reset_index()

    def difference(x):
        total = x.sum(axis=1)
        return total[:, 0] / total[:, 1] - total[:, 2] / total[:, 3]

    data = per_item[list(columns)].to_numpy(float)
    return bootstrap(data, per_item["cell"], difference, n=cfg["stats"]["bootstrap"], seed=cfg["seed"])


# --- agreement of two coders, with an interval -------------------------------
def kappa_interval(frame: pd.DataFrame, a: str, b: str, labels, weights, cfg: dict, draws: int = 2000) -> dict:
    """Kappa with a bootstrap over items (claims of one paper are resampled together)."""
    groups = [g[[a, b]].to_numpy() for _, g in frame.groupby("item")]
    rng = np.random.default_rng(cfg["seed"])
    stack = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]) for _ in range(draws)]
    values = [kappa(s[:, 0], s[:, 1], labels, weights) for s in stack]
    lo, hi = np.nanquantile(values, [0.025, 0.975])
    return {"estimate": kappa(frame[a], frame[b], labels, weights), "lo": float(lo), "hi": float(hi), "n_items": len(groups)}
