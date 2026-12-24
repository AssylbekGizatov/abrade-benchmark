"""The client must never overspend, never pay twice and never lose a batch."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace as NS

import anthropic
import httpx
import pytest

from abrade.llm import LLM, BudgetExceeded, Job, schema

CFG = {
    "budget": {"cap_usd": 1.0},
    "batch_discount": 0.5,
    "prices": {"m": {"input": 10.0, "output": 100.0}},
}


def message(text="fine", stop="end_turn", tokens=(100, 50)):
    return NS(
        content=[NS(type="thinking", thinking=""), NS(type="text", text=text)],
        stop_reason=stop,
        model="m",
        usage=NS(input_tokens=tokens[0], output_tokens=tokens[1], cache_read_input_tokens=0, cache_creation_input_tokens=0),
    )


class FakeClient:
    def __init__(self, replies=None):
        self.calls, self.batches_made, self.replies = 0, 0, replies or (lambda params: message())
        self.stored = {}
        self.messages = NS(
            create=self.create,
            batches=NS(create=self.batch, retrieve=self.retrieve, results=self.results, list=self.recent),
        )

    def with_options(self, **_):
        return self

    def recent(self, limit):
        counts = {"succeeded": 0, "errored": 0, "canceled": 0, "expired": 0}
        rows = [
            NS(id=k, created_at=datetime.now(UTC), request_counts=NS(processing=len(v), **counts)) for k, v in self.stored.items()
        ]
        return NS(data=rows[-limit:])

    def create(self, **params):
        self.calls += 1
        return self.replies(params)

    def batch(self, requests):
        self.batches_made += 1
        self.stored[f"b{self.batches_made}"] = requests
        return NS(id=f"b{self.batches_made}")

    def retrieve(self, batch_id):
        return NS(processing_status="ended")

    def results(self, batch_id):
        for r in reversed(self.stored[batch_id]):  # the API gives no order guarantee
            yield NS(custom_id=r["custom_id"], result=NS(type="succeeded", message=self.replies(r["params"])))


def make(tmp_path, client, cfg=CFG):
    return LLM(cfg, client=client, cache=tmp_path / "cache", ledger=tmp_path / "ledger.jsonl", log=lambda *_: None)


def jobs(n, **kw):
    return [Job(id=f"j{i}", model="m", user=f"question {i}", expect_out=50, **kw) for i in range(n)]


def test_sync_run_is_cached(tmp_path):
    client = FakeClient()
    out = make(tmp_path, client).run(jobs(3), "s", "sync")
    assert client.calls == 3 and all(r["ok"] for r in out.values())
    make(tmp_path, client).run(jobs(3), "s", "sync")
    assert client.calls == 3


def test_ledger_adds_up_and_batch_is_half_price(tmp_path):
    full = make(tmp_path / "a", FakeClient())
    full.run(jobs(4), "s", "sync")
    half = make(tmp_path / "b", FakeClient())
    half.run(jobs(4), "s", "batch")
    one = (100 * 10 + 50 * 100) / 1e6
    assert full.spent == pytest.approx(4 * one)
    assert half.spent == pytest.approx(2 * one)
    assert make(tmp_path / "a", FakeClient()).spent == pytest.approx(4 * one)


def test_nothing_is_sent_when_the_forecast_crosses_the_cap(tmp_path):
    client = FakeClient()
    llm = make(tmp_path, client, {**CFG, "budget": {"cap_usd": 0.001}})
    for mode in ("sync", "batch"):
        with pytest.raises(BudgetExceeded):
            llm.run(jobs(5), "s", mode)
    assert client.calls == 0 and client.batches_made == 0


def test_batch_results_are_matched_by_id(tmp_path):
    client = FakeClient(lambda p: message(p["messages"][0]["content"].upper()))
    out = make(tmp_path, client).run(jobs(4), "s", "batch")
    assert [out[f"j{i}"]["text"] for i in range(4)] == [f"QUESTION {i}" for i in range(4)]


def test_interrupted_batch_is_collected_not_resubmitted(tmp_path):
    client = FakeClient()
    llm = make(tmp_path, client)
    keep = client.messages.batches.retrieve
    client.messages.batches.retrieve = lambda _: (_ for _ in ()).throw(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        llm.run(jobs(2), "s", "batch")
    client.messages.batches.retrieve = keep
    out = make(tmp_path, client).run(jobs(2), "s", "batch")
    assert client.batches_made == 1 and all(r["ok"] for r in out.values())


def test_network_faults_are_waited_out_and_nothing_is_paid_twice(tmp_path, monkeypatch):
    monkeypatch.setattr("abrade.llm.time.sleep", lambda _: None)
    client = FakeClient()
    calls = client.messages.batches
    submit, look, read = calls.create, calls.retrieve, calls.results
    faults = {"submit": 1, "look": 3, "read": 2}

    def lost_answer(requests):
        batch = submit(requests)  # the batch is created, the reply does not come back
        if faults["submit"]:
            faults["submit"] -= 1
            raise ConnectionResetError
        return batch

    def no_network(batch_id):
        if faults["look"]:
            faults["look"] -= 1
            raise ConnectionError
        return look(batch_id)

    def broken_stream(batch_id):
        for n, row in enumerate(read(batch_id)):
            if n == 1 and faults["read"]:
                faults["read"] -= 1
                raise ConnectionAbortedError
            yield row

    calls.create, calls.retrieve, calls.results = lost_answer, no_network, broken_stream
    llm = make(tmp_path, client)
    out = llm.run(jobs(4), "s", "batch")
    assert client.batches_made == 1 and all(r["ok"] for r in out.values())
    assert faults == {"submit": 0, "look": 0, "read": 0}
    assert len(llm.store.payments()) == 4


def test_interruption_while_collecting_does_not_pay_twice(tmp_path):
    client = FakeClient()
    read = client.messages.batches.results

    def cut_off(batch_id):
        yield next(iter(read(batch_id)))
        raise KeyboardInterrupt

    client.messages.batches.results = cut_off
    with pytest.raises(KeyboardInterrupt):
        make(tmp_path, client).run(jobs(5), "s", "batch")
    client.messages.batches.results = read
    llm = make(tmp_path, client)
    assert all(r["ok"] for r in llm.run(jobs(5), "s", "batch").values())
    assert client.batches_made == 1 and len(llm.store.payments()) == 5 and not llm.store.batches()


def test_a_large_stage_is_split_and_a_lost_reply_finds_its_own_batch(tmp_path, monkeypatch):
    monkeypatch.setattr("abrade.llm.time.sleep", lambda _: None)
    monkeypatch.setattr("abrade.llm.LANE", 2)
    client = FakeClient(lambda p: message(p["messages"][0]["content"].upper()))
    submit = client.messages.batches.create

    def lost_answer(requests):
        batch = submit(requests)
        if client.batches_made == 3:  # one of four batches of equal size arrives, its reply does not
            raise ConnectionResetError
        return batch

    client.messages.batches.create = lost_answer
    llm = make(tmp_path, client)
    out = llm.run(jobs(8), "s", "batch")
    assert [out[f"j{i}"]["text"] for i in range(8)] == [f"QUESTION {i}" for i in range(8)]
    assert client.batches_made == 4 and len(llm.store.payments()) == 8 and not llm.store.batches()


def test_a_batch_that_is_gone_is_forgotten(tmp_path):
    gone = anthropic.NotFoundError("gone", response=httpx.Response(404, request=httpx.Request("GET", "http://x")), body=None)
    client = FakeClient()
    llm = make(tmp_path, client)
    llm.store.remember("old", "s", 0.1)
    look = client.messages.batches.retrieve
    client.messages.batches.retrieve = lambda b: (_ for _ in ()).throw(gone) if b == "old" else look(b)
    assert all(r["ok"] for r in llm.run(jobs(2), "s", "batch").values())
    assert not llm.store.batches()


def test_a_real_error_is_not_waited_out(tmp_path):
    client = FakeClient()
    client.messages.batches.create = lambda requests: (_ for _ in ()).throw(ValueError("bad request"))
    with pytest.raises(ValueError):
        make(tmp_path, client).run(jobs(2), "s", "batch")


def test_refusal_is_retried_once_and_reported(tmp_path):
    client = FakeClient(lambda p: message("", stop="refusal"))
    out = make(tmp_path, client).run(jobs(1), "s", "sync")
    assert client.calls == 2 and not out["j0"]["ok"]


def test_schema_output_is_parsed_and_broken_json_is_a_failure(tmp_path):
    form = schema({"a": {"type": "integer"}})
    good = make(tmp_path / "g", FakeClient(lambda p: message(json.dumps({"a": 3})))).run(jobs(1, schema=form), "s", "sync")
    assert good["j0"]["data"] == {"a": 3}
    bad = make(tmp_path / "b", FakeClient(lambda p: message('{"a": '))).run(jobs(1, schema=form), "s", "sync")
    assert not bad["j0"]["ok"]


def test_replicates_and_duplicate_ids(tmp_path):
    client = FakeClient()
    make(tmp_path, client).run([Job("a", "m", "q", replicate=0), Job("b", "m", "q", replicate=1)], "s", "sync")
    assert client.calls == 2
    with pytest.raises(ValueError):
        make(tmp_path, client).run([Job("a", "m", "q"), Job("a", "m", "r")], "s", "sync")


def test_request_carries_schema_and_effort():
    p = Job("a", "m", "q", schema=schema({"x": {"type": "string"}}), effort="low").params()
    assert p["output_config"]["effort"] == "low"
    assert p["output_config"]["format"]["schema"]["additionalProperties"] is False
    assert "temperature" not in p
