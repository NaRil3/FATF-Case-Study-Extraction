# Scripts

| Script | What it does |
|---|---|
| [`find_boxes.py`](find_boxes.py) | Finds where each case study box starts and ends in a report, using the outlines drawn in the PDF and the text Docling extracted |
| [`sort_boxes.py`](sort_boxes.py) | Sorts those boxes into case studies, other material and ones a person should decide |

Ground rules:

- Read source files without changing them, and write only to the ignored local folders.
- Make no network calls unless a source needs one, and say so in the script's description.
- Keep extraction separate from tagging, so a failure in one doesn't block the other.
- Remove names in code, where the result can be tested, rather than relying on an AI prompt alone.

## Finding the boxes

Convert the report with Docling first (text recognition off), saving both JSON and Markdown. Then:

```bash
python scripts/find_boxes.py report.pdf report.json --markdown report.md --out data/report.boxes.json
```

The output holds report text, so keep it in `data/`, which Git ignores. Each record gives the box's title and number, its page and position, and the matching text. The notes at the top of the script explain the other fields.

It was run on 215 reports in January 2027. Known limits:

- **Boxes without a box title** are listed as `untitled`. Some are case studies with a heading such as "Case X", and others are summary panels, which `sort_boxes.py` tells apart.
- **Titles without an outline** are listed with `"outline": false` and no end position.
- **Boxes that hold only a picture**, such as an organisation chart, have a title but little or no text.
- **Not every box is a case study.** Some explain a law or show a chart. That is what `sort_boxes.py` is for.

## Sorting the boxes

```bash
python scripts/sort_boxes.py data/boxes/*.json --out data/cases
```

Each box gets `"case"`: `yes`, `no` or `review`, and `"case_why"`, the counts behind the answer. A case study means text that tells what happened in at least one specific matter, including supervision and licensing cases. Known limits:

- **`review` needs a person.** It leans towards asking rather than dropping a real case.
- **`continues`** marks an untitled panel that carries on from the box before it. It misses some, so a few cases are counted twice.
- **The word lists are English only.**
- **Cases written in ordinary paragraphs** are not covered (issue 24).
