"""Cost model. All prices and volumes come from a scenario file; nothing is built in."""
from __future__ import annotations
import json
from dataclasses import dataclass

DAYS = 30
M = 1_000_000


@dataclass(frozen=True)
class Scenario:
    name: str
    users: int
    active_rate: float          # share of users active in a month, 0..1
    msgs_per_active_user_day: float
    system_prompt_tokens: int
    history_tokens: int
    retrieved_chunks: int
    tokens_per_chunk: int
    user_tokens: int
    output_tokens: int
    cache_hit_rate: float       # share of the stable prefix served from prompt cache
    price_in_per_m: float
    price_cached_in_per_m: float
    price_out_per_m: float
    currency: str = "USD"

    def validate(self) -> None:
        for f in ("active_rate", "cache_hit_rate"):
            v = getattr(self, f)
            if not 0 <= v <= 1:
                raise ValueError(f"{f} must be between 0 and 1, got {v}")
        for f in ("users", "msgs_per_active_user_day", "system_prompt_tokens",
                  "history_tokens", "retrieved_chunks", "tokens_per_chunk",
                  "user_tokens", "output_tokens", "price_in_per_m",
                  "price_cached_in_per_m", "price_out_per_m"):
            if getattr(self, f) < 0:
                raise ValueError(f"{f} must not be negative")
        if self.price_cached_in_per_m > self.price_in_per_m:
            raise ValueError("cached input price is higher than normal input price")


def load(path: str) -> Scenario:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    data.pop("_note", None)
    try:
        s = Scenario(**data)
    except TypeError as e:
        raise ValueError(f"bad scenario file: {e}") from e
    s.validate()
    return s


def monthly_messages(s: Scenario) -> float:
    return s.users * s.active_rate * s.msgs_per_active_user_day * DAYS


def per_message(s: Scenario) -> dict:
    """Cost of one message, split by part. The stable prefix is the system prompt."""
    prefix = s.system_prompt_tokens
    cached = prefix * s.cache_hit_rate
    uncached_prefix = prefix - cached
    rag = s.retrieved_chunks * s.tokens_per_chunk
    parts = {
        "system_prompt": (uncached_prefix * s.price_in_per_m + cached * s.price_cached_in_per_m) / M,
        "history": s.history_tokens * s.price_in_per_m / M,
        "retrieved_context": rag * s.price_in_per_m / M,
        "user_message": s.user_tokens * s.price_in_per_m / M,
        "output": s.output_tokens * s.price_out_per_m / M,
    }
    parts["total"] = sum(parts.values())
    return parts


def monthly(s: Scenario) -> dict:
    pm = per_message(s)
    n = monthly_messages(s)
    return {
        "messages": n,
        "per_message": pm,
        "monthly_total": pm["total"] * n,
        "per_active_user": pm["total"] * s.msgs_per_active_user_day * DAYS,
        "shares": {k: (v / pm["total"] if pm["total"] else 0.0)
                   for k, v in pm.items() if k != "total"},
    }


def what_if(s: Scenario, **changes) -> float:
    """Monthly total after changing some fields."""
    from dataclasses import replace
    t = replace(s, **changes)
    t.validate()
    return monthly(t)["monthly_total"]
