"""Turn AMFI NAV report text into flat rows with category and fund house attached."""
import re

DATA_ROW = re.compile(r"^\d+;")
CATEGORY = re.compile(r"^(.*?schemes?)\s*\(\s*(.*?)\s*\)$", re.IGNORECASE)


def _clean(value):
    value = value.strip()
    return None if value in ("", "-") else value


def parse_history(text):
    """Yield one dict per NAV row from the history report format."""
    scheme_type = category = amc = None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("Scheme Code"):
            continue
        if DATA_ROW.match(line):
            parts = line.split(";")
            if len(parts) != 8:
                raise ValueError(f"expected 8 fields, got {len(parts)}: {line}")
            code, name, plan, option, isin_g, isin_r, nav, nav_date = map(_clean, parts)
            yield {
                "scheme_code": int(code), "scheme_name": name, "plan": plan,
                "option": option, "isin_growth": isin_g, "isin_reinvest": isin_r,
                "nav": nav, "nav_date": nav_date,
                "scheme_type": scheme_type, "category": category, "amc": amc,
            }
        elif match := CATEGORY.match(line):
            scheme_type, category = match.group(1), match.group(2)
        else:
            amc = line
