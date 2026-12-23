# PDF Revision Checker with Claude Opus 5.6 and Sonnet 5.6

Compare two versions of a PDF report with the Claude Messages API, get structured findings back, and render them as a local HTML page. The same request runs on `claude-opus-5-6` and `claude-sonnet-5-6`, and a frozen answer key scores both.

The sample company, Fernhollow Supply Co., and all its figures are fictional.

## Setup

Tested on Windows 11 with Python 3.11.9. The `anthropic` SDK needs Python 3.10 or newer, and some pinned packages here need 3.11.

```bash
git clone https://github.com/KhalidAbdelaty/claude-opus-5-6-sonnet-5-6-api-tutorial.git
cd claude-opus-5-6-sonnet-5-6-api-tutorial
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env              # macOS or Linux: cp .env.example .env
```

Add your key to `.env` after `ANTHROPIC_API_KEY=`.

## Run it

```bash
python audit_reports.py                                 # check the sample PDFs, no API call
python revision_checker.py --model claude-sonnet-5-6    # one paid call, saved in my_runs/
python revision_checker.py --model claude-opus-5-6      # one paid call, saved in my_runs/
python score_runs.py --runs my_runs                     # score both, no API call
python render_report.py my_runs/claude-sonnet-5-6.json  # write the HTML page, no API call
```

To review your own files, add `--original old.pdf --revised new.pdf`. The scorer only fits the sample pair.

`python build_reports.py` rebuilds the two PDFs. `python score_runs.py` with no options scores the recorded runs again.

## Recorded result

One call per model on December 23, 2026, at `medium` effort with retries off:

| Model | Changes found | False positives | Input tokens | Output tokens (thinking) | Seconds | Calculated cost |
| --- | --- | --- | --- | --- | --- | --- |
| `claude-opus-5-6` | 12 of 12 | 0 | 23,102 | 2,432 (0) | 20.37 | $0.1410 |
| `claude-sonnet-5-6` | 12 of 12 | 0 | 23,102 | 3,205 (1,054) | 22.46 | $0.0783 |

This is one clean synthetic report and one run per model, so treat it as a case study. Your own runs can differ.

The scorer matches expected words and numbers, not meaning. A finding that says "the footnote was not removed" would still pass, so read the findings as well as the score. In these recorded runs, the before-and-after evidence in all 24 findings matches both PDFs. The scorer and its rules stay as they were frozen before the runs.

## Files

- `build_reports.py`: draws `fixture/original.pdf` and `fixture/revised.pdf`
- `audit_reports.py`: confirms the metadata is gone, control pages are identical, and chart edits are absent from the text layer
- `revision_checker.py`: prompt, Pydantic schema, API call, stop reason check, and cost calculation
- `score_runs.py`: applies `evaluation/manifest.json` with the rules in `evaluation/scoring_rubric.md`
- `render_report.py`: writes the escaped HTML page
- `evaluation/freeze.json`: file hashes saved before the first scored call
- `runs/`: recorded reviews, scores, and HTML pages

Claude Opus 5.6 requires 30-day data retention unless your organization qualifies for zero data retention. Check that before you send confidential PDFs.
