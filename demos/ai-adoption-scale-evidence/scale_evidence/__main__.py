import argparse
import json
from pathlib import Path

from .engine import evaluate
from .render import dashboard, memo


def main():
    p = argparse.ArgumentParser(description="Build a synthetic AI adoption evidence pack")
    p.add_argument("--data", type=Path, default=Path("data/synthetic_markets.json"))
    p.add_argument("--policy", type=Path, default=Path("data/policy.json"))
    p.add_argument("--as-of", required=True, help="Explicit timezone-aware timestamp for reproducibility")
    p.add_argument("--out", type=Path, default=Path("output"))
    args = p.parse_args()
    try:
        data = json.loads(args.data.read_text())
        policy = json.loads(args.policy.read_text())
        result = evaluate(data, policy, args.as_of)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.exit(2, f"Cannot build evidence pack: {exc}\n")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "evidence.json").write_text(json.dumps(result, indent=2) + "\n")
    (args.out / "index.html").write_text(dashboard(result))
    (args.out / "decision_memo.md").write_text(memo(result))
    for market in result["markets"]:
        print(f"{market['market']}: {market['recommendation']} | {'; '.join(market['reasons'])}")
    print(f"Evidence pack: {args.out.resolve()}")


if __name__ == "__main__":
    main()
