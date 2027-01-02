#!/usr/bin/env python3
"""Sort the boxes found by find_boxes.py into case studies and everything else.

Reads one or more output files of find_boxes.py and writes a copy of each with
three fields added to every box:

    "case"       "yes", "no" or "review" (a person should decide)
    "case_why"   the signs that were counted, so the answer can be checked
    "continues"  position in the list of the box this one carries on from, or null

    python scripts/sort_boxes.py data/boxes/*.json --out data/cases

A case study here means text that tells what happened in at least one specific
matter: a suspect, a company, a request, a sanction. Boxes that explain a law,
describe a programme, list findings or show a chart are not. Fixed rules, no AI
and no network calls. The words are English, so other languages need new lists.

The output contains report text, so write it to a folder Git ignores (data/).
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"

# Signs that a text tells a story about one matter. Each counts once per distinct wording.
EVENT = re.compile(
    r"\b(arrested|charged|convicted|sentenced|indicted|prosecuted|acquitted|extradited|detained|apprehended|"
    r"intercepted|seized|confiscated|forfeited|restrained|froze|frozen|repatriated|defrauded|embezzled|misappropriated|"
    r"laundered|transferred|withdrawn|withdrew|deposited|purchased|bought|sold|smuggled|stopped|searched|travell?ed|"
    r"fined|revoked|rejected|refused|suspended|dismissed|opened|initiated|launched|triggered|disseminated|"
    r"submitted|filed|requested|contacted|informed|notified|discovered|found|revealed|detected|concluded|"
    r"received|sent|sought|obtained|ordered|pleaded|pled|admitted|recruited|asked|approached|analy[sz]ed|intervened|assisted)\b", re.I)
ACTOR = re.compile(
    r"\b(?:the|a|an|two|three|four|five|both|one|main|several|these|their|his|her|said|foreign|convicted|accused)\s+(?:\w+\s+)?"
    r"(suspects?|defendants?|accused|perpetrators?|offenders?|victims?|fraudsters?|appellants?|respondents?|"
    r"individuals?|nationals?|citizens?|couple|passengers?|travell?ers?|driver|applicants?|account\s?holders?|"
    r"wife|husband|brother|spouses?|syndicate|ringleader|vessel|vehicle)\b"
    r"|\b((?:mr|mrs|ms)\.?\s+[a-z]+)\b"
    r"|\b((?:person|individual|suspect|company|bank|entity|subject|country|client|customer|firm|tcsp|vasp)\s+"
    r"[\"'“‘]?[A-Z]{1,3}[\"'”’]?)(?![\w'])", re.I)
NAMED = re.compile(
    r"\boperation\s+[\"'“‘]?[A-Z]\w+|\b[A-Z][\w.]+\s+(?:v|vs|V|VS|Vs)\.?\s+[A-Z]\w+|"
    r"\b[\"'“‘]?[A-Z][\w\-]+[\"'”’]?\s+(?:case|Case|CASE|affair)\b")
DATE = re.compile(
    rf"\b(?:\d{{1,2}}\s?(?:st|nd|rd|th)?\s+(?:of\s+)?{MONTH},?\s+\d{{4}}|{MONTH}\s+\d{{1,2}}\s?(?:st|nd|rd|th)?,?\s+\d{{4}}|"
    rf"{MONTH}\s+\d{{4}}|\d{{1,2}}[./]\d{{1,2}}[./]\d{{4}}|(?:in|since|between|during|early|late|mid)[\s\-]+(?:19|20)\d\d)\b", re.I)
MONEY = re.compile(
    r"(?:\b[A-Z]{3}|US\s?\$|[$€£¥₦])\s?~?\d[\d.,\s]*(?:\s?(?:million|billion|bln|mln|thousand))?|"
    r"\b\d[\d.,]*\s?(?:million\s|billion\s)?(?:euros?|dollars?|EUR|USD|pounds)\b")
STORY_TITLE = re.compile(
    r"\bcase\b(?!\s*(?:management|law\b|load|handling|by[\s\-]case|box|priorit))|\bcase\s?stud|\bcase\s?example|(?<![\w\-])operation\s+\W?(?-i:[A-Z])|"
    r"\b(?:v|vs)\.?\s+(?-i:[A-Z])|\bextradition\s+(?:of|request)|\binvestigation\s+(?:of|into)|\bconviction", re.I)
# A line inside the text that opens a case: "Case study 2: ...", "Example A".
INNER_CASE = re.compile(r"(?:^|\n)\W*(?:case(?:\s?(?:study|example))?|example)\s*(?:no\.?\s*)?(?:\d{1,2}|[A-H]|one|two)\b", re.I)
PLAIN_CASE = re.compile(r"^\W*(?:(?:text|case)?\s?box|case[\s\-]?(?:stud(?:y|ies)|examples?|number|no))?[\W\d]*$", re.I)

# Signs that a text explains, lists or recommends.
GENERAL = re.compile(
    r"\b(should|shall|must|may|aims?\s+to|is\s+responsible|are\s+responsible|are\s+required|is\s+required|"
    r"in\s+general|generally|overall|effectiveness|framework|understanding|strategy|measures|guidance|"
    r"legislation|objectives?|co-?ordination|recommendations?|compliance\s+with|supervisors|competent\s+authorities|"
    r"authorities\s+have|sectors?|resources|priorit\w+|statistics|typolog\w+|programmes?)\b", re.I)
FINDINGS = re.compile(
    r"^\W*(?:[\d.]+\s*)?(?:[A-E]\W\s*)?(?:key\s+findings?|main\s+findings?|priority\s+actions?|document\s+language|"
    r"the\s+(?:relevant\s+)?immediate\s+outcome)|relevant\s+immediate\s+outcomes?\s+considered|"
    r"this\s+(?:evaluation|report)\s+(?:was\s+conducted|presents|summari[sz]es)|"
    r"(?:^|\n)\W*(?:[A-E]\W\s*)?key\s+findings\b|priority\s+actions\s+(?:for|recommended)|"
    r"(?:is|as)\s+a\s+(?:member|regionally)[\w\s\-]*(?:financial\s+action|intergovernmental)", re.I)

SUMMARY_PAGES = 15  # untitled panels this early are the executive summary


def distinct(pattern, text):
    return {re.sub(r"\s+", " ", next((g for g in m.groups() if g), m.group())).lower()
            for m in pattern.finditer(text)}


def signs(text):
    """Count story signs and explaining signs in a text."""
    words = len(text.split())
    numbers = len(re.findall(r"(?:^|\n)[\W\d]+(?=\n|$)", text))
    general = len(GENERAL.findall(text))
    return {
        "words": words,
        "events": len(distinct(EVENT, text)),
        "actors": len(distinct(ACTOR, text)),
        "named": len(distinct(NAMED, text)),
        "dates": len(distinct(DATE, text)),
        "money": len(distinct(MONEY, text)),
        "general_per_100": round(100 * general / max(words, 1), 1),
        "number_lines": round(numbers / (text.count("\n") + 1), 2),
    }


def heading(box):
    """The title, or for an untitled panel a short first line without a full stop."""
    if box["title"]:
        return box["title"]
    first = (box["text"] or "").split("\n")[0]
    return first if len(first.split()) <= 25 and not first.rstrip().endswith((".", ";")) else ""


def sort_box(box):
    """Return (answer, reasons)."""
    text = box["text"]
    if not box["outline"] or not text:
        return "review", {"reason": "title without an outline, so its text is not known"}
    found = signs(text)
    titled, head = box["kind"] != "untitled", heading(box)
    said = bool(STORY_TITLE.search(head)) or (titled and box["label"] != "box" and bool(PLAIN_CASE.match(head)))
    said = said or INNER_CASE.search(text) is not None
    found["case_in_title"] = said
    # Long texts mention more of everything, so story signs are judged against length too.
    story = (min(found["events"], 6) + min(found["actors"], 5) + 2 * min(found["named"], 1)
             + min(found["dates"], 3) + min(found["money"], 2))
    acts = found["events"] + found["actors"]
    found["story"] = story
    found["story_per_100"] = round(100 * story / max(found["words"], 1), 1)
    general = found["general_per_100"]
    if not titled and (FINDINGS.search(text[:1500]) or box["first_page"] <= SUMMARY_PAGES):
        return "no", {"reason": "findings, recommendations or front matter", **found}
    if found["number_lines"] > 0.5:
        return "no", {"reason": "mostly numbers, such as a chart", **found}
    dense = found["story_per_100"]
    if titled:
        if said and story >= 2:
            return "yes", found
        if (story >= 5 and acts >= 3 and general < 5) or (story >= 3 and acts >= 2 and dense >= 2 and general < 1):
            return "yes", found
        # Better to ask about a box that is not a case than to lose one that is.
        return ("review" if said or story >= 2 or (acts and general < 1) else "no"), found
    if said and story >= 2 and general < 2:
        return "yes", found
    if story >= 5 and acts >= 3 and dense >= 2 and general < 2:
        return "yes", found
    if story >= 4 and acts >= 2 and dense >= 3 and general < 1:
        return "yes", found
    if story >= 3 and dense >= 1.5 and general < 3.5:
        return "review", found
    return ("review" if said and story else "no"), found


def carries_on(box, before):
    """True if an untitled panel looks like the rest of the box before it."""
    if box["kind"] != "untitled" or not before["outline"] or not before["text"] or not box["text"]:
        return False
    if not 0 <= box["first_page"] - before["last_page"] <= 1:
        return False
    starts_midway = re.match(r"\W*[a-z]", box["text"]) is not None
    stopped_short = not re.search(r"[.!?:;][\"'”’)\]\d\s]*$", before["text"])
    return starts_midway or (stopped_short and box["first_page"] > before["last_page"] and not heading(box))


def sort_report(report):
    """Add the three fields to every box of one report, in place."""
    boxes = report["boxes"]
    for n, box in enumerate(boxes):
        box["case"], box["case_why"] = sort_box(box)
        box["continues"] = None
        if n and carries_on(box, boxes[n - 1]):
            box["continues"] = n - 1
            # The rest of a case is part of that case, however little of it there is.
            if boxes[n - 1]["case"] == "yes" and box["case"] != "yes":
                box["case"] = "review"
    report["cases"] = sum(b["case"] == "yes" and b["continues"] is None for b in boxes)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("boxes", type=Path, nargs="+", help="output files of find_boxes.py")
    parser.add_argument("--out", type=Path, required=True, help="folder for the sorted copies")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    totals = Counter()
    for path in args.boxes:
        if (args.out / path.name).resolve() == path.resolve():
            parser.error("--out must not be the folder the input is in")
        report = sort_report(json.loads(path.read_text(encoding="utf-8")))
        (args.out / path.name).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        totals.update((b["kind"] if b["outline"] else "no outline", b["case"]) for b in report["boxes"])
    for (kind, answer), n in sorted(totals.items()):
        print(f"{kind:12}{answer:8}{n}")


if __name__ == "__main__":
    main()
