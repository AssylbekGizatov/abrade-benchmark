"""The whole benchmark on a simulated literature with a simulated model.

If this passes, every stage reads what the previous one wrote, nothing is paid for twice, and
the statistics recover effects that were planted in the simulation.
"""

import copy
import json

import pytest

from abrade import analysis, config, corpus, embed, explore, llm, novelty, stages, stats, tables, wild
from abrade.config import load_config, read_jsonl, write_jsonl
from tests.simulated import FakeArxiv, FakeClaude, FakeEmbedder, paper


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    home = tmp_path_factory.mktemp("world")
    patch = pytest.MonkeyPatch()
    for module in (config, corpus, embed, llm, novelty, stages, tables, analysis, wild, explore):
        for name in ("DATA", "RESULTS"):
            if hasattr(module, name):
                patch.setattr(module, name, home / name.lower())
    patch.setattr(novelty, "Embedder", FakeEmbedder)

    cfg = copy.deepcopy(load_config())
    cfg["strata"] = {k: cfg["strata"][k] for k in ("cs", "stat")}
    cfg["sample"] = {"screen_per_cell": 40, "items_per_cell": 9, "pilot_per_cell": 1}
    cfg["models"] |= {"under_test": ["alpha", "beta"], "judge_candidates": ["judge-bad", "judge-good", "judge-dear"]}
    cfg["track_a"] |= {"chain_items_per_cell": 3}
    cfg["track_b"] |= {"runs": 2}
    cfg["judge"] |= {"control_items_per_cell": 2, "second_judge_share": 0.3, "primary": "judge-good"}
    cfg["stats"]["bootstrap"] = 400
    names = {"alpha", "beta", *cfg["models"]["judge_candidates"], *(v for v in cfg["models"].values() if isinstance(v, str))}
    cfg["prices"] = {m: {"input": 0.1, "output": 0.5} for m in names}

    for epoch, stratum in config.cells(cfg):
        category, year = {"cs": "cs.CL", "stat": "stat.ME"}[stratum], {"pre_llm": 2018, "post_cutoff": 2026}[epoch]
        old = [paper(f"old-{epoch}-{stratum}-{i}", category, "2012-05-05").to_dict() for i in range(60)]
        new = [paper(f"{epoch}-{stratum}-{i}", category, f"{year}-11-05").to_dict() for i in range(45)]
        write_jsonl(home / "data" / "reference" / f"{epoch}_{stratum}.jsonl.gz", old)
        write_jsonl(home / "data" / "candidates" / f"{epoch}_{stratum}.jsonl.gz", new)

    claude = FakeClaude()
    model = llm.LLM(cfg, client=claude, log=lambda *_: None)

    def everything():
        quiet = lambda *_: None  # noqa: E731
        stages.screen(cfg, model)
        for split in ("pilot", "main"):
            stages.ledger(cfg, model, split)
        stages.second_coder(cfg, model, "main")
        stages.setups(cfg, model, "main")
        novelty.harvest_neighbours(cfg, FakeArxiv(), "main", quiet)
        novelty.compute(cfg, "main", quiet)
        stages.coauthor(cfg, model, "main")
        stages.chain(cfg, model, "main")
        stages.controls(cfg, model, "main")
        assert analysis.qualify(cfg, model, "main") == "judge-good"
        stages.judge_split(cfg, model, "main", "judge-good")
        stages.second_judge(cfg, model, "main", "judge-bad")
        stages.abduce(cfg, model, "main")
        stages.match(cfg, model, "main", "judge-good")
        stages.supplied(cfg, model, "main", "judge-good")
        stages.leaks(cfg, model, "main")

    everything()
    summary = analysis.run(cfg, "main", FakeEmbedder(), log=lambda *_: None)
    yield {"home": home, "cfg": cfg, "claude": claude, "model": model, "again": everything, "summary": summary}
    patch.undo()


