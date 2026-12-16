"""Tầng Service xử lý nghiệp vụ quản lý TourPackage, lịch trình và phân công tài nguyên."""

from __future__ import annotations

from datetime import date
from typing import Any

from models.enums import BookingStatus
from models.itinerary import DayPlan
from models.tour_package import TourPackage
from utils.exceptions import (
    GuideConflictError,
    NotFoundError,
    ValidationError,
)
from utils.validators import (
    validate_date,
    validate_date_range,
    validate_non_empty,
    validate_positive_int,
)


class TourService:
    """Dịch vụ nghiệp vụ cho Tour du lịch và Lịch trình theo ngày."""

    def __init__(
        self,
        tour_repo: Any,
        booking_repo: Any,
        guide_service: Any = None,
        partner_service: Any = None,
    ) -> None:
        self._tour_repo = tour_repo
        self._booking_repo = booking_repo
        self._guide_service = guide_service
        self._partner_service = partner_service

    def _generate_next_id(self) -> str:
        """Sinh mã tour tự động theo chuẩn T001, T002, ..."""
        existing_tours = self._tour_repo.get_all()
        max_num = 0
        for tour in existing_tours:
            if tour.id.startswith("T") and tour.id[1:].isdigit():
                max_num = max(max_num, int(tour.id[1:]))
        return f"T{max_num + 1:03d}"

    def create_tour(
        self,
        name: str,
        destination: str,
        start_date: date | str,
        end_date: date | str,
        base_price: int,
        max_capacity: int,
        tour_id: str | None = None,
    ) -> TourPackage:
        """Tạo mới một gói tour du lịch sau khi kiểm tra hợp lệ."""
        new_id = tour_id if tour_id else self._generate_next_id()
        tour = TourPackage(
            id=new_id,
            name=name,
            destination=destination,
            start_date=start_date,
            end_date=end_date,
            base_price=base_price,
            max_capacity=max_capacity,
        )
        self._tour_repo.add(tour)
        return tour

    def get_tour(self, tour_id: str) -> TourPackage:
        """Lấy thông tin tour theo mã; ném NotFoundError nếu không tồn tại."""
        return self._tour_repo.get(tour_id)

    def get_all_tours(self) -> list[TourPackage]:
        """Lấy toàn bộ danh sách tour."""
        return self._tour_repo.get_all()

    def search_by_destination(self, keyword: str) -> list[TourPackage]:
        """Tìm kiếm tour theo điểm đến (không phân biệt hoa thường)."""
        cleaned = validate_non_empty(keyword, "Từ khóa điểm đến").lower()
        return [
            tour
            for tour in self._tour_repo.get_all()
            if cleaned in tour.destination.lower()
        ]

    def update_tour(
        self,
        tour_id: str,
        name: str | None = None,
        destination: str | None = None,
        start_date: date | str | None = None,
        end_date: date | str | None = None,
        base_price: int | None = None,
        max_capacity: int | None = None,
    ) -> TourPackage:
        """Cập nhật thông tin tour kèm kiểm tra các ràng buộc dữ liệu."""
        tour = self._tour_repo.get(tour_id)

        if name is not None:
            tour.name = validate_non_empty(name, "Tên tour")
        if destination is not None:
            tour.destination = validate_non_empty(destination, "Điểm đến")

        if start_date is not None or end_date is not None:
            new_start = (
                validate_date(start_date, "Ngày khởi hành")
                if start_date is not None
                else tour.start_date
            )
            new_end = (
                validate_date(end_date, "Ngày về")
                if end_date is not None
                else tour.end_date
            )
            validate_date_range(new_start, new_end, allow_equal=False)
            new_total_days = (new_end - new_start).days + 1
            if any(d.day_number > new_total_days for d in tour.itinerary.days):
                raise ValidationError(
                    "Khoảng ngày mới ngắn hơn số thứ tự ngày hiện có trong lịch trình."
                )
            tour.update_dates(new_start, new_end)

        if base_price is not None:
            tour.base_price = validate_positive_int(base_price, "Giá cơ bản/người")

        if max_capacity is not None:
            valid_cap = validate_positive_int(max_capacity, "Số chỗ tối đa")
            active_booked = sum(
                b.num_people
                for b in self._booking_repo.get_all()
                if b.tour_id == tour_id and b.status != BookingStatus.CANCELLED
            )
            if valid_cap < active_booked:
                raise ValidationError(
                    f"Số chỗ tối đa mới ({valid_cap}) nhỏ hơn số khách đã đặt ({active_booked})."
                )
            tour.max_capacity = valid_cap

        self._tour_repo.update(tour)
        return tour

    def delete_tour(self, tour_id: str) -> None:
        """Xóa tour; từ chối nếu tour đang có booking còn hiệu lực."""
        tour = self._tour_repo.get(tour_id)
        active_bookings = [
            b
            for b in self._booking_repo.get_all()
            if b.tour_id == tour_id and b.status != BookingStatus.CANCELLED
        ]
        if active_bookings:
            raise ValidationError(
                f"Không thể xóa tour '{tour_id}' vì đang có {len(active_bookings)} booking hiệu lực."
            )

        if tour.guide_id and self._guide_service is not None:
            self._guide_service.release(tour.guide_id, tour.id)

        self._tour_repo.delete(tour_id)

    # --- Quản lý lịch trình theo ngày (F02) ---

    def add_day_plan(
        self,
        tour_id: str,
        day_number: int,
        title: str,
        activities: list[str] | None = None,
    ) -> DayPlan:
        """Thêm kế hoạch một ngày mới vào lịch trình của tour."""
        tour = self._tour_repo.get(tour_id)
        valid_day = validate_positive_int(day_number, "Số thứ tự ngày")
        max_days = tour.duration_days()
        if valid_day > max_days:
            raise ValidationError(
                f"Số thứ tự ngày ({valid_day}) vượt quá tổng số ngày của tour ({max_days} ngày)."
            )

        day_plan = DayPlan(day_number=valid_day, title=title, activities=activities)
        tour.itinerary.add_day(day_plan)
        self._tour_repo.update(tour)
        return day_plan

    def update_day_plan(
        self,
        tour_id: str,
        day_number: int,
        title: str | None = None,
        activities: list[str] | None = None,
    ) -> DayPlan:
        """Sửa thông tin một ngày trong lịch trình tour."""
        tour = self._tour_repo.get(tour_id)
        updated = tour.itinerary.update_day(
            day_number=day_number, title=title, activities=activities
        )
        self._tour_repo.update(tour)
        return updated

    def remove_day_plan(self, tour_id: str, day_number: int) -> None:
        """Xóa một ngày khỏi lịch trình tour."""
        tour = self._tour_repo.get(tour_id)
        tour.itinerary.remove_day(day_number)
        self._tour_repo.update(tour)

    # --- Phân công hướng dẫn viên & gắn dịch vụ đối tác (F04, F05) ---

    def assign_guide(
        self,
        tour_id: str,
        guide_id: str,
        today: date | None = None,
    ) -> TourPackage:
        """Phân công hướng dẫn viên vào tour; kiểm tra trùng lịch và giải phóng HDV cũ nếu đổi."""
        if self._guide_service is None:
            raise ValidationError("GuideService chưa được cấu hình.")

        tour = self._tour_repo.get(tour_id)
        current_date = today if today is not None else date.today()
        if current_date >= tour.start_date:
            raise ValidationError("Không thể phân công hướng dẫn viên cho tour đã khởi hành.")

        if tour.guide_id == guide_id:
            return tour

        if not self._guide_service.is_available(
            guide_id, tour.start_date, tour.end_date
        ):
            raise GuideConflictError(
                f"Hướng dẫn viên '{guide_id}' bị trùng lịch trong khoảng "
                f"{tour.start_date} -> {tour.end_date}."
            )

        old_guide_id = tour.guide_id
        self._guide_service.assign(guide_id, tour.id, tour.start_date, tour.end_date)
        if old_guide_id:
            self._guide_service.release(old_guide_id, tour.id)

        tour.assign_guide(guide_id)
        self._tour_repo.update(tour)
        return tour

    def add_partner(self, tour_id: str, partner_id: str) -> TourPackage:
        """Gắn dịch vụ đối tác (khách sạn/phương tiện khả dụng) vào tour."""
        if self._partner_service is None:
            raise ValidationError("PartnerService chưa được cấu hình.")

        tour = self._tour_repo.get(tour_id)
        partner = self._partner_service.get_available_partner(partner_id)
        tour.add_partner(partner.id)
        self._tour_repo.update(tour)
        return tour

    def remove_partner(self, tour_id: str, partner_id: str) -> TourPackage:
        """Gỡ dịch vụ đối tác khỏi tour."""
        tour = self._tour_repo.get(tour_id)
        tour.remove_partner(partner_id)
        self._tour_repo.update(tour)
        return tour
