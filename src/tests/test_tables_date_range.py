"""
test_tables_date_range.py

A date in an 837 can be one day (D8, 20250426) or a range (RD8,
20250426-20250501). The service date columns of the tables give a date either
way: for a range, its first day. Since 3.4.0 the generated 837I writes its
statement dates as a range, as the guide asks.
"""

import datetime

from x12sdk.generate import generate_837i, generate_837p
from x12sdk.tables import read_lines, to_dataframe


def _with_line_range(x12: str) -> str:
    """The first service line date of an 837P, rewritten as a five-day range."""
    segments = x12.split("~")
    for index, segment in enumerate(segments):
        if segment.lstrip().startswith("DTP*472*D8*"):
            day = segment.rsplit("*", 1)[1]
            end = (
                datetime.datetime.strptime(day, "%Y%m%d").date()
                + datetime.timedelta(days=4)
            ).strftime("%Y%m%d")
            segments[index] = segment.replace(f"D8*{day}", f"RD8*{day}-{end}")
            return "~".join(segments), datetime.datetime.strptime(day, "%Y%m%d").date()
    raise AssertionError("no DTP*472 in the generated 837P")


def test_a_statement_date_range_gives_its_first_day():
    x12 = generate_837i(seed=1)
    assert "DTP*434*RD8*" in x12
    rows = list(read_lines(x12))
    assert rows
    for row in rows:
        assert isinstance(row["claim_service_date"], datetime.date)
    first = x12.split("DTP*434*RD8*", 1)[1][:8]
    assert (
        rows[0]["claim_service_date"]
        == datetime.datetime.strptime(first, "%Y%m%d").date()
    )


def test_a_service_line_date_range_gives_its_first_day():
    x12, start = _with_line_range(generate_837p(seed=1))
    rows = list(read_lines(x12))
    dates = [row["line_service_date"] for row in rows]
    assert all(isinstance(value, datetime.date) for value in dates)
    assert start in dates


def test_a_single_date_is_unchanged():
    rows = list(read_lines(generate_837p(seed=1)))
    assert all(isinstance(row["claim_service_date"], datetime.date) for row in rows)
    assert all(isinstance(row["line_service_date"], datetime.date) for row in rows)


def test_the_dataframe_column_holds_dates():
    frame = to_dataframe(generate_837i(seed=2))
    assert all(
        isinstance(value, datetime.date) for value in frame["claim_service_date"]
    )
