import argparse
import sys
from . import model


def render(s: model.Scenario) -> str:
    r = model.monthly(s)
    base = r["monthly_total"]
    c = s.currency
    L = [f"# Cost sheet: {s.name}", "",
         "Numbers come from the scenario file. Check them before you quote them.", "",
         f"- Messages per month: {r['messages']:,.0f}",
         f"- Cost per message: {c} {r['per_message']['total']:.5f}",
         f"- Cost per active user per month: {c} {r['per_active_user']:.2f}",
         f"- **Cost per month: {c} {base:,.0f}**", "",
         "## Where the money goes", "", "| Part | Share |", "|---|---|"]
    for k, v in sorted(r["shares"].items(), key=lambda kv: -kv[1]):
        L.append(f"| {k} | {v*100:.1f}% |")
    L += ["", "## What if", "", "| Change | Cost per month | Difference |", "|---|---|---|"]
    tests = [
        ("Retrieve half the chunks", dict(retrieved_chunks=max(1, s.retrieved_chunks // 2))),
        ("Cache hit rate 95%", dict(cache_hit_rate=0.95)),
        ("No prompt cache", dict(cache_hit_rate=0.0)),
        ("Output 50% shorter", dict(output_tokens=int(s.output_tokens * 0.5))),
        ("Active users double", dict(active_rate=min(1.0, s.active_rate * 2))),
    ]
    for label, ch in tests:
        v = model.what_if(s, **ch)
        L.append(f"| {label} | {c} {v:,.0f} | {(v-base)/base*100:+.1f}% |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="llm-cost-sheet",
                                description="Monthly cost of an LLM assistant from a scenario file.")
    p.add_argument("scenario", help="path to a scenario JSON file")
    a = p.parse_args(argv)
    try:
        s = model.load(a.scenario)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    sys.stdout.write(render(s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
