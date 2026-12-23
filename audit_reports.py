"""Check the two PDFs before any API call is made.

Confirms that metadata is gone, control pages are identical, and the
visual-only edits do not appear in the extracted text.
Run: python audit_reports.py           (check)
     python audit_reports.py --freeze  (check, then record file hashes)
"""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber
from PIL import ImageChops
from pypdf import PdfReader

ROOT = Path(__file__).parent
ORIGINAL = ROOT / "fixture" / "original.pdf"
REVISED = ROOT / "fixture" / "revised.pdf"
MANIFEST = ROOT / "evaluation" / "manifest.json"
FROZEN = [ORIGINAL, REVISED, MANIFEST, ROOT / "evaluation" / "scoring_rubric.md",
          ROOT / "revision_checker.py", ROOT / "score_runs.py"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()

    changes = json.loads(MANIFEST.read_text(encoding="utf-8"))["changes"]
    pages_with_edits = {c["page"] for c in changes}
    text_edit_pages = {c["page"] for c in changes if not c["visual_only"]}

    for path in (ORIGINAL, REVISED):
        reader = PdfReader(path)
        assert not reader.metadata, f"{path.name} still carries metadata"
        assert reader.xmp_metadata is None, f"{path.name} still carries XMP data"

    with pdfplumber.open(ORIGINAL) as old, pdfplumber.open(REVISED) as new:
        assert len(old.pages) == len(new.pages) == 6
        for number, (a, b) in enumerate(zip(old.pages, new.pages), start=1):
            same_text = a.extract_text() == b.extract_text()
            image_a = a.to_image(resolution=110).original.convert("RGB")
            image_b = b.to_image(resolution=110).original.convert("RGB")
            same_pixels = ImageChops.difference(image_a, image_b).getbbox() is None
            print(f"page {number}: text {'same' if same_text else 'differs'}, "
                  f"pixels {'same' if same_pixels else 'differ'}")
            assert same_text == (number not in text_edit_pages)
            assert same_pixels == (number not in pages_with_edits)

        words = "\n".join(p.extract_text() for p in old.pages + new.pages).lower()
    for label in ("net revenue by channel", "weekly conversion", "november net revenue\n",
                  "$ millions", "teal", "navy"):
        assert label not in words, f"Chart text leaked into the text layer: {label}"
    print("Chart labels, series, and colors are absent from the text layer.")

    if args.freeze:
        record = {
            "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "sha256": {p.relative_to(ROOT).as_posix():
                       hashlib.sha256(p.read_bytes()).hexdigest() for p in FROZEN},
        }
        (ROOT / "evaluation" / "freeze.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("Hashes saved to evaluation/freeze.json")


if __name__ == "__main__":
    main()
