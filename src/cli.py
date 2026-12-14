import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.selfcheck import classify_observation, trust_verdict


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Verify a probe measurement path before trusting it")
    parser.add_argument("observation",
                        help="JSON file: {previous_trusted_value, result}")
    args = parser.parse_args(argv)
    data = json.loads(Path(args.observation).read_text(encoding="utf-8"))
    result = data.get("result") or {}
    out = {
        **classify_observation(data.get("previous_trusted_value"), result),
        **trust_verdict(result),
    }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if out["trust"] == "trusted" else 2


if __name__ == "__main__":
    sys.exit(main())
