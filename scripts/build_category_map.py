"""Draft transform/seeds/category_map.csv from the category labels in dim_scheme.

Rules: keep the part after the first " - ", tidy spacing and apostrophes, and derive the
asset class from the prefix. Rows the rules cannot decide are printed for a human to review.
"""
import csv
import re
from collections import defaultdict

import duckdb

# Same SEBI category under different names: merge into the current name.
SYNONYMS = {
    "Childrens' Fund": "Children's Fund",
    "Balanced Advantage Fund/ Dynamic Asset Allocation": "Balanced Advantage / Dynamic Asset Allocation",
    "Dynamic Asset Allocation or Balanced Advantage": "Balanced Advantage / Dynamic Asset Allocation",
    "Banking and PSU Debt Fund": "Banking and PSU Fund", "ELSS- Tax Saver Fund": "ELSS",
    "Equity Savings": "Equity Savings Fund", "Floating Interest Rates Fund": "Floater Fund",
    "Floating Rate": "Floater Fund", "Fund of Funds Scheme (Domestic)": "FoF Domestic",
    "Domestic": "FoF Domestic", "Fund of Funds investing overseas": "FoF Overseas",
    "Overseas": "FoF Overseas", "GOLD ETFs": "Gold ETF", "Gilt": "Gilt Fund",
    "Liquid": "Liquid Fund", "Money Market": "Money Market Fund", "Dynamic Bond": "Dynamic Bond Fund",
    "Multi Asset Allocation": "Multi Asset Allocation Fund", "Other ETF": "Other ETFs",
    "Sectoral Fund": "Sectoral/Thematic Fund", "Thematic Fund": "Sectoral/Thematic Fund",
    "Sectoral/ Thematic": "Sectoral/Thematic Fund",
}
# Pre-2018 categories with no exact modern equivalent (different duration rules): keep, but mark.
LEGACY = {"Short Term Fund", "Medium Term Fund", "Long Term Fund", "Ultra Short Term Fund",
          "Medium to Long Term Fund", "Ultra Short to Short Term Fund", "Dynamic Term Fund",
          "Income", "Growth", "Balanced", "Debt Funds", "Equity Funds", "Other Debt Scheme"}
FORCE_CLASS = {"Sectoral/Thematic Fund": "Equity", "Floater Fund": "Debt"}   # post-2017 sectoral funds are equity by definition
CLASS_RULES = [("equity|elss", "Equity"), ("debt|income", "Debt"), ("hybrid", "Hybrid"),
               ("solution|retirement|children", "Solution Oriented")]

def split(raw):
    prefix, _, sub = raw.partition(" - ") if " - " in raw else ("", "", raw)
    sub = re.sub(r"\s+", " ", sub.replace("’", "'").replace("*", "")).strip()
    sub = SYNONYMS.get(sub, sub)
    return prefix, f"Legacy - {sub}" if sub in LEGACY else sub

def asset_class(prefix, sub):
    if sub in FORCE_CLASS:
        return FORCE_CLASS[sub]
    text = (prefix or sub).lower()
    return next((cls for pattern, cls in CLASS_RULES if re.search(pattern, text)), "Other")

con = duckdb.connect("data/warehouse.duckdb", read_only=True)
raws = [r[0] for r in con.sql("select distinct category from dim_scheme where category is not null order by 1").fetchall()]
rows = [(raw, *reversed(split(raw))) for raw in raws]            # (raw, sub, prefix)
rows = [(raw, sub, asset_class(prefix, sub)) for raw, sub, prefix in rows]

classes = defaultdict(set)
for _, sub, cls in rows:
    classes[sub].add(cls)
# A bare label ("Liquid") has no prefix, so it falls back to "Other". If the category's other
# variants agree on one real class, that class wins.
for sub, found in list(classes.items()):
    real = found - {"Other"}
    if len(real) == 1 and "Other" in found:
        cls = next(iter(real))
        rows = [(r, s_, cls if s_ == sub else c) for r, s_, c in rows]
        classes[sub] = {cls}
with open("transform/seeds/category_map.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["raw_category", "category", "asset_class"])
    w.writerows(sorted(rows))

print(f"{len(raws)} raw labels -> {len(classes)} clean categories")
print("REVIEW (same category, different asset classes):")
for raw, sub, cls in sorted(rows):
    if len(classes[sub]) > 1:
        print(f"  {cls:<17} {sub:<32} <- {raw}")
print("ALL CLEAN CATEGORIES:", ", ".join(sorted(classes)))
