from datetime import date, datetime
from typing import Any, Sequence

from tabulate import tabulate


def format_vnd(amount: int) -> str:
    return f"{int(amount):,} VND"


def format_date(value: date | datetime | str | None) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def format_table(
    rows: Sequence[Sequence[Any]],
    headers: Sequence[str],
    empty_message: str = "Chưa có dữ liệu.",
) -> str:
    if not rows:
        return empty_message
    return tabulate(rows, headers=headers, tablefmt="grid")


def print_table(
    rows: Sequence[Sequence[Any]],
    headers: Sequence[str],
    empty_message: str = "Chưa có dữ liệu.",
) -> None:
    print(format_table(rows, headers, empty_message=empty_message))
