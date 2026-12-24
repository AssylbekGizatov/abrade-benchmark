"""Claude client for experiments: cached, budgeted, resumable.

Three things matter more here than convenience.

* Every response is stored under a hash of the full request, so the analysis can be rerun
  without paying again and a crash loses nothing.
* Spending is written down after each response, and nothing is sent if the forecast would cross
  the cap. Batches that are still running count as spent.
* A submitted batch is remembered on disk. If the process dies, the next run collects the
  batch instead of paying for a second one. If the network fails, the client waits for it.

A large stage is sent as several batches, because the answers of one batch arrive over a single
slow connection.

Several processes may share one cache, so independent stages can run at the same time.

The API key is read from the environment or from a .env file above the working directory.
It is never logged and never stored by this module.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from .config import DATA, RESULTS

LANES = 4  # batches of one stage that are collected at the same time
LANE = 300  # requests in a batch before a stage is split
PATIENCE = 90  # attempts while the network is away, about three hours


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class Job:
    id: str
    model: str
    user: str
    system: str = ""
    schema: str = ""  # JSON text, so that the job stays hashable
    effort: str = ""
    max_tokens: int = 12000
    replicate: int = 0
    expect_out: int = 900  # forecast only

    def params(self) -> dict:
        body: dict = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [{"role": "user", "content": self.user}],
        }
        if self.system:
            body["system"] = self.system
        output: dict = {}
        if self.effort:
            output["effort"] = self.effort
        if self.schema:
            output["format"] = {"type": "json_schema", "schema": json.loads(self.schema)}
        if output:
            body["output_config"] = output
        return body

    @property
    def key(self) -> str:
        blob = json.dumps({"params": self.params(), "replicate": self.replicate}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:48]


def schema(properties: dict, required: Sequence[str] | None = None) -> str:
    """Strict object schema as JSON text."""
    return json.dumps(obj(properties, required), sort_keys=True)


def obj(properties: dict, required: Sequence[str] | None = None) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": list(required or properties),
        "additionalProperties": False,
    }


class Store:
    """Responses, payments and unfinished batches in one SQLite file."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None, timeout=60)
        for line in (
            "PRAGMA journal_mode=WAL",
            "CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, record TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS payments (n INTEGER PRIMARY KEY, usd REAL NOT NULL, record TEXT NOT NULL)",
            "CREATE TABLE IF NOT EXISTS batches (tag TEXT PRIMARY KEY, batch_id TEXT NOT NULL, stage TEXT, forecast REAL)",
        ):
            self._db.execute(line)

    def _run(self, sql: str, *values) -> list[tuple]:
        with self._lock:
            return self._db.execute(sql, values).fetchall()

    def get(self, key: str) -> dict:
        rows = self._run("SELECT record FROM responses WHERE key = ?", key)
        return json.loads(rows[0][0]) if rows else {}

    def has(self, key: str) -> bool:
        return bool(self._run("SELECT 1 FROM responses WHERE key = ?", key))

    def put(self, key: str, record: dict, payment: dict) -> None:
        """The answer and what it cost are written together or not at all."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                self._db.execute("INSERT OR REPLACE INTO responses VALUES (?, ?)", (key, json.dumps(record, ensure_ascii=False)))
                self._db.execute("INSERT INTO payments (usd, record) VALUES (?, ?)", (payment["usd"], json.dumps(payment)))
                self._db.execute("COMMIT")
            except BaseException:
                self._db.execute("ROLLBACK")
                raise

    def paid(self) -> float:
        return self._run("SELECT COALESCE(SUM(usd), 0) FROM payments")[0][0]

    def payments(self) -> list[dict]:
        return [json.loads(r[0]) for r in self._run("SELECT record FROM payments ORDER BY n")]

    def running(self) -> float:
        """Forecast cost of batches that were submitted and not collected yet."""
        return self._run("SELECT COALESCE(SUM(forecast), 0) FROM batches")[0][0]

    def batches(self, stage: str | None = None) -> list[str]:
        """Batches that were submitted and not collected yet, of one stage or of all."""
        if stage is None:
            return [r[0] for r in self._run("SELECT batch_id FROM batches")]
        return [r[0] for r in self._run("SELECT batch_id FROM batches WHERE stage = ?", stage)]

    def remember(self, batch_id: str, stage: str, forecast: float) -> None:
        self._run("INSERT OR REPLACE INTO batches VALUES (?, ?, ?, ?)", batch_id, batch_id, stage, forecast)

    def forget(self, batch_id: str) -> None:
        self._run("DELETE FROM batches WHERE batch_id = ?", batch_id)


class LLM:
    def __init__(
        self, cfg: dict, workers: int = 8, client=None, cache: Path | None = None, ledger: Path | None = None, log=print
    ):
        self.cfg, self.workers, self.log = cfg, workers, log
        self.store = Store((cache or DATA / "cache" / "llm") / "responses.sqlite")
        self.ledger = ledger or RESULTS / "ledger.jsonl"
        self._client = client

    # --- money ---------------------------------------------------------------
    @property
    def spent(self) -> float:
        return self.store.paid()

    @property
    def remaining(self) -> float:
        return self.cfg["budget"]["cap_usd"] - self.store.paid() - self.store.running()

    def price(self, model: str, tokens_in: int, tokens_out: int, batch: bool) -> float:
        p = self.cfg["prices"][model]
        usd = (tokens_in * p["input"] + tokens_out * p["output"]) / 1e6
        return usd * (self.cfg["batch_discount"] if batch else 1.0)

    def forecast(self, jobs: Sequence[Job], batch: bool) -> float:
        return sum(self.price(j.model, int(len(j.user + j.system + j.schema) / 3.0) + 60, j.expect_out, batch) for j in jobs)

    def _guard(self, jobs: Sequence[Job], batch: bool, stage: str) -> None:
        need, left, cap = self.forecast(jobs, batch), self.remaining, self.cfg["budget"]["cap_usd"]
        if need > left:
            raise BudgetExceeded(f"{stage}: forecast ${need:.2f} for {len(jobs)} calls, only ${left:.2f} left of ${cap:.2f}")

    def _export(self) -> None:
        """The public list of payments: stage, model, tokens, price. No texts."""
        self.ledger.parent.mkdir(parents=True, exist_ok=True)
        rows = "".join(json.dumps(p) + "\n" for p in self.store.payments())
        self.ledger.write_text(rows, encoding="utf-8", newline="\n")

    # --- public --------------------------------------------------------------
    def run(self, jobs: Sequence[Job], stage: str, mode: str = "batch") -> dict[str, dict]:
        """Run jobs and return {job id: record}. Failed jobs are retried once, then marked ok=False."""
        ids = [j.id for j in jobs]
        if len(set(ids)) != len(ids):
            raise ValueError(f"{stage}: duplicate job ids")
        self._execute(jobs, stage, mode)
        broken = [j for j in jobs if not self.store.get(j.key).get("ok")]
        if broken:
            self.log(f"{stage}: {len(broken)} of {len(jobs)} need a second try")
            retry = [_second_try(j) for j in broken]
            self._execute(retry, f"{stage}-retry", "sync" if len(retry) < 60 else mode)
        out = {}
        for j in jobs:
            record = self.store.get(j.key)
            if not record.get("ok"):
                second = self.store.get(_second_try(j).key)
                record = second if second.get("ok") else record
            out[j.id] = {**record, "id": j.id}
        self._export()
        failed = sum(not r.get("ok") for r in out.values())
        self.log(f"{stage}: {len(jobs) - failed} ok, {failed} failed, spent so far ${self.spent:.2f}")
        return out

    # --- plumbing ------------------------------------------------------------
    @property
    def client(self):
        if self._client is None:
            import anthropic
            from dotenv import find_dotenv, load_dotenv

            load_dotenv(find_dotenv(usecwd=True))
            self._client = anthropic.Anthropic(max_retries=6)
        return self._client

    def _keep(self, job: Job, message, batch: bool, stage: str) -> None:
        text = next((b.text for b in reversed(message.content) if b.type == "text"), "")
        ok = message.stop_reason == "end_turn" and bool(text.strip())
        data = None
        if job.schema and ok:
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                ok = False
        usage = message.usage
        cached = (getattr(usage, "cache_read_input_tokens", 0) or 0) + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
        tokens_in, tokens_out = usage.input_tokens + cached, usage.output_tokens
        usd = self.price(job.model, tokens_in, tokens_out, batch)
        self.store.put(
            job.key,
            {
                "ok": ok,
                "model": message.model,
                "stop_reason": message.stop_reason,
                "text": text,
                "data": data,
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "usd": usd,
                "request": job.params(),
                "replicate": job.replicate,
            },
            {
                "stage": stage,
                "model": job.model,
                "in": tokens_in,
                "out": tokens_out,
                "usd": round(usd, 6),
                "batch": batch,
                "ok": ok,
                "day": date.today().isoformat(),
            },
        )

    def _execute(self, jobs: Sequence[Job], stage: str, mode: str) -> None:
        by_key = {j.key: j for j in jobs}
        # whatever an interrupted run has already paid for comes first
        self._collect_all(self.store.batches(stage), by_key, stage)
        todo = [j for key, j in by_key.items() if not self.store.has(key)]
        if not todo:
            return
        if mode != "batch":
            self._run_sync(todo, stage)
            return
        self._guard(todo, True, stage)
        size, sent = max(LANE, -(-len(todo) // LANES)), []
        for i in range(0, len(todo), size):
            part = todo[i : i + size]
            sent.append(self._submit([{"custom_id": j.key, "params": j.params()} for j in part], stage))
            self.store.remember(sent[-1], stage, self.forecast(part, True))
        self.log(f"{stage}: {len(todo)} requests in {len(sent)} batch(es) submitted, forecast ${self.forecast(todo, True):.2f}")
        self._collect_all(sent, by_key, stage)

    def _run_sync(self, jobs: Sequence[Job], stage: str) -> None:
        import anthropic

        self._guard(jobs, False, stage)

        def one(job: Job) -> None:
            if self.remaining <= 0:
                raise BudgetExceeded(f"{stage}: cap reached")
            try:
                message = self.client.messages.create(**job.params())
            except anthropic.BadRequestError:
                raise
            except anthropic.APIStatusError as exc:
                self.log(f"{stage}: {type(exc).__name__} {exc.status_code}")
                return
            except anthropic.APIConnectionError as exc:
                self.log(f"{stage}: {type(exc).__name__}")
                return
            self._keep(job, message, False, stage)

        with ThreadPoolExecutor(self.workers) as pool:
            for future in as_completed([pool.submit(one, j) for j in jobs]):
                future.result()

    def _collect_all(self, batches: Sequence[str], by_key: dict[str, Job], stage: str) -> None:
        """Wait for batches and store their answers, all at the same time."""
        if not batches:
            return
        started, stop, errors = time.monotonic(), threading.Event(), Counter()
        with ThreadPoolExecutor(len(batches)) as pool:
            try:
                for future in as_completed([pool.submit(self._wait_and_collect, b, by_key, stage, stop) for b in batches]):
                    errors.update(future.result())
            except BaseException:
                stop.set()
                raise
        minutes = (time.monotonic() - started) / 60
        self.log(f"{stage}: collected in {minutes:.0f} min" + (f", errors {dict(errors)}" if errors else ""))

    def _wait_and_collect(self, batch_id: str, by_key: dict[str, Job], stage: str, stop: threading.Event) -> dict[str, int]:
        import anthropic

        wait, errors = 10, {}
        try:
            while self._patiently(lambda: self.client.messages.batches.retrieve(batch_id).processing_status, stage) != "ended":
                if stop.wait(wait):
                    return {}
                wait = min(wait + 5, 45)
            errors = self._patiently(lambda: self._collect(batch_id, by_key, stage), stage)
        except anthropic.NotFoundError:  # results are kept for 29 days
            self.log(f"{stage}: batch {batch_id} is no longer there")
        self.store.forget(batch_id)
        return errors

    def _collect(self, batch_id: str, by_key: dict[str, Job], stage: str) -> dict[str, int]:
        """Store every answer of a finished batch. Safe to repeat: stored answers are skipped."""
        errors: dict[str, int] = {}
        for result in self.client.messages.batches.results(batch_id):
            job = by_key.get(result.custom_id)
            if job is None:
                continue
            if result.result.type == "succeeded":
                if not self.store.has(job.key):
                    self._keep(job, result.result.message, True, stage)
            else:
                kind = result.result.type
                if kind == "errored":
                    kind = getattr(getattr(result.result.error, "error", None), "message", "error")[:160]
                errors[kind] = errors.get(kind, 0) + 1
        return errors

    def _submit(self, requests: list[dict], stage: str) -> str:
        """Create a batch once. If the answer gets lost, look for the batch before sending it again."""
        since = datetime.now(UTC) - timedelta(minutes=2)
        for attempt in range(PATIENCE):
            try:
                return self.client.with_options(max_retries=0).messages.batches.create(requests=requests).id
            except Exception as exc:
                self._wait(exc, attempt, stage)
            recent = self._patiently(lambda: self.client.messages.batches.list(limit=20).data, stage)
            known = set(self.store.batches())  # a batch of the same size that was sent just before
            for b in recent:
                size = sum(getattr(b.request_counts, k) for k in ("processing", "succeeded", "errored", "canceled", "expired"))
                if b.created_at >= since and size == len(requests) and b.id not in known:
                    self.log(f"{stage}: the batch had arrived")
                    return b.id
        raise ConnectionError(f"{stage}: no connection")

    def _patiently(self, call: Callable, stage: str):
        """Repeat a call that costs nothing until the network is back."""
        for attempt in range(PATIENCE):
            try:
                return call()
            except Exception as exc:
                self._wait(exc, attempt, stage)
        raise ConnectionError(f"{stage}: no connection")

    def _wait(self, exc: Exception, attempt: int, stage: str) -> None:
        if not _passing(exc):
            raise exc
        if attempt == 0:
            self.log(f"{stage}: {type(exc).__name__}, waiting")
        time.sleep(min(5 * 2**attempt, 120))


def _passing(exc: Exception) -> bool:
    """A fault that goes away by itself: no network, too many requests, a server error."""
    import anthropic

    if isinstance(exc, anthropic.APIStatusError):
        return exc.status_code == 429 or exc.status_code >= 500
    library = type(exc).__module__.partition(".")[0]
    return isinstance(exc, anthropic.APIConnectionError | OSError) or library.startswith(("httpx", "httpcore"))


def _second_try(job: Job) -> Job:
    return replace(job, replicate=job.replicate + 1000)
