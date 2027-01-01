"""Build tests/fixtures/amfi_history_sample.txt: one real month of AMFI history, trimmed to a
few schemes but keeping the header, category and AMC lines the parser relies on."""
import re
from pathlib import Path

import requests

from ingestion.amfi_pipeline import HISTORY_URL

FUNDS = ["Parag Parikh Flexi Cap", "HDFC Liquid Fund", "SBI Small Cap Fund"]   # all plans of each
DATA_ROW = re.compile(r"^\d+;")

params = {"frmdt": "01-Dec-2025", "todt": "31-Dec-2025"}
resp = requests.get(HISTORY_URL, params=params, timeout=180)
resp.raise_for_status()
resp.encoding = "utf-8"
lines = resp.text.splitlines()

CATEGORY = re.compile(r"^(.*?schemes?)\s*\(\s*(.*?)\s*\)$", re.IGNORECASE)   # same shape as the parser's
out, category, amc, block_written = [lines[0]], None, None, None
for line in lines[1:]:
    text = line.strip()
    if not DATA_ROW.match(line):
        if text and CATEGORY.match(text):
            category = text
        elif text:
            amc = text
        continue
    name = line.split(";")[1].lower()
    if any(f.lower() in name for f in FUNDS):
        if block_written != (category, amc):
            out += ["", category, "", amc, ""]
            block_written = (category, amc)
        out.append(line)

path = Path("tests/fixtures/amfi_history_sample.txt")
path.write_text("\n".join(out) + "\n", encoding="utf-8")
rows = [l for l in out if DATA_ROW.match(l)]
print(f"{path}: {len(rows)} NAV rows, {len({l.split(';')[0] for l in rows})} schemes, {path.stat().st_size / 1024:.1f} KB")