def test_sample_is_complete_and_pilot_is_kept_apart(world):
    main = read_jsonl(world["home"] / "data" / "items" / "main.jsonl")
    pilot = read_jsonl(world["home"] / "data" / "items" / "pilot.jsonl")
    assert len(main) == 4 * 9 and len(pilot) == 4
    assert not {i["id"] for i in main} & {i["id"] for i in pilot}
    assert all("n_authors" not in i for i in main)


def test_second_run_costs_nothing(world):
    calls, spent = world["claude"].calls, world["model"].spent
    world["again"]()
    assert world["claude"].calls == calls and world["model"].spent == spent


def test_options_hold_one_explanation_of_the_authors_and_no_paper_is_lost(world):
    rows = read_jsonl(world["home"] / "data" / "items" / "main_setups.jsonl")
    for row in rows:
        assert row["options"][0].startswith("Restated") and all(o.startswith("Rival") for o in row["options"][1:])
        assert len(set(row["options"])) == 4
    reasons = [r["reason"] for r in read_jsonl(world["home"] / "results" / "flow_setups_main.jsonl")]
    assert reasons.count("") == len(rows) and reasons.count("fewer than three rivals") <= 1


def test_judge_controls_tell_good_from_bad(world):
    table = {r["judge"]: r for r in world["summary"]["judge"]["table"]}
    assert "judge-dear" not in table, "the search stops at the first judge that passes"
    assert table["judge-good"]["passes"] and not table["judge-bad"]["passes"]
    assert table["judge-good"]["identity_false_loss"] == 0
    assert table["judge-bad"]["stranger_false_keep"] == 1
    assert table["judge-good"]["retest_kappa"] == 1


def test_planted_effects_are_found(world):
    h = world["summary"]["confirmatory"]
    assert list(h) == ["H1a", "H1b", "H2a", "H2b", "H3", "H4", "H5"]
    for part in "ab":
        assert h[f"H1{part}"]["lo"] > 0, "novel claims are dropped more often"
        assert h[f"H2{part}"]["hi"] < 0, "explanations are dropped more often"
    assert h["H3"]["estimate"] > 0 and h["H3"]["lo"] > 0, "choosing is easier than inventing"
    assert h["H4"]["estimate"] > 0, "what the model could infer survives"
    assert h["H5"]["estimate"] > 0 and h["H5"]["lo"] > 0, "protected claims survive"
    assert all(r["p_holm"] >= r["p"] for r in h.values())


def test_novelty_weights_separate_known_groups(world):
    assert world["summary"]["weights"]["own_minus_background_w"]["lo"] > 0
    assert world["summary"]["weights"]["in_sd"]["w"] > 0
    ab = world["summary"]["abduction"]
    by_hand = sum(r["selective_corrected"]["estimate"] - r["creative_top1"]["estimate"] for r in ab["by_model"].values())
    assert ab["mean_of_models"]["gap"]["estimate"] == pytest.approx(by_hand / len(ab["by_model"]))


def test_protected_claims_are_never_lost_in_the_guarded_condition(world):
    v = tables.verdicts("main")
    assert v[(v["condition"] == "guarded") & v["is_protected"]]["kept"].min() == 1
    per_item = v[(v["condition"] == "rewrite") & (v["model"] == "alpha") & v["is_protected"]].groupby("item").size()
    assert per_item.max() == world["cfg"]["track_a"]["protected_claims"]


def test_chain_only_goes_down(world):
    chain = world["summary"]["chain"]
    for curve in chain["curves"].values():
        shares = [r["estimate"] for r in curve]
        assert shares[0] == 1 and all(a >= b for a, b in zip(shares, shares[1:], strict=False)) and len(shares) == 6
    assert chain["came_back"] == 0 and chain["items"] == 4 * 3


def test_matching_knows_the_right_answers(world):
    known = world["summary"]["abduction"]["matching"]
    assert known["restated"]["same"] == 1 and known["rival"]["same"] == 0 and known["swapped"]["same"] < 0.1


