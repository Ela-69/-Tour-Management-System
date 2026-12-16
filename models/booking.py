"""Lớp lõi nghiệp vụ Booking quản lý đặt chỗ, thanh toán nhiều đợt và hoàn tiền."""

from __future__ import annotations

from typing import Any

from models.enums import BookingStatus, PaymentStatus
from models.payment import Payment
from utils.exceptions import PaymentError, ValidationError
from utils.validators import validate_non_empty, validate_positive_int


class Booking:
    """Thực thể đơn đặt tour (Booking) sở hữu danh sách Payment theo quan hệ Composition."""

    def __init__(
        self,
        id: str,
        tourist_id: str,
        tour_id: str,
        num_people: int,
        total_price: int,
        status: BookingStatus | str = BookingStatus.PENDING,
        payments: list[Payment] | None = None,
        refunded: int = 0,
    ) -> None:
        self._id = validate_non_empty(id, "Mã booking")
        self._tourist_id = validate_non_empty(tourist_id, "Mã khách du lịch")
        self._tour_id = validate_non_empty(tour_id, "Mã tour")
        self._num_people = validate_positive_int(num_people, "Số người đặt")

        if isinstance(total_price, bool) or int(total_price) < 0:
            raise ValidationError("Tổng giá trị booking không hợp lệ.")
        self._total_price = int(total_price)

        self._status = (
            status if isinstance(status, BookingStatus) else BookingStatus(str(status))
        )
        self._payments: list[Payment] = list(payments or [])
        if int(refunded) < 0:
            raise ValidationError("Số tiền hoàn không được âm.")
        self._refunded: int = int(refunded)

    @property
    def id(self) -> str:
        return self._id

    @property
    def tourist_id(self) -> str:
        return self._tourist_id

    @property
    def tour_id(self) -> str:
        return self._tour_id

    @property
    def num_people(self) -> int:
        return self._num_people

    @property
    def total_price(self) -> int:
        return self._total_price

    @property
    def status(self) -> BookingStatus:
        return self._status

    @property
    def payments(self) -> list[Payment]:
        return list(self._payments)

    @property
    def refunded(self) -> int:
        return self._refunded

    def paid_amount(self) -> int:
        """Tính tổng số tiền khách đã thanh toán qua các đợt."""
        return sum(payment.amount for payment in self._payments)

    def remaining_amount(self) -> int:
        """Tính số tiền còn thiếu cần thanh toán."""
        return max(0, self._total_price - self.paid_amount())

    def payment_status(self) -> PaymentStatus:
        """Xác định trạng thái thanh toán hiện tại của booking theo chính sách chuẩn."""
        paid = self.paid_amount()
        if self._status == BookingStatus.CANCELLED:
            if paid == 0:
                return PaymentStatus.UNPAID
            return PaymentStatus.REFUNDED

        if paid == 0:
            return PaymentStatus.UNPAID
        if paid < self._total_price:
            return PaymentStatus.PARTIAL
        return PaymentStatus.PAID

    def add_payment(self, payment: Payment) -> None:
        """Ghi nhận thêm một đợt thanh toán; tự động chuyển CONFIRMED khi trả đủ 100%."""
        if self._status == BookingStatus.CANCELLED:
            raise PaymentError("Không thể thanh toán cho booking đã bị hủy.")
        if payment.amount <= 0:
            raise PaymentError("Số tiền thanh toán phải lớn hơn 0.")
        if self.paid_amount() + payment.amount > self._total_price:
            raise PaymentError(
                f"Số tiền thanh toán ({payment.amount:,} VND) vượt quá phần còn thiếu "
                f"({self.remaining_amount():,} VND)."
            )
        self._payments.append(payment)
        if self.paid_amount() == self._total_price:
            self._status = BookingStatus.CONFIRMED

    def cancel(self, refund_rate: float) -> int:
        """Hủy booking và tính số tiền hoàn lại theo tỷ lệ hoàn tiền (1.0, 0.5 hoặc 0.0)."""
        if self._status == BookingStatus.CANCELLED:
            raise ValidationError("Booking này đã bị hủy trước đó.")
        if not (0.0 <= refund_rate <= 1.0):
            raise ValidationError("Tỷ lệ hoàn tiền phải nằm trong khoảng [0.0, 1.0].")

        paid = self.paid_amount()
        refund_amount = int(round(paid * refund_rate)) if paid > 0 else 0
        self._refunded = refund_amount
        self._status = BookingStatus.CANCELLED
        return refund_amount

    def net_revenue(self) -> int:
        """Tính doanh thu thực giữ lại từ booking này: paid_amount - refunded."""
        return self.paid_amount() - self._refunded

    def to_dict(self) -> dict[str, Any]:
        """Serialize Booking và danh sách Payment sang dictionary JSON."""
        return {
            "id": self._id,
            "tourist_id": self._tourist_id,
            "tour_id": self._tour_id,
            "num_people": self._num_people,
            "total_price": self._total_price,
            "status": self._status.value,
            "payments": [payment.to_dict() for payment in self._payments],
            "refunded": self._refunded,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Booking:
        """Khởi tạo đối tượng Booking từ dictionary JSON."""
        payments = [
            Payment.from_dict(item) for item in data.get("payments", [])
        ]
        return cls(
            id=str(data["id"]),
            tourist_id=str(data["tourist_id"]),
            tour_id=str(data["tour_id"]),
            num_people=int(data["num_people"]),
            total_price=int(data["total_price"]),
            status=BookingStatus(str(data.get("status", BookingStatus.PENDING.value))),
            payments=payments,
            refunded=int(data.get("refunded", 0)),
        )

    def __str__(self) -> str:
        return (
            f"[{self._id}] Tour: {self._tour_id} | Khách: {self._tourist_id} | "
            f"Số khách: {self._num_people} | Tổng: {self._total_price:,} VND | "
            f"Trạng thái: {self._status.value} ({self.payment_status().value})"
        )
