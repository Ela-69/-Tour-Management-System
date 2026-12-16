"""Định nghĩa các Enum chuẩn hóa cho hệ thống Tour Management System."""

from enum import Enum


class BookingStatus(str, Enum):
    """Trạng thái của một đơn đặt tour (Booking)."""

    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"


class PaymentStatus(str, Enum):
    """Trạng thái thanh toán của Booking."""

    UNPAID = "UNPAID"
    PARTIAL = "PARTIAL"
    PAID = "PAID"
    REFUNDED = "REFUNDED"


class TourStatus(str, Enum):
    """Trạng thái vận hành của TourPackage (tính động theo chỗ trống và ngày khởi hành)."""

    OPEN = "OPEN"
    FULL = "FULL"
    DEPARTED = "DEPARTED"
