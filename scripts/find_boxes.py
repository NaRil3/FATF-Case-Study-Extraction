#!/usr/bin/env python3
"""Find where case study boxes start and end in a mutual evaluation report.

Reads one PDF and the Docling JSON made from it. The PDF supplies the lines and
shading drawn around each box; the Docling JSON supplies the text and its
position. No AI and no network calls. Source files are not changed.

    python scripts/find_boxes.py report.pdf report.json --markdown report.md --out data/report.boxes.json

Each record has the page and position of the box on every page it covers, its
title and number, and the matching text. "kind" is "numbered", "unnumbered" (a
title such as "Case study:" with no number) or "untitled" (an outline with no
box title, which may not be a case study at all). "outline" is false where a
title was found but no outline, so the end of that box is unknown. "few_boxes"
marks reports with under 5 titled boxes, whose cases may be in the body text.

The output contains report text, so write it to a folder Git ignores (data/).
Needs pypdfium2, which Docling already installs.
"""
import argparse
import ctypes
import json
import re
import sys
import unicodedata
from collections import Counter, namedtuple
from pathlib import Path

import pypdfium2 as pdfium
import pypdfium2.raw as raw

# All coordinates are in points, measured from the top left of the page.
Shape = namedtuple("Shape", "x0 top x1 bottom fill stroke points")
Item = namedtuple("Item", "ref order page x0 top x1 bottom label text")

ONES = "one two three four five six seven eight nine ten".split()
NUM = r"(?P<num>\d{1,2}[. ]\s?\d{1,2}(?=\s?[:.–])|\d{1,3}(?:[.\-–/]\d{1,3}){0,3}|(?:" + "|".join(ONES) + r")\b)"
MARK = r"(?:\.?\s*(?:n\s?[°ºo]\.?|no\.?|nr\.?|number|#))?\.?"
LEAD = r"^\W{0,3}(?:IO\.?\s?\d{1,2}\s*[:\-–]?\s*)?(?:(?:ML|TF|ML/TF)\s+)?"
STUDY = r"case[\s\-]?stud(?:y|ies)|case[\s\-]?examples?|sample\s?case"
TITLE = re.compile(
    LEAD + r"(?P<word>(?:text|case|information)\s?box|box|" + STUDY + r"|example|typology|case)"
    + MARK + r"\s*[:(\-–]?\s*(?:IO\.?\s?)?" + NUM + r"(?!\d|\s?%|st\b|nd\b|rd\b|th\b)(?P<rest>.*)",
    re.I | re.S,
)
UNNUMBERED = re.compile(
    LEAD + r"(?P<word>(?:text|case)\s?box|box|" + STUDY + r")"
    r"\s*(?P<rest>$|[:\-–—(\"“].*|(?:on|of|in|from)\b.*)",
    re.I | re.S,
)
CONTINUED = re.compile(r"\(?\bcont(?:inued|['’]?d|\.)", re.I)
# Panels drawn the same way as boxes in many reports, but never case studies.
NOT_A_CASE = re.compile(
    r"^\W*(?:[a-z]\.\s+)?(?:key\s+findings?|(?:(?:key|other|priority)\s+)?recommended\s+actions?|"
    r"recommendations?\b|overall\s+conclusions?|general\s+conclusions?|conclusions?\b|main\s+findings?|"
    r"how\s+to\s+read|(?:\d\s+)?the\s+relevant\s+immediate|immediate\s+outcome|ratings?\b|"
    r"compliance\s+with|effectiveness|priority\s+actions?|weighting\s+and\s+conclusion|"
    r"(?:table|figure|chart|graph)\s+\d)", re.I)


# ---------- shapes drawn in the PDF ----------

def _then(a, b):
    return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3],
            a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
            a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5])


def _matrix(obj):
    m = raw.FS_MATRIX()
    raw.FPDFPageObj_GetMatrix(obj, m)
    return m.a, m.b, m.c, m.d, m.e, m.f


def _colour(getter, obj):
    parts = [ctypes.c_uint() for _ in range(4)]
    return tuple(p.value for p in parts) if getter(obj, *parts) else None


