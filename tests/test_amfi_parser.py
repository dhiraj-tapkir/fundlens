import pytest

from ingestion.amfi_parser import parse_history

SAMPLE = (
    "Scheme Code;NAV Name;Plan;Option;ISIN Div Payout/ISIN Growth;ISIN Div Reinvestment;Net Asset Value;Date\r\n"
    " \r\n"
    "Open Ended Schemes ( Equity Scheme - Multi Cap Fund )\r\n"
    "360 ONE Mutual Fund\r\n"
    "120001;Demo Fund-Direct Growth;Direct Plan;GROWTH;INF000001;;10.50;02-Nov-2026\r\n"
    "120002;Demo Fund-Regular Growth;Regular Plan;GROWTH;INF000002;-;10.10;02-Nov-2026\r\n"
)


def test_rows_inherit_category_and_fund_house():
    rows = list(parse_history(SAMPLE))
    assert len(rows) == 2
    assert rows[0]["amc"] == "360 ONE Mutual Fund"
    assert rows[0]["category"] == "Equity Scheme - Multi Cap Fund"
    assert rows[0]["scheme_type"] == "Open Ended Schemes"


def test_empty_and_dash_become_none_and_crlf_is_gone():
    rows = list(parse_history(SAMPLE))
    assert rows[0]["isin_reinvest"] is None
    assert rows[1]["isin_reinvest"] is None
    assert rows[1]["nav_date"] == "02-Nov-2026"


def test_wrong_field_count_fails_loudly():
    with pytest.raises(ValueError):
        list(parse_history("120003;only;three fields\r\n"))
