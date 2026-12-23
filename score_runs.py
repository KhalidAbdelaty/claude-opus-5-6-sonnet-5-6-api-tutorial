"""Score saved reviews against the frozen manifest. No API calls.

Run: python score_runs.py             (recorded runs)
     python score_runs.py --runs my_runs
"""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
MODELS = ("claude-opus-5-6", "claude-sonnet-5-6")


def has_all(patterns, text):
    return all(re.search(p, text, re.IGNORECASE | re.DOTALL) for p in patterns)


def matches(finding, change):
    rule = change["match"]
    everything = " ".join(str(finding[k]) for k in
                          ("title", "section", "before", "after", "impact"))
    return (has_all(rule["before"], finding["before"])
            and has_all(rule["after"], finding["after"])
            and has_all(rule["any"], everything))


def pages_match(finding, change):
    allowed = {change["page"], None} if change["id"] == "M4" else {change["page"]}
    return finding["original_page"] == change["page"] and finding["revised_page"] in allowed


def score_findings(findings, manifest):
    """Score a list of findings. The caller does not say which model wrote it."""
    credited, used = {}, set()
    for change in manifest["changes"]:
        for i, finding in enumerate(findings):
            if i not in used and matches(finding, change):
                credited[change["id"]] = i
                used.add(i)
                break

    duplicates, side_effects, unsupported = [], [], []
    for i, finding in enumerate(findings):
        if i in used:
            continue
        text = " ".join(str(finding[k]) for k in ("title", "section", "before", "after"))
        if any(matches(finding, c) for c in manifest["changes"]):
            duplicates.append(finding["title"])
        elif any(re.search(s["pattern"], text, re.IGNORECASE | re.DOTALL)
                 for s in manifest["side_effects"]):
            side_effects.append(finding["title"])
        else:
            unsupported.append(finding["title"])

    rows = []
    for change in manifest["changes"]:
        finding = findings[credited[change["id"]]] if change["id"] in credited else None
        rows.append({
            "id": change["id"], "type": change["type"], "visual_only": change["visual_only"],
            "detected": finding is not None,
            "type_correct": finding["change_type"] == change["type"] if finding else None,
            "pages_correct": pages_match(finding, change) if finding else None,
            "finding": finding["title"] if finding else None,
        })

    found = [r for r in rows if r["detected"]]
    return {
        "material_detected": sum(r["type"] == "material" for r in found),
        "cosmetic_detected": sum(r["type"] == "cosmetic" for r in found),
        "visual_only_detected": sum(r["visual_only"] for r in found),
        "missed": [r["id"] for r in rows if not r["detected"]],
        "type_correct": sum(r["type_correct"] for r in found),
        "pages_correct": sum(r["pages_correct"] for r in found),
        "findings_returned": len(findings),
        "duplicates": duplicates,
        "side_effects": side_effects,
        "false_positives": unsupported,
        "changes": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, default=ROOT / "runs")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "evaluation" / "manifest.json").read_text(encoding="utf-8"))

    summary = {}
    for model in MODELS:
        run = json.loads((args.runs / f"{model}.json").read_text(encoding="utf-8"))
        if run["review"] is None:
            summary[model] = {"incomplete": run["stop_reason"]}
            print(f"{model}: incomplete ({run['stop_reason']})")
            continue
        score = score_findings(run["review"]["findings"], manifest)
        score["cost_usd"] = run["cost_usd"]
        score["seconds"] = run["seconds"]
        summary[model] = score
        found = score["material_detected"] + score["cosmetic_detected"]
        print(f"{model}: {found}/12 detected "
              f"({score['material_detected']}/8 material, {score['cosmetic_detected']}/4 cosmetic), "
              f"missed {score['missed'] or 'none'}, "
              f"{len(score['false_positives'])} false positives, "
              f"types {score['type_correct']}/{found}, pages {score['pages_correct']}/{found}, "
              f"${run['cost_usd']['total']:.4f}")
    (args.runs / "score_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
