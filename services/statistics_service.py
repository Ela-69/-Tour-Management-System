import csv
from datetime import date
from pathlib import Path
from typing import Any

from models.enums import BookingStatus
from utils.validators import validate_date, validate_date_range


class StatisticsService:
    def __init__(self, booking_repo: Any, tour_repo: Any) -> None:
        self._booking_repo = booking_repo
        self._tour_repo = tour_repo

    def _parse_range(
        self,
        start_date: date | str | None,
        end_date: date | str | None,
    ) -> tuple[date | None, date | None]:
        start = validate_date(start_date, "Từ ngày") if start_date else None
        end = validate_date(end_date, "Đến ngày") if end_date else None
        if start is not None and end is not None:
            validate_date_range(start, end, allow_equal=True)
        return start, end

    def _in_range(
        self,
        target: date | None,
        start: date | None,
        end: date | None,
    ) -> bool:
        if start is None and end is None:
            return True
        if target is None:
            return False
        if start is not None and target < start:
            return False
        if end is not None and target > end:
            return False
        return True

    def total_revenue(self) -> int:
        # Doanh thu thực giữ gồm cả khoản phạt hủy (ví dụ hoàn 50% giữ lại 50%)
        return sum(b.paid_amount() - b.refunded for b in self._booking_repo.get_all())

    def summary(
        self,
        start_date: date | str | None = None,
        end_date: date | str | None = None,
    ) -> dict[str, Any]:
        start, end = self._parse_range(start_date, end_date)
        tours = {t.id: t for t in self._tour_repo.get_all()}
        bookings = []
        for b in self._booking_repo.get_all():
            tour = tours.get(b.tour_id)
            tour_start = tour.start_date if tour else None
            if self._in_range(tour_start, start, end):
                bookings.append(b)

        active = [b for b in bookings if b.status != BookingStatus.CANCELLED]
        cancelled = [b for b in bookings if b.status == BookingStatus.CANCELLED]
        total_paid = sum(b.paid_amount() for b in bookings)
        total_refunded = sum(b.refunded for b in bookings)
        return {
            "total_tours": sum(
                1 for t in tours.values() if self._in_range(t.start_date, start, end)
            ),
            "total_bookings": len(bookings),
            "active_bookings": len(active),
            "cancelled_bookings": len(cancelled),
            "total_guests": sum(b.num_people for b in active),
            "total_paid": total_paid,
            "total_refunded": total_refunded,
            "net_revenue": total_paid - total_refunded,
        }

    def revenue_by_tour(
        self,
        start_date: date | str | None = None,
        end_date: date | str | None = None,
    ) -> list[dict[str, Any]]:
        start, end = self._parse_range(start_date, end_date)
        tours = {t.id: t for t in self._tour_repo.get_all()}
        buckets: dict[str, dict[str, Any]] = {}

        for b in self._booking_repo.get_all():
            tour = tours.get(b.tour_id)
            tour_start = tour.start_date if tour else None
            if not self._in_range(tour_start, start, end):
                continue

            entry = buckets.setdefault(
                b.tour_id,
                {
                    "tour_id": b.tour_id,
                    "tour_name": tour.name if tour else "(Tour đã xóa)",
                    "destination": tour.destination if tour else "N/A",
                    "start_date": tour_start.isoformat() if tour_start else "N/A",
                    "booking_count": 0,
                    "cancelled_count": 0,
                    "total_guests": 0,
                    "refunded_total": 0,
                    "revenue": 0,
                },
            )
            if b.status == BookingStatus.CANCELLED:
                entry["cancelled_count"] += 1
            else:
                entry["booking_count"] += 1
                entry["total_guests"] += b.num_people
            entry["refunded_total"] += b.refunded
            entry["revenue"] += b.paid_amount() - b.refunded

        return sorted(buckets.values(), key=lambda row: row["revenue"], reverse=True)

    def revenue_by_month(self, year: int | None = None) -> list[dict[str, Any]]:
        tours = {t.id: t for t in self._tour_repo.get_all()}
        buckets: dict[str, dict[str, Any]] = {}

        for b in self._booking_repo.get_all():
            tour = tours.get(b.tour_id)
            if tour is None:
                continue
            if year is not None and tour.start_date.year != year:
                continue

            month_key = tour.start_date.strftime("%Y-%m")
            entry = buckets.setdefault(
                month_key,
                {
                    "month": month_key,
                    "booking_count": 0,
                    "cancelled_count": 0,
                    "total_guests": 0,
                    "refunded_total": 0,
                    "revenue": 0,
                },
            )
            if b.status == BookingStatus.CANCELLED:
                entry["cancelled_count"] += 1
            else:
                entry["booking_count"] += 1
                entry["total_guests"] += b.num_people
            entry["refunded_total"] += b.refunded
            entry["revenue"] += b.paid_amount() - b.refunded

        return sorted(buckets.values(), key=lambda row: row["month"])

    def export_report_csv(
        self,
        output_path: Path | str,
        start_date: date | str | None = None,
        end_date: date | str | None = None,
    ) -> Path:
        rows = self.revenue_by_tour(start_date=start_date, end_date=end_date)
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        headers = [
            "tour_id",
            "tour_name",
            "destination",
            "start_date",
            "booking_count",
            "cancelled_count",
            "total_guests",
            "refunded_total",
            "revenue",
        ]
        # Dùng utf-8-sig để Excel trên Windows hiển thị đúng tiếng Việt có dấu
        with dest.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)
        return dest