def _walk(get, count, matrix, height, left, out, depth=0):
    x, y = ctypes.c_float(), ctypes.c_float()
    for i in range(count):
        obj = get(i)
        kind = raw.FPDFPageObj_GetType(obj)
        if kind == raw.FPDF_PAGEOBJ_FORM and depth < 5:
            _walk(lambda k, obj=obj: raw.FPDFFormObj_GetObject(obj, k), raw.FPDFFormObj_CountObjects(obj),
                  _then(_matrix(obj), matrix), height, left, out, depth + 1)
        if kind != raw.FPDF_PAGEOBJ_PATH:
            continue
        fill_mode, stroked = ctypes.c_int(), ctypes.c_int()
        raw.FPDFPath_GetDrawMode(obj, fill_mode, stroked)
        fill = _colour(raw.FPDFPageObj_GetFillColor, obj) if fill_mode.value else None
        stroke = _colour(raw.FPDFPageObj_GetStrokeColor, obj) if stroked.value else None
        segments = raw.FPDFPath_CountSegments(obj)
        if (fill is None and stroke is None) or segments > 3000:  # very long paths are maps and logos
            continue
        m, parts = _then(_matrix(obj), matrix), []
        for k in range(segments):
            seg = raw.FPDFPath_GetPathSegment(obj, k)
            raw.FPDFPathSegment_GetPoint(seg, x, y)
            if not parts or raw.FPDFPathSegment_GetType(seg) == raw.FPDF_SEGMENT_MOVETO:
                parts.append([])
            parts[-1].append((x.value * m[0] + y.value * m[2] + m[4] - left,
                              height - (x.value * m[1] + y.value * m[3] + m[5])))
        for part in parts:
            xs, ys = [p[0] for p in part], [p[1] for p in part]
            if max(xs) - min(xs) > 6 or max(ys) - min(ys) > 6:
                out.append(Shape(min(xs), min(ys), max(xs), max(ys), fill, stroke, len(part)))


def read_shapes(pdf_path):
    """Return {page number: (width, height, shapes)}. Rotated pages get no shapes."""
    pages = {}
    with pdfium.PdfDocument(pdf_path) as pdf:
        for n in range(len(pdf)):
            page = pdf[n]
            left, bottom, right, top = page.get_cropbox()
            shapes = []
            if page.get_rotation() == 0:
                _walk(lambda k: raw.FPDFPage_GetObject(page, k), raw.FPDFPage_CountObjects(page),
                      (1, 0, 0, 1, 0, 0), top, left, shapes)
            pages[n + 1] = (right - left, top - bottom, shapes)
            page.close()
    return pages


# ---------- outlined or shaded regions ----------

def _merge(spans, gap):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _columns(edges, gap=4):
    """Join vertical edges at the same x into unbroken runs: [(x, top, bottom)]."""
    groups = []
    for x, a, b in sorted(edges):
        if groups and x - groups[-1][0] <= 2:
            groups[-1][1].append((a, b))
        else:
            groups.append((x, [(a, b)]))
    return [(x, a, b) for x, spans in groups for a, b in _merge(spans, gap)]


def _white(colour):
    return colour[3] == 0 or min(colour[:3]) > 250


def find_regions(width, height, shapes):
    """Return [(x0, top, x1, bottom, share of height crossed by inner vertical lines)]."""
    edges, panels = [], []
    for s in shapes:
        w, h = s.x1 - s.x0, s.bottom - s.top
        if h > 0.93 * height or s.bottom < 0 or s.top > height:
            continue
        if w <= 3.5 and h > 4:
            if s.stroke or not _white(s.fill):
                edges.append(((s.x0 + s.x1) / 2, s.top, s.bottom))
        elif w > 0.5 * width and h > 5:
            if s.stroke and not _white(s.stroke) and s.points >= 4:
                edges += [(s.x0, s.top, s.bottom), (s.x1, s.top, s.bottom)]
            if s.fill and not _white(s.fill):
                panels.append((s.x0, s.top, s.x1, s.bottom))
    runs = [r for r in _columns(edges) if r[2] - r[1] > 12]
    found = []
    for i, (xa, ta, ba) in enumerate(runs):
        for xb, tb, bb in runs[i + 1:]:
            if xb - xa > 0.5 * width and abs(ta - tb) < 8 and abs(ba - bb) < 8:
                found.append((xa, min(ta, tb), xb, max(ba, bb)))
    by_x = {}
    for p in sorted(panels):
        key = next((k for k in by_x if abs(k[0] - p[0]) < 4 and abs(k[1] - p[2]) < 4), (p[0], p[2]))
        by_x.setdefault(key, []).append((p[1], p[3]))
    found += [(xa, a, xb, b) for (xa, xb), spans in by_x.items() for a, b in _merge(spans, 4) if b - a > 12]

    # Drop regions inside others, then join those that touch and share both sides.
    found.sort(key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))
    kept = []
    for r in found:
        if not any(r[0] > k[0] - 5 and r[2] < k[2] + 5 and r[1] > k[1] - 5 and r[3] < k[3] + 5 for k in kept):
            kept.append(r)
    kept.sort(key=lambda r: r[1])
    joined = []
    for r in kept:
        last = joined[-1] if joined else None
        if last and abs(last[0] - r[0]) < 8 and abs(last[2] - r[2]) < 8 and r[1] - last[3] < 4:
            joined[-1] = (min(last[0], r[0]), last[1], max(last[2], r[2]), max(last[3], r[3]))
        else:
            joined.append(r)
    out = []
    for xa, a, xb, b in joined:
        if b - a > 0.93 * height:  # page background
            continue
        inner = [(max(t, a), min(u, b)) for x, t, u in runs if xa + 10 < x < xb - 10 and u > a and t < b]
        out.append((xa, a, xb, b, sum(q - p for p, q in _merge(inner, 1)) / (b - a)))
    return out


