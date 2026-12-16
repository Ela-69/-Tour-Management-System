"""Tầng Service xử lý nghiệp vụ đặt tour, thanh toán nhiều đợt và hủy/hoàn tiền."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from models.booking import Booking
from models.enums import BookingStatus
from models.payment import Payment
from utils.exceptions import NotFoundError, TourFullError, ValidationError
from utils.validators import validate_positive_int


class BookingService:
    """Dịch vụ nghiệp vụ cho luồng Đặt tour, Thanh toán và Hủy booking."""

    def __init__(
        self,
        booking_repo: Any,
        tour_repo: Any,
        tourist_repo: Any,
        partner_service: Any = None,
    ) -> None:
        self._booking_repo = booking_repo
        self._tour_repo = tour_repo
        self._tourist_repo = tourist_repo
        self._partner_service = partner_service

    def _generate_next_id(self) -> str:
        """Sinh mã booking tự động theo chuẩn B001, B002, ..."""
        existing = self._booking_repo.get_all()
        max_num = 0
        for booking in existing:
            if booking.id.startswith("B") and booking.id[1:].isdigit():
                max_num = max(max_num, int(booking.id[1:]))
        return f"B{max_num + 1:03d}"

    def booked_seats(self, tour_id: str) -> int:
        """Tính tổng số chỗ đã đặt của một tour từ các booking chưa bị hủy."""
        return sum(
            booking.num_people
            for booking in self._booking_repo.get_all()
            if booking.tour_id == tour_id and booking.status != BookingStatus.CANCELLED
        )

    def _resolve_tour_partners(self, partner_ids: list[str]) -> list[Any]:
        """Nạp danh sách đối tượng BasePartner từ partner_ids của tour."""
        if not partner_ids or self._partner_service is None:
            return []
        if hasattr(self._partner_service, "get_by_ids"):
            return self._partner_service.get_by_ids(partner_ids)
        partners = []
        for pid in partner_ids:
            if hasattr(self._partner_service, "get_partner"):
                partners.append(self._partner_service.get_partner(pid))
            else:
                partners.append(self._partner_service.get_available_partner(pid))
        return partners

    def create_booking(
        self,
        tourist_id: str,
        tour_id: str,
        num_people: int,
        today: date | None = None,
        booking_id: str | None = None,
    ) -> Booking:
        """Tạo đơn đặt tour mới (PENDING) sau khi kiểm tra khách, tour, chỗ trống và ngày đi."""
        valid_people = validate_positive_int(num_people, "Số người đặt")

        # Kiểm tra tồn tại của khách du lịch và tour (ném NotFoundError nếu không có)
        self._tourist_repo.get(tourist_id)
        tour = self._tour_repo.get(tour_id)

        current_date = today if today is not None else date.today()
        if current_date >= tour.start_date:
            raise ValidationError(
                f"Tour '{tour_id}' đã khởi hành (ngày đi: {tour.start_date}), không thể đặt."
            )

        current_booked = self.booked_seats(tour_id)
        available = tour.available_seats(current_booked)
        if valid_people > available:
            raise TourFullError(
                f"Tour '{tour_id}' chỉ còn {available} chỗ trống, không đủ cho {valid_people} người."
            )

        partners = self._resolve_tour_partners(tour.partner_ids)
        total_price = tour.calculate_price(valid_people, partners)

        new_id = booking_id if booking_id else self._generate_next_id()
        booking = Booking(
            id=new_id,
            tourist_id=tourist_id,
            tour_id=tour_id,
            num_people=valid_people,
            total_price=total_price,
            status=BookingStatus.PENDING,
        )
        # Lưu booking trước để đảm bảo nhất quán dữ liệu
        self._booking_repo.add(booking)
        return booking

    def get_booking(self, booking_id: str) -> Booking:
        """Lấy thông tin booking theo mã; ném NotFoundError nếu không tồn tại."""
        return self._booking_repo.get(booking_id)

    def get_all_bookings(self) -> list[Booking]:
        """Lấy danh sách toàn bộ booking."""
        return self._booking_repo.get_all()

    def get_bookings_by_tour(self, tour_id: str) -> list[Booking]:
        """Lấy danh sách booking của một tour cụ thể."""
        return [b for b in self._booking_repo.get_all() if b.tour_id == tour_id]

    def pay(
        self,
        booking_id: str,
        amount: int,
        method: str = "CASH",
        paid_at: datetime | None = None,
    ) -> Booking:
        """Ghi nhận một đợt thanh toán cho booking và cập nhật trạng thái."""
        booking = self._booking_repo.get(booking_id)
        valid_amount = validate_positive_int(amount, "Số tiền thanh toán")
        payment = Payment(amount=valid_amount, method=method, paid_at=paid_at)
        booking.add_payment(payment)
        self._booking_repo.update(booking)
        return booking

    def cancel_booking(
        self,
        booking_id: str,
        today: date | None = None,
    ) -> tuple[Booking, int]:
        """Hủy booking và tính hoàn tiền theo chính sách (>=7 ngày: 100%, <7 ngày: 50%, >=ngày đi: cấm)."""
        booking = self._booking_repo.get(booking_id)
        if booking.status == BookingStatus.CANCELLED:
            raise ValidationError(f"Booking '{booking_id}' đã được hủy trước đó.")

        tour = self._tour_repo.get(booking.tour_id)
        current_date = today if today is not None else date.today()
        days_until_departure = (tour.start_date - current_date).days

        if days_until_departure <= 0:
            raise ValidationError(
                "Không thể hủy booking từ ngày khởi hành trở đi."
            )

        refund_rate = 1.0 if days_until_departure >= 7 else 0.5
        refund_amount = booking.cancel(refund_rate)
        self._booking_repo.update(booking)
        return booking, refund_amount
