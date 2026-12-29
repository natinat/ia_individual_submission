"""Build the follow-up citation annotation sheet (R-025) from the experiment-v1 review items.

One row per statement and cited publication, in an order shuffled with the
recorded seed. The sheet shows no system names, judge labels or earlier support
scores, and uses new item IDs; the key maps them back. No API calls.
Run from the repository root:
    .venv/bin/python reports/make_citation_sheet.py
"""
import datetime, hashlib, json, random
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
ITEMS = ROOT / "evidence" / "experiment-v1" / "review" / "review_items.json"
OUT = ROOT / "reports" / "experiment-v1-citation-review"
SEED = 20261220  # the experiment's recorded sampling seed (ADR-003)

items = json.loads(ITEMS.read_text(encoding="utf-8"))
rows = [(s, c) for s in items["statements"] for c in s["citations"]]
random.Random(SEED).shuffle(rows)

INSTRUCTIONS = [
    "How to fill in this sheet",
    "",
    "Each row is one statement from a research report and ONE publication it cites.",
    "Read the statement and that publication's abstract, and judge the publication on its own abstract:",
    "",
    "- Relevant: the publication supports at least one part of the statement.",
    "- Irrelevant: the publication supports no part of the statement.",
    "",
    "Choose Relevant or Irrelevant in the 'relevance' column. A justification is required for Irrelevant",
    "and optional for Relevant.",
    "",
    "Judge each row on its own. The same statement appears in several rows when it cites several",
    "publications; the rows are in random order. Do not try to work out which system wrote a statement.",
]

book = Workbook()
guide = book.active
guide.title = "Instructions"
for i, line in enumerate(INSTRUCTIONS, 1):
    guide.cell(i, 1, line)
guide.column_dimensions["A"].width = 110

sheet = book.create_sheet("Citations")
header = ["item_id", "research_question", "statement", "publication_title", "year", "abstract",
          "relevance", "justification"]
sheet.append(header)
key = []
for n, (s, c) in enumerate(rows, 1):
    item_id = f"C{n:03d}"
    sheet.append([item_id, s["research_question"], s["statement"], c["title"], c["year"], c["abstract"], None, None])
    key.append({"item_id": item_id, "statement_item_id": s["item_id"], "statement_type": s["statement_type"],
                "publication_id": c["publication_id"]})
for cell in sheet[1]:
    cell.font = Font(bold=True)
for col, width in zip("ABCDEFGH", (8, 30, 60, 40, 6, 90, 12, 40)):
    sheet.column_dimensions[col].width = width
for row in sheet.iter_rows(min_row=2):
    for cell in row:
        cell.alignment = Alignment(wrap_text=True, vertical="top")
sheet.freeze_panes = "B2"
choice = DataValidation(type="list", formula1='"Relevant,Irrelevant"', allow_blank=True)
sheet.add_data_validation(choice)
choice.add(f"G2:G{len(rows) + 1}")

OUT.mkdir(parents=True, exist_ok=True)
sheet_path = OUT / "citation_sheet.xlsx"
if sheet_path.exists():
    raise SystemExit(f"{sheet_path} already exists; the sheet is generated once.")
book.save(sheet_path)
meta = {"format": 1, "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "seed": SEED, "source_items": "evidence/experiment-v1/review/review_items.json",
        "source_items_sha256": hashlib.sha256(ITEMS.read_bytes()).hexdigest(),
        "sheet_sha256": hashlib.sha256(sheet_path.read_bytes()).hexdigest(),
        "rows": len(rows), "statements": len(items["statements"])}
(OUT / "citation_key.json").write_text(json.dumps({**meta, "key": key}, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
print(f"Citation sheet: reports/experiment-v1-citation-review/citation_sheet.xlsx ({len(rows)} rows, "
      f"{len(items['statements'])} statements)")
print("Key (keep away from the reviewer): reports/experiment-v1-citation-review/citation_key.json")