# ---------- text from Docling ----------

def clean(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text or "")).strip()


def read_items(doc):
    """Return the text blocks of a Docling document in reading order, one per table cell."""
    heights = {int(k): v["size"]["height"] for k, v in doc["pages"].items()}
    items, seen = [], set()

    def add(ref, page, box, label, text):
        if box["coord_origin"] == "BOTTOMLEFT":
            top, bottom = heights[page] - box["t"], heights[page] - box["b"]
        else:
            top, bottom = box["t"], box["b"]
        if clean(text):
            items.append(Item(ref, len(items), page, box["l"], top, box["r"], bottom, label, clean(text)))

    def visit(ref):
        if ref in seen:
            return
        seen.add(ref)
        _, kind, index = ref.split("/")
        node = doc[kind][int(index)]
        if kind == "texts":
            for prov in node["prov"]:
                start, end = prov["charspan"]
                text = node["text"] if len(node["prov"]) == 1 else node["text"][start:end]
                add(ref, prov["page_no"], prov["bbox"], node["label"], text)
        elif kind == "tables" and node["prov"]:
            page, columns = node["prov"][0]["page_no"], node["data"]["num_cols"]
            for cell in node["data"]["table_cells"]:
                wide = cell["col_span"] >= columns
                label = node["label"] if node["label"] != "table" else "wide_cell" if wide else "cell"
                if cell.get("bbox"):
                    add(ref, page, cell["bbox"], label, cell["text"])
        for child in node.get("children", []):
            visit(child["$ref"])

    for child in doc["body"]["children"]:
        visit(child["$ref"])
    return items


def read_title(item):
    """Return (word, number, numbered?) if the block opens like a box title, else None."""
    if item.label in ("footnote", "document_index"):
        return None
    if re.search(r"\.{5,}|(?:\. ){5,}", item.text):  # table of contents
        return None
    m = TITLE.match(item.text)
    number = m["num"].lower().replace("–", "-") if m else None
    if number:
        number = re.sub(r"[. ]+", ".", number)  # "3. 2" and "3 2" mean 3.2
    if number in ONES:
        number = str(ONES.index(number) + 1)
    if not m:
        m = UNNUMBERED.match(item.text)
    if not m:
        return None
    word = re.sub(r"[\s\-]", "", m["word"].lower()).replace("studies", "study").rstrip("s")
    if item.label == "cell" and "box" not in word:  # "Case 1" in a column of an ordinary table
        return None
    rest = m["rest"].strip()
    if number and "(" in item.text[:m.start("num")]:  # "Box No. (3.3): ..."
        rest = rest.removeprefix(")").strip()
    # "Box 3.2 shows how..." is a sentence about a box, not its title.
    if item.label not in ("section_header", "caption") and re.match(r"[a-z,;)]|(?:and|to|above|below)\b", rest):
        return None
    return word, number


class Markdown:
    """Finds blocks of Docling text in the Markdown export, ignoring its punctuation and escapes."""

    def __init__(self, text):
        chars = [(c, i) for i, ch in enumerate(text) for c in unicodedata.normalize("NFKC", ch) if c.isalnum()]
        self.flat = "".join(c for c, _ in chars)
        self.where = [i for _, i in chars]

    def span(self, items):
        """Return [start, end] covering the blocks, or None."""
        keys = ["".join(c for c in i.text if c.isalnum()) for i in items]
        found = []
        for key in keys:  # text that occurs once in the report fixes the position
            at = self.flat.find(key) if len(key) > 20 else -1
            if at >= 0 and self.flat.find(key, at + 1) < 0:
                found.append((at, at + len(key)))
        if not found:
            return None
        start, end = min(found)[0], max(b for _, b in found)
        size = sum(map(len, keys))
        if keys[0]:  # then reach out to short or repeated blocks at either end
            at = self.flat.rfind(keys[0], max(0, start - size), start + len(keys[0]))
            start = min(start, at) if at >= 0 else start
        if keys[-1]:
            at = self.flat.find(keys[-1], max(start, end - len(keys[-1])), end + size)
            end = max(end, at + len(keys[-1])) if at >= 0 else end
        return [self.where[start], self.where[end - 1] + 1]


