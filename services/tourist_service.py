"""Tầng Service xử lý nghiệp vụ quản lý hồ sơ khách du lịch (chuyển giao từ B sang A)."""

from __future__ import annotations

from typing import Any

from models.enums import BookingStatus
from utils.exceptions import ValidationError
from utils.validators import (
    validate_cccd,
    validate_email,
    validate_non_empty,
    validate_phone,
)


class TouristService:
    """Dịch vụ nghiệp vụ CRUD và kiểm tra ràng buộc hồ sơ khách du lịch."""

    def __init__(
        self,
        tourist_repo: Any,
        booking_repo: Any,
        tourist_cls: Any = None,
    ) -> None:
        self._tourist_repo = tourist_repo
        self._booking_repo = booking_repo
        self._tourist_cls = tourist_cls

    def _get_tourist_class(self) -> Any:
        """Lấy lớp Model Tourist (từ tham số tiêm vào hoặc module models.tourist của B)."""
        if self._tourist_cls is not None:
            return self._tourist_cls
        from models.tourist import Tourist

        return Tourist

    def _generate_next_id(self) -> str:
        """Sinh mã khách du lịch tự động theo chuẩn TS001, TS002, ..."""
        existing = self._tourist_repo.get_all()
        max_num = 0
        for tourist in existing:
            if tourist.id.startswith("TS") and tourist.id[2:].isdigit():
                max_num = max(max_num, int(tourist.id[2:]))
        return f"TS{max_num + 1:03d}"

    def _ensure_unique_cccd(
        self, id_number: str, exclude_tourist_id: str | None = None
    ) -> None:
        """Kiểm tra số CCCD không trùng với khách hàng khác trong hệ thống."""
        for tourist in self._tourist_repo.get_all():
            if exclude_tourist_id and tourist.id == exclude_tourist_id:
                continue
            if tourist.id_number == id_number:
                raise ValidationError(
                    f"Số CCCD '{id_number}' đã thuộc về khách du lịch '{tourist.id}'."
                )

    def create_tourist(
        self,
        name: str,
        phone: str,
        email: str,
        id_number: str,
        nationality: str = "Việt Nam",
        tourist_id: str | None = None,
    ) -> Any:
        """Thêm mới hồ sơ khách du lịch sau khi kiểm tra định dạng và trùng CCCD."""
        valid_name = validate_non_empty(name, "Họ tên khách hàng")
        valid_phone = validate_phone(phone)
        valid_email = validate_email(email)
        valid_cccd = validate_cccd(id_number)
        valid_nationality = validate_non_empty(nationality, "Quốc tịch")

        self._ensure_unique_cccd(valid_cccd)

        new_id = tourist_id if tourist_id else self._generate_next_id()
        tourist_cls = self._get_tourist_class()
        tourist = tourist_cls(
            id=new_id,
            name=valid_name,
            phone=valid_phone,
            email=valid_email,
            id_number=valid_cccd,
            nationality=valid_nationality,
        )
        self._tourist_repo.add(tourist)
        return tourist

    def get_tourist(self, tourist_id: str) -> Any:
        """Lấy thông tin khách du lịch theo mã; ném NotFoundError nếu không có."""
        return self._tourist_repo.get(tourist_id)

    def get_all_tourists(self) -> list[Any]:
        """Lấy danh sách toàn bộ khách du lịch."""
        return self._tourist_repo.get_all()

    def search_tourists(self, keyword: str) -> list[Any]:
        """Tìm khách du lịch theo tên, SĐT hoặc số CCCD."""
        cleaned = validate_non_empty(keyword, "Từ khóa tìm kiếm").lower()
        return [
            t
            for t in self._tourist_repo.get_all()
            if cleaned in t.name.lower()
            or cleaned in t.phone
            or cleaned in t.id_number
        ]

    def update_tourist(
        self,
        tourist_id: str,
        name: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        id_number: str | None = None,
        nationality: str | None = None,
    ) -> Any:
        """Cập nhật thông tin hồ sơ khách du lịch."""
        tourist = self._tourist_repo.get(tourist_id)

        if name is not None:
            tourist.name = validate_non_empty(name, "Họ tên khách hàng")
        if phone is not None:
            tourist.phone = validate_phone(phone)
        if email is not None:
            tourist.email = validate_email(email)
        if id_number is not None:
            valid_cccd = validate_cccd(id_number)
            self._ensure_unique_cccd(valid_cccd, exclude_tourist_id=tourist_id)
            tourist.id_number = valid_cccd
        if nationality is not None:
            tourist.nationality = validate_non_empty(nationality, "Quốc tịch")

        self._tourist_repo.update(tourist)
        return tourist

    def delete_tourist(self, tourist_id: str) -> None:
        """Xóa khách du lịch; từ chối nếu khách đang có booking còn hiệu lực."""
        self._tourist_repo.get(tourist_id)
        active_bookings = [
            b
            for b in self._booking_repo.get_all()
            if b.tourist_id == tourist_id and b.status != BookingStatus.CANCELLED
        ]
        if active_bookings:
            raise ValidationError(
                f"Không thể xóa khách '{tourist_id}' vì đang có {len(active_bookings)} booking hiệu lực."
            )
        self._tourist_repo.delete(tourist_id)
