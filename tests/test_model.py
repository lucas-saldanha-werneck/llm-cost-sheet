import json, os, subprocess, sys, tempfile
import pytest
from llm_cost_sheet import model, cli

EX = os.path.join(os.path.dirname(__file__), "..", "examples", "frontline-assistant.json")


def make(**kw):
    base = dict(name="t", users=1000, active_rate=0.5, msgs_per_active_user_day=2,
                system_prompt_tokens=1000, history_tokens=0, retrieved_chunks=0,
                tokens_per_chunk=0, user_tokens=0, output_tokens=0, cache_hit_rate=0.0,
                price_in_per_m=1.0, price_cached_in_per_m=0.1, price_out_per_m=2.0)
    base.update(kw)
    return model.Scenario(**base)


def test_hand_computed_total():
    # 1000 users * 0.5 * 2 * 30 = 30,000 msgs; 1000 tokens * $1/M = $0.001 each
    r = model.monthly(make())
    assert r["messages"] == 30000
    assert r["monthly_total"] == pytest.approx(30.0)


def test_cache_cuts_prefix_cost():
    assert model.monthly(make(cache_hit_rate=1.0))["monthly_total"] == pytest.approx(3.0)


def test_output_priced_separately():
    r = model.per_message(make(system_prompt_tokens=0, output_tokens=500))
    assert r["output"] == pytest.approx(0.001)


def test_shares_sum_to_one():
    s = model.load(EX)
    assert sum(model.monthly(s)["shares"].values()) == pytest.approx(1.0)


def test_rejects_bad_rate():
    with pytest.raises(ValueError):
        make(active_rate=1.5).validate()


def test_rejects_cached_price_above_normal():
    with pytest.raises(ValueError):
        make(price_cached_in_per_m=5).validate()


def test_load_rejects_unknown_field(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"name": "x", "bogus": 1}))
    with pytest.raises(ValueError):
        model.load(str(p))


def test_what_if_monotonic():
    s = model.load(EX)
    assert model.what_if(s, retrieved_chunks=4) < model.monthly(s)["monthly_total"]
    assert model.what_if(s, cache_hit_rate=0.0) > model.monthly(s)["monthly_total"]


def test_example_retrieved_context_is_largest_input_part():
    s = model.load(EX)
    sh = model.monthly(s)["shares"]
    inputs = {k: v for k, v in sh.items() if k != "output"}
    assert max(inputs, key=inputs.get) == "retrieved_context"


def test_cli_renders(capsys):
    assert cli.main([EX]) == 0
    out = capsys.readouterr().out
    assert "Cost per month" in out and "What if" in out


def test_cli_missing_file(capsys):
    assert cli.main(["/nope.json"]) == 2
