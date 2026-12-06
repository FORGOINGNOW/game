"""Build one offline HTML dashboard from the validated v2 aggregate files."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "summary" / "v2"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SOURCE / "RPG经营分析看板.html")
    args = parser.parse_args()
    result = {}
    for key, name in [("base", "rpg_v2_results.json"), ("business", "rpg_v2_business.json")]:
        result[key] = json.loads((SOURCE / name).read_text(encoding="utf8"))
    if len(result["base"]["daily"]) != 84 or any(result["base"]["qa"].values()):
        raise ValueError("Expected 84 validated days in the RPG v2 source")
    template = (ROOT / "rpg_dashboard.html").read_text(encoding="utf8")
    payload = json.dumps(result, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(template.replace("__RPG_PAYLOAD__", payload), encoding="utf8")
    print(args.output)


if __name__ == "__main__":
    main()
