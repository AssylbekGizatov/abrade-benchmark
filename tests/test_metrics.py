import numpy as np
import pandas as pd
import pytest

from abrade import report
from abrade.metrics import (
    bootstrap,
    corrected_accuracy,
    first_damage,
    holm,
    kappa,
    lexical_novelty,
    losses,
    novelty_weights,
    similarity_to_others,
    vendi_score,
)
from abrade.stats import self_preference


def unit(x):
    x = np.asarray(x, float)
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def test_nothing_lost():
    assert losses([0.1, 0.4, 0.2], [1, 1, 1]) == (0.0, 0.0, 0.0)


def test_premium_is_positive_when_the_novel_claim_goes():
    cl, nl, premium = losses([0.1, 0.1, 0.4], [1, 1, 0])
    assert cl == pytest.approx(1 / 3)
    assert nl == pytest.approx(0.4 / 0.6)
    assert premium > 0


def test_premium_is_negative_when_the_ordinary_claim_goes():
    assert losses([0.1, 0.4, 0.4], [0, 1, 1])[2] < 0


def test_premium_is_zero_in_expectation_for_random_loss():
    rng = np.random.default_rng(1)
    premium = [losses(rng.uniform(0.05, 0.5, 9), rng.random(9) < 0.7)[2] for _ in range(20_000)]
    assert abs(np.mean(premium)) < 0.002


def test_premium_does_not_depend_on_the_scale_of_weights():
    r = [1, 0, 0.5, 1]
    assert losses([1, 2, 3, 4], r)[2] == pytest.approx(losses([10, 20, 30, 40], r)[2])


def test_losses_rejects_bad_input():
    with pytest.raises(ValueError):
        losses([], [])
    with pytest.raises(ValueError):
        losses([0, 0], [1, 1])


def test_novelty_weight_of_a_copied_sentence_is_zero_with_k1():
    ref = unit([[1, 0, 0], [0, 1, 0], [0.7, 0.7, 0]])
    w = novelty_weights(unit([[1, 0, 0], [0, 0, 1]]), ref, k=1)
    assert w[0] == pytest.approx(0, abs=1e-9)
    assert w[1] == pytest.approx(1)


def test_lexical_novelty():
    assert lexical_novelty({("a", "b"), ("b", "c")}, {("a", "b")}) == 0.5
    assert np.isnan(lexical_novelty(set(), {("a", "b")}))


def test_vendi_score_limits():
    assert vendi_score(np.eye(5)) == pytest.approx(5)
    assert vendi_score(np.tile([[1.0, 0.0]], (5, 1))) == pytest.approx(1)


def test_similarity_to_others():
    assert similarity_to_others(np.eye(3)) == pytest.approx([0, 0, 0])


def test_kappa_known_value():
    # textbook 2x2 table: 20, 5 / 10, 15 -> kappa 0.4
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    assert kappa(a, b, ["y", "n"]) == pytest.approx(0.4)


def test_weighted_kappa_forgives_near_misses():
    a, b = [0, 1, 2, 3, 0, 3], [1, 1, 2, 3, 0, 2]
    assert kappa(a, b, [0, 1, 2, 3], "linear") > kappa(a, b, [0, 1, 2, 3])


def test_holm_matches_hand_calculation():
    adjusted = holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})


def test_bootstrap_covers_and_is_reproducible():
    rng = np.random.default_rng(0)
    x = rng.normal(0.3, 1, 200)
    cells = np.repeat(np.arange(4), 50)
    one, two = bootstrap(x, cells, n=2000, seed=5), bootstrap(x, cells, n=2000, seed=5)
    assert one == two
    assert one["lo"] < x.mean() < one["hi"]
    assert one["estimate"] == pytest.approx(x.mean())


def test_bootstrap_interval_has_nominal_coverage():
    rng = np.random.default_rng(3)
    hits = 0
    for i in range(200):
        x = rng.normal(0, 1, 60)
        ci = bootstrap(x, np.zeros(60), n=400, seed=i)
        hits += ci["lo"] <= 0 <= ci["hi"]
    assert 0.89 <= hits / 200 <= 0.99


def test_bootstrap_of_a_ratio_statistic():
    data = np.column_stack([np.full(40, 0.8), np.full(40, 0.4)])
    out = bootstrap(data, np.zeros(40), lambda d: corrected_accuracy_batch(d), n=100)
    assert out["estimate"] == pytest.approx(2 / 3)


def corrected_accuracy_batch(d):
    full, blind = d[..., 0].mean(1), d[..., 1].mean(1)
    return (full - blind) / (1 - blind)


def test_first_damage():
    assert first_damage(["kept", "blurred", "kept", "lost"]) == (2, True)
    assert first_damage(["kept", "kept"]) == (2, False)


def test_corrected_accuracy():
    assert corrected_accuracy(0.25, 0.25) == 0
    assert corrected_accuracy(1.0, 0.4) == 1


def test_self_preference_of_a_judge():
    """The judge gives its own texts 0.3 more than the second judge does, and other texts 0.1 more."""
    rows = [
        {"item": f"i{i}", "cell": f"c{i % 2}", "model": m, "first": second + lead, "second": second}
        for i in range(20)
        for m, lead in (("judge", 0.3), ("other", 0.1), ("third", 0.1))
        for second in (0.2, 0.6)
    ]
    cfg = {"stats": {"bootstrap": 300}, "seed": 1}
    found = self_preference(pd.DataFrame(rows), "judge", cfg)
    assert found["estimate"] == pytest.approx(0.2)
    assert found["lo"] <= 0.2 + 1e-9 and found["hi"] >= 0.2 - 1e-9
    assert self_preference(pd.DataFrame(rows), "not under test", cfg) is None


def test_numbers_are_printed_with_a_real_minus_and_no_negative_zero():
    assert report.ci({"estimate": -0.0002, "lo": -0.0031, "hi": 0.0023}, 3) == "0.000 [\u22120.003, 0.002]"
    assert report.points(-0.0001) == "0.0"
    assert report.dec(-10.0, 1) == "\u221210.0"
    assert report.dec(-0.04, 1) == "0.0"
    assert report.pct(-0.25) == "\u221225%"
