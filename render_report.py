"""Turn a saved review into a local HTML page. No API calls.

Run: python render_report.py runs/claude-sonnet-5-6.json
"""

import argparse
import json
from html import escape
from pathlib import Path

STYLE = """
body{margin:0;background:#f3f5f8;color:#1c2733;font:16px/1.5 "Segoe UI",Arial,sans-serif}
main{max-width:1020px;margin:0 auto;padding:32px 24px}
header{background:#05192d;color:#fff;border-radius:8px;padding:24px 28px;margin-bottom:18px}
h1{margin:0 0 6px;font-size:27px} header p{margin:0;color:#c8d3df}
.stats{display:flex;gap:28px;flex-wrap:wrap;margin-top:18px}
.stats b{display:block;font-size:22px;color:#03ef62}
.notice{background:#fff4e2;border:1px solid #e0b36a;border-radius:6px;padding:11px 16px}
h2{font-size:20px;margin:28px 0 10px}
article{background:#fff;border:1px solid #d9e0e8;border-left:5px solid #7a8899;
border-radius:6px;padding:16px 20px;margin-bottom:12px}
article.material{border-left-color:#c8434f}
h3{margin:0;font-size:17px} .meta{color:#546477;font-size:14px;margin:2px 0 12px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.pair div{background:#f3f5f8;border-radius:5px;padding:10px 13px;overflow-wrap:anywhere}
.pair strong{display:block;font-size:13px;color:#546477}
.flag{color:#a33a12;font-weight:600} article p{margin:12px 0 0}
@media(max-width:640px){.pair{grid-template-columns:1fr}}
"""


def page_label(finding):
    old, new = finding["original_page"], finding["revised_page"]
    if old == new:
        return f"Page {old}"
    return f"Original page {old or 'none'}, revised page {new or 'none'}"


def render_finding(finding):
    """Build one card. Every model-written string goes through escape()."""
    flag = '<p class="flag">Check by hand before you rely on this</p>' \
        if finding["needs_human_review"] else ""
    return f"""<article class="{escape(finding['change_type'])}">
<h3>{escape(finding['title'])}</h3>
<div class="meta">{escape(page_label(finding))} | {escape(finding['section'])}</div>
<div class="pair"><div><strong>Before</strong>{escape(finding['before'])}</div>
<div><strong>After</strong>{escape(finding['after'])}</div></div>
<p>{escape(finding['impact'])}</p>{flag}</article>"""


def render(run):
    review = run["review"]
    if review is None:
        raise SystemExit(f"Nothing to render, stop reason was {run['stop_reason']}")
    findings = sorted(review["findings"],
                      key=lambda f: f["revised_page"] or f["original_page"] or 0)
    groups = {kind: [f for f in findings if f["change_type"] == kind]
              for kind in ("material", "cosmetic")}
    to_check = sum(f["needs_human_review"] for f in findings)
    sections = "".join(
        f"<h2>{kind.title()} changes ({len(items)})</h2>" + "".join(map(render_finding, items))
        for kind, items in groups.items() if items)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PDF revision review</title><style>{STYLE}</style></head><body><main>
<header><h1>PDF revision review</h1><p>Reviewed by {escape(run['returned_model'])}</p>
<div class="stats"><div><b>{len(groups['material'])}</b>material</div>
<div><b>{len(groups['cosmetic'])}</b>cosmetic</div><div><b>{to_check}</b>flagged for review</div>
<div><b>${run['cost_usd']['total']:.4f}</b>calculated API cost</div></div></header>
<div class="notice">Written by an AI model. Check each item against both PDFs first.</div>
<p>{escape(review['summary'])}</p>{sections}</main></body></html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    run = json.loads(args.run.read_text(encoding="utf-8"))
    out = args.run.with_suffix(".html")
    out.write_text(render(run), encoding="utf-8", newline="\n")
    print(f"Wrote {out.name}")


if __name__ == "__main__":
    main()