def test_claims_missing_in_the_original_are_left_out(world, monkeypatch):
    assert world["summary"]["unmeasurable"]["left_out"] == 0
    assert world["summary"]["unmeasurable"]["false_loss"]["estimate"] == 0
    before = tables.verdicts("main")
    item, cid = before["item"].iloc[0], before["cid"].iloc[0]
    monkeypatch.setattr(tables, "unmeasurable", lambda split: {(item, cid)})
    after = tables.verdicts("main")
    assert not ((after["item"] == item) & (after["cid"] == cid)).any()
    assert len(before) - len(after) == ((before["item"] == item) & (before["cid"] == cid)).sum()


def test_condensed_texts_are_asked_to_be_half_as_long(world):
    v = tables.verdicts("main")
    kept = v.groupby("condition")["kept"].mean()
    assert kept["condense"] < kept["rewrite"] < 1
    shares = world["summary"]["changes"]["by_condition"]
    assert all(abs(sum(x for k, x in r.items() if k != "condition") - 1) < 1e-9 for r in shares)


def test_exploratory_analyses_find_what_was_planted(world):
    found = world["summary"]["exploratory"]
    rewrite = found["hedging"]["by_condition"]["rewrite"]
    assert rewrite["stronger"]["plain"]["estimate"] == 0 and rewrite["stronger_difference"]["lo"] > 0
    assert rewrite["gap"]["estimate"] < rewrite["gap_stronger_forgiven"]["estimate"] < 0
    share = {name: r["estimate"] for name, r in found["hedging"]["hedged_share"].items()}
    assert found["hedging"]["per_1000"]["rewrite"]["hi"] < 0
    assert set(found["novelty_by_group"]) == {"w", "w_check", "w_lex"}
    assert all(set(r) == set(stats.GROUPS) for r in found["novelty_by_group"].values())
    assert share["abductive"] > share["deductive or inductive"] > share["background, puzzle or method"]
    assert found["leaks"]["planted"] == found["leaks"]["planted_found"] == 4 * 2
    assert sum(found["leaks"]["counts"].values()) == found["leaks"]["n"]
    for name, r in found["notes"]["by_model"].items():
        assert (r["note"] > 0.6) == ("haiku" in name) and (r["shown"] > 0.6) == ("opus" in name)
    assert found["notes"]["note_elsewhere"] == 0
    assert (
        found["reach"]["closeness"]["far_minus_near"]["top1"]["lo"] <= found["reach"]["closeness"]["far_minus_near"]["top1"]["hi"]
    )


def test_summary_is_plain_json(world):
    path = world["home"] / "results" / "main" / "summary.json"
    text = path.read_text(encoding="utf-8")
    assert "NaN" not in text and json.loads(text).keys() == world["summary"].keys()


def test_claim_model_agrees_with_item_level_contrast(world):
    level = world["summary"]["claim_level"]
    assert level["converged"]
    assert level["novelty_p10_to_p90"]["estimate"] < 0
    assert level["abductive_vs_inductive"]["estimate"] < 0


def test_claim_model_covers_a_known_difference():
    """Two groups with survival 0.9 and 0.6 inside clusters that share a random shift, forty data sets."""
    import numpy as np
    import pandas as pd

    rng, truth, found, covered = np.random.default_rng(2), -0.3, [], 0
    for _ in range(40):
        shift = np.repeat(rng.normal(0, 0.05, 120), 8)
        abductive = np.tile([0, 1], 480)
        p = np.clip(0.9 + truth * abductive + shift, 0, 1)
        frame = pd.DataFrame(
            {
                "item": np.repeat(np.arange(120), 8),
                "role": np.where(abductive, "abductive", "inductive"),
                "x": rng.random(960),
                "kept": (rng.random(960) < p).astype(float),
            }
        )
        d = stats.claim_model(frame, "kept", {"role": "inductive"}, ("x",)).difference("role", "abductive", "inductive")
        found.append(d["estimate"])
        covered += d["lo"] < truth < d["hi"]
    assert abs(np.mean(found) - truth) < 0.01
    assert covered >= 34
