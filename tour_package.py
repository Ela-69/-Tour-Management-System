"""Lớp lõi nghiệp vụ TourPackage đại diện cho một chuyến khởi hành cụ thể."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from models.enums import TourStatus
from models.itinerary import Itinerary
from utils.exceptions import ValidationError
from utils.validators import (
    validate_date,
    validate_date_range,
    validate_non_empty,
    validate_positive_int,
)

if TYPE_CHECKING:
    from models.base_partner import BasePartner


class TourPackage:
    """Thực thể gói tour du lịch (mỗi TourPackage là một chuyến khởi hành cụ thể)."""

    def __init__(
        self,
        id: str,
        name: str,
        destination: str,
        start_date: date | str,
        end_date: date | str,
        base_price: int,
        max_capacity: int,
        itinerary: Itinerary | None = None,
        guide_id: str | None = None,
        partner_ids: list[str] | None = None,
    ) -> None:
        self._id = validate_non_empty(id, "Mã tour")
        self.name = validate_non_empty(name, "Tên tour")
        self.destination = validate_non_empty(destination, "Điểm đến")

        parsed_start = validate_date(start_date, "Ngày khởi hành")
        parsed_end = validate_date(end_date, "Ngày về")
        validate_date_range(parsed_start, parsed_end, allow_equal=False)

        self._start_date = parsed_start
        self._end_date = parsed_end
        self._base_price = validate_positive_int(base_price, "Giá cơ bản/người")
        self._max_capacity = validate_positive_int(max_capacity, "Số chỗ tối đa")
        self._itinerary: Itinerary = itinerary if itinerary is not None else Itinerary()
        self._guide_id: str | None = guide_id
        self._partner_ids: list[str] = list(dict.fromkeys(partner_ids or []))

    @property
    def id(self) -> str:
        return self._id

    @property
    def start_date(self) -> date:
        return self._start_date

    @property
    def end_date(self) -> date:
        return self._end_date

    def update_dates(self, start_date: date | str, end_date: date | str) -> None:
        """Cập nhật ngày đi và ngày về kèm kiểm tra ràng buộc."""
        parsed_start = validate_date(start_date, "Ngày khởi hành")
        parsed_end = validate_date(end_date, "Ngày về")
        validate_date_range(parsed_start, parsed_end, allow_equal=False)
        self._start_date = parsed_start
        self._end_date = parsed_end

    @property
    def base_price(self) -> int:
        return self._base_price

    @base_price.setter
    def base_price(self, value: int) -> None:
        self._base_price = validate_positive_int(value, "Giá cơ bản/người")

    @property
    def max_capacity(self) -> int:
        return self._max_capacity

    @max_capacity.setter
    def max_capacity(self, value: int) -> None:
        self._max_capacity = validate_positive_int(value, "Số chỗ tối đa")

    @property
    def itinerary(self) -> Itinerary:
        return self._itinerary

    @property
    def guide_id(self) -> str | None:
        return self._guide_id

    @property
    def partner_ids(self) -> list[str]:
        return list(self._partner_ids)

    def nights(self) -> int:
        """Tính số đêm của chuyến đi."""
        return (self._end_date - self._start_date).days

    def duration_days(self) -> int:
        """Tính tổng số ngày của chuyến đi (số đêm + 1)."""
        return self.nights() + 1

    def available_seats(self, booked_seats: int = 0) -> int:
        """Tính số chỗ trống còn lại dựa trên tổng số khách đã đặt chưa hủy."""
        if booked_seats < 0:
            raise ValidationError("Số chỗ đã đặt không thể âm.")
        return max(0, self._max_capacity - booked_seats)

    def get_status(
        self, booked_seats: int = 0, today: date | None = None
    ) -> TourStatus:
        """Xác định trạng thái động của tour theo ngày hiện tại và số chỗ đã đặt."""
        current_date = today if today is not None else date.today()
        if current_date >= self._start_date:
            return TourStatus.DEPARTED
        if booked_seats >= self._max_capacity:
            return TourStatus.FULL
        return TourStatus.OPEN

    @property
    def status(self) -> TourStatus:
        """Thuộc tính trạng thái mặc định của tour (khi chưa truyền số chỗ đã đặt)."""
        return self.get_status(booked_seats=0)

    def calculate_price(
        self, num_people: int, partners: list[BasePartner] | None = None
    ) -> int:
        """Tính tổng giá booking cho num_people khách bằng cách gọi đa hình calculate_cost."""
        valid_people = validate_positive_int(num_people, "Số người")
        nights = self.nights()
        partner_cost = sum(
            partner.calculate_cost(valid_people, nights)
            for partner in (partners or [])
        )
        return (self._base_price * valid_people) + partner_cost

    def assign_guide(self, guide_id: str | None) -> None:
        """Gắn hoặc gỡ mã hướng dẫn viên phụ trách tour."""
        if guide_id is not None:
            self._guide_id = validate_non_empty(guide_id, "Mã hướng dẫn viên")
        else:
            self._guide_id = None

    def add_partner(self, partner_id: str) -> None:
        """Gắn mã dịch vụ đối tác (khách sạn/phương tiện) vào tour."""
        cleaned = validate_non_empty(partner_id, "Mã đối tác")
        if cleaned not in self._partner_ids:
            self._partner_ids.append(cleaned)

    def remove_partner(self, partner_id: str) -> None:
        """Gỡ mã dịch vụ đối tác khỏi tour."""
        if partner_id in self._partner_ids:
            self._partner_ids.remove(partner_id)

    def to_dict(self) -> dict[str, Any]:
        """Serialize TourPackage và đối tượng con Itinerary sang dictionary JSON."""
        return {
            "id": self._id,
            "name": self.name,
            "destination": self.destination,
            "start_date": self._start_date.isoformat(),
            "end_date": self._end_date.isoformat(),
            "base_price": self._base_price,
            "max_capacity": self._max_capacity,
            "itinerary": self._itinerary.to_dict(),
            "guide_id": self._guide_id,
            "partner_ids": list(self._partner_ids),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TourPackage:
        """Khởi tạo đối tượng TourPackage từ dictionary JSON."""
        itinerary_data = data.get("itinerary")
        itinerary = (
            Itinerary.from_dict(itinerary_data)
            if isinstance(itinerary_data, dict)
            else Itinerary()
        )
        return cls(
            id=str(data["id"]),
            name=str(data["name"]),
            destination=str(data["destination"]),
            start_date=str(data["start_date"]),
            end_date=str(data["end_date"]),
            base_price=int(data["base_price"]),
            max_capacity=int(data["max_capacity"]),
            itinerary=itinerary,
            guide_id=data.get("guide_id"),
            partner_ids=list(data.get("partner_ids", [])),
        )

    def __str__(self) -> str:
        return (
            f"[{self._id}] {self.name} ({self.destination}) | "
            f"{self._start_date} -> {self._end_date} | Giá: {self._base_price:,} VND"
        )