# ---------- putting them together ----------

FURNITURE = ("page_header", "page_footer", "footnote")


def _is_margin(item, height):
    """Headers, footers, page numbers and footnotes, including ones Docling labels as text."""
    return (item.label in FURNITURE or re.fullmatch(r"\W*\d{1,3}\W*", item.text) is not None
            or item.top > 0.92 * height or item.bottom < 0.07 * height
            or (item.top > 0.75 * height and re.match(r"\d{1,3}\s+\D", item.text) is not None))


def _inside(item, region):
    x, y = (item.x0 + item.x1) / 2, (item.top + item.bottom) / 2
    return region[0] - 5 <= x <= region[2] + 5 and region[1] - 3 <= y <= region[3] + 3


def split_region(region, items, open_word=None):
    """Cut a region at each box title in it. Yields (region, items, title item, title).

    open_word is the title word of a box that may be carrying on from the page before.
    """
    titles = [(i, t) for i in items for t in [read_title(i)] if t]
    titles.sort(key=lambda it: it[0].top)
    if titles:
        # "Case 1" inside "Box 3.1" is part of that box, so cut only at titles of the leading kind.
        boxes = [t for t in titles if "box" in t[1][0]]
        lead = boxes or [t for t in titles if t[1][0] == titles[0][1][0]]
        if not boxes and open_word and "box" in open_word:
            lead = []
        lead = [t for n, t in enumerate(lead) if n == 0 or t[1] != lead[n - 1][1] or t[1][1] is None]
    else:
        lead = []
    cuts = [region[1]] + [t[0].top - 2 for t in lead]
    if lead and not any(i.bottom <= lead[0][0].top + 2 and i not in (lead[0][0],) for i in items):
        cuts.pop(0)
        cuts[0] = region[1]
        heads = lead
    else:
        heads = [None] + lead
    for n, head in enumerate(heads):
        low, high = cuts[n], cuts[n + 1] if n + 1 < len(cuts) else region[3]
        part = [i for i in items if low <= (i.top + i.bottom) / 2 < high + (4 if high == region[3] else 0)
                or (n == 0 and (i.top + i.bottom) / 2 < low)]
        yield (region[0], low, region[2], high, region[4]), part, *(head or (None, None))


