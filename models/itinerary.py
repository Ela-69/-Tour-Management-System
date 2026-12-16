"""Lớp thành phần DayPlan và Itinerary thể hiện quan hệ Composition với TourPackage."""

from __future__ import annotations

from typing import Any

from utils.exceptions import NotFoundError, ValidationError
from utils.validators import validate_non_empty, validate_positive_int


class DayPlan:
    """Kế hoạch hoạt động cho một ngày cụ thể trong lịch trình tour."""

    def __init__(
        self,
        day_number: int,
        title: str,
        activities: list[str] | None = None,
    ) -> None:
        self.day_number = validate_positive_int(day_number, "Số thứ tự ngày")
        self.title = validate_non_empty(title, "Tiêu đề ngày")
        self._activities: list[str] = [
            act.strip() for act in (activities or []) if isinstance(act, str) and act.strip()
        ]

    @property
    def activities(self) -> list[str]:
        """Trả về bản sao danh sách hoạt động trong ngày để đảm bảo tính đóng gói."""
        return list(self._activities)

    def add_activity(self, activity: str) -> None:
        """Thêm một hoạt động mới vào lịch trình trong ngày."""
        cleaned = validate_non_empty(activity, "Hoạt động")
        self._activities.append(cleaned)

    def to_dict(self) -> dict[str, Any]:
        """Chuyển đổi DayPlan sang dictionary để lưu JSON."""
        return {
            "day_number": self.day_number,
            "title": self.title,
            "activities": list(self._activities),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DayPlan:
        """Khởi tạo đối tượng DayPlan từ dictionary JSON."""
        return cls(
            day_number=int(data["day_number"]),
            title=str(data["title"]),
            activities=list(data.get("activities", [])),
        )

    def __str__(self) -> str:
        acts = ", ".join(self._activities) if self._activities else "Chưa có hoạt động"
        return f"Ngày {self.day_number}: {self.title} ({acts})"


class Itinerary:
    """Lịch trình tổng hợp theo từng ngày (Composition bên trong TourPackage)."""

    def __init__(self, days: list[DayPlan] | None = None) -> None:
        self._days: list[DayPlan] = []
        if days:
            for day in days:
                self.add_day(day)

    @property
    def days(self) -> list[DayPlan]:
        """Trả về danh sách các DayPlan đã sắp xếp theo thứ tự ngày."""
        return sorted(self._days, key=lambda d: d.day_number)

    def total_days(self) -> int:
        """Trả về tổng số ngày đã lên lịch trình."""
        return len(self._days)

    def get_day(self, day_number: int) -> DayPlan | None:
        """Tìm DayPlan theo số thứ tự ngày; trả về None nếu chưa có."""
        for day in self._days:
            if day.day_number == day_number:
                return day
        return None

    def add_day(self, day: DayPlan) -> None:
        """Thêm một ngày mới vào lịch trình; báo lỗi nếu trùng số thứ tự ngày."""
        if self.get_day(day.day_number) is not None:
            raise ValidationError(f"Ngày số {day.day_number} đã tồn tại trong lịch trình.")
        self._days.append(day)
        self._days.sort(key=lambda d: d.day_number)

    def update_day(
        self,
        day_number: int,
        title: str | None = None,
        activities: list[str] | None = None,
    ) -> DayPlan:
        """Cập nhật tiêu đề hoặc danh sách hoạt động của một ngày trong lịch trình."""
        existing = self.get_day(day_number)
        if existing is None:
            raise NotFoundError(f"Không tìm thấy ngày số {day_number} trong lịch trình.")
        if title is not None:
            existing.title = validate_non_empty(title, "Tiêu đề ngày")
        if activities is not None:
            existing._activities = [
                act.strip() for act in activities if isinstance(act, str) and act.strip()
            ]
        return existing

    def remove_day(self, day_number: int) -> None:
        """Xóa một ngày khỏi lịch trình theo số thứ tự ngày."""
        existing = self.get_day(day_number)
        if existing is None:
            raise NotFoundError(f"Không tìm thấy ngày số {day_number} để xóa.")
        self._days.remove(existing)

    def to_dict(self) -> dict[str, Any]:
        """Chuyển đổi đệ quy Itinerary và danh sách DayPlan sang dictionary."""
        return {
            "days": [day.to_dict() for day in self.days],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Itinerary:
        """Khởi tạo đối tượng Itinerary từ dictionary JSON."""
        if not data:
            return cls()
        raw_days = data.get("days", [])
        days = [DayPlan.from_dict(item) for item in raw_days]
        return cls(days=days)