def find_boxes(pages, items, min_words=40):
    by_page = {}
    for item in items:
        by_page.setdefault(item.page, []).append(item)
    boxes, used, open_box, stranded = [], set(), None, None
    for page, (width, height, shapes) in pages.items():
        here = by_page.get(page, [])
        body = [i for i in here if not _is_margin(i, height)]
        regions = find_regions(width, height, shapes)
        last_open, open_box = open_box, None
        for index, region in enumerate(regions):
            # Docling sometimes takes a title at the foot of a page for a page footer.
            inner = [i for i in here if _inside(i, region) and (i.label not in FURNITURE[:2] or read_title(i))]
            if not inner:
                continue
            # A title is sometimes printed just above the outline, on one or two lines.
            if not any("box" in t[0] for i in inner for t in [read_title(i)] if t):
                above = [i for i in body if i.bottom <= region[1] + 3 and i.order not in used]
                above = sorted(above, key=lambda i: -i.bottom)[:2]
                for n, item in enumerate(above):
                    title = read_title(item)
                    if region[1] - item.bottom > 36 + 16 * n or len(item.text) > 250:
                        break
                    if title and ("box" in title[0] or not any(read_title(i) for i in inner)):
                        inner = above[n::-1] + inner
                        region = (region[0], item.top, *region[2:])
                        break
            first_on_page = region[1] < 0.3 * height and not any(i.bottom < region[1] + 3 for i in body)
            last_on_page = region[3] > 0.7 * height and not any(i.top > region[3] - 3 for i in body)
            old = last_open["regions"][-1]["bbox"] if last_open else None
            follows = (index == 0 and first_on_page and old
                       and abs(old[0] - region[0]) < 10 and abs(old[2] - region[2]) < 10)
            open_word = last_open["_title"][0] if follows and last_open["_title"] else None
            parts = list(split_region(region, inner, open_word))
            for n, (area, part, head, title) in enumerate(parts):
                used.update(i.order for i in part)
                place = {"page": page, "bbox": [round(v, 1) for v in area[:4]]}
                same = title and last_open and (
                    title == last_open["_title"] or title[0] in last_open["_inner_words"]
                    or (head and CONTINUED.search(head.text)))
                opening = clean(" ".join(i.text for i in part[:2]))
                if n == 0 and follows and (same or not title) and not NOT_A_CASE.match(opening):
                    box = last_open
                    box["regions"].append(place)
                else:
                    places = [place]
                    if n == index == 0 and first_on_page and stranded and not title:
                        # The title was the last thing on the page before, the outline starts here.
                        head, title = stranded, read_title(stranded)
                        part = [head] + part
                        used.add(head.order)
                        places.insert(0, {"page": head.page, "bbox": [
                            round(v, 1) for v in (head.x0, head.top, head.x1, head.bottom)]})
                    box = {"_title": title, "_head": head, "_items": [], "_inner_words": set(),
                           "_lines": area[4], "regions": places}
                    boxes.append(box)
                box["_items"] += part
                box["_inner_words"] |= {t[0] for i in part if i is not head for t in [read_title(i)] if t} - {
                    box["_title"][0] if box["_title"] else ""}
                open_box = box if n == len(parts) - 1 and last_on_page else None
        stranded = next((i for i in sorted(body, key=lambda i: -i.bottom)[:2]
                         if i.top > 0.6 * height and i.order not in used and read_title(i)), None)
    result = []
    for box in boxes:
        opening = box["_items"][0].text if box["_items"] else ""
        if not box["_title"]:
            words = sum(len(i.text.split()) for i in box["_items"])
            cells = sum(i.label == "cell" for i in box["_items"])
            if NOT_A_CASE.match(opening) or words < min_words or box["_lines"] > 0.2 or cells > len(box["_items"]) / 2:
                continue
        result.append(box)
    for item in items:  # titles with no outline around them
        title = read_title(item)
        if title and title[1] and item.order not in used and item.label not in FURNITURE:
            result.append({"_title": title, "_head": item, "_items": [item], "regions": [
                {"page": item.page, "bbox": None}]})
    result.sort(key=lambda b: (b["regions"][0]["page"], (b["regions"][0]["bbox"] or [0, b["_items"][0].top])[1]))
    return result


def to_records(boxes, markdown=None):
    records = []
    for box in boxes:
        parts, title, head = box["_items"], box["_title"], box["_head"]
        kind = "untitled" if not title else "numbered" if title[1] else "unnumbered"
        record = {
            "kind": kind,
            "outline": box["regions"][0]["bbox"] is not None,
            "label": title and title[0], "number": title and title[1],
            "title": head.text[:300] if head else None,
            "first_page": box["regions"][0]["page"], "last_page": box["regions"][-1]["page"],
            "regions": box["regions"],
            "docling_refs": list(dict.fromkeys(i.ref for i in parts)),
            "text": "\n".join(i.text for i in parts) if box["regions"][0]["bbox"] else None,
        }
        if markdown:
            record["markdown_span"] = markdown.span(parts)
        records.append(record)
    return records


def report(pdf_path, json_path, markdown_path=None):
    """Find the boxes in one report and return the output as a dictionary."""
    items = read_items(json.loads(Path(json_path).read_text(encoding="utf-8")))
    markdown = Markdown(Path(markdown_path).read_text(encoding="utf-8")) if markdown_path else None
    records = to_records(find_boxes(read_shapes(pdf_path), items), markdown)
    titled = sum(r["outline"] and r["kind"] != "untitled" for r in records)
    return {"pdf": Path(pdf_path).name, "titled_boxes": titled, "few_boxes": titled < 5, "boxes": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("pdf", type=Path)
    parser.add_argument("docling_json", type=Path)
    parser.add_argument("--markdown", type=Path, help="Docling Markdown, to add character positions")
    parser.add_argument("--out", type=Path, help="output JSON file (default: print to the screen)")
    args = parser.parse_args()
    result = report(args.pdf, args.docling_json, args.markdown)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        print(text)
    counts = Counter((r["kind"], "outlined" if r["outline"] else "no outline") for r in result["boxes"])
    print(", ".join(f"{n} {k} ({o})" for (k, o), n in sorted(counts.items())) or "no boxes", file=sys.stderr)


if __name__ == "__main__":
    main()
