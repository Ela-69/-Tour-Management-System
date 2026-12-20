"""Các hàm kiểm tra định dạng và ràng buộc dữ liệu đầu vào dùng chung."""

from datetime import date, datetime
import re
from typing import Any

from utils.exceptions import ValidationError

_PHONE_PATTERN = re.compile(r"^(0|\+84)\d{9,10}$")
_EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_CCCD_PATTERN = re.compile(r"^(\d{9}|\d{12})$")


def validate_non_empty(value: str, field_name: str) -> str:
    """Kiểm tra chuỗi không được rỗng hoặc chỉ chứa khoảng trắng."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} không được để trống.")
    return value.strip()


def validate_phone(phone: str) -> str:
    """Kiểm tra định dạng số điện thoại Việt Nam (bắt đầu bằng 0 hoặc +84, 10-12 ký tự)."""
    cleaned = validate_non_empty(phone, "Số điện thoại").replace(" ", "").replace("-", "")
    if not _PHONE_PATTERN.match(cleaned):
        raise ValidationError(
            f"Số điện thoại '{phone}' không hợp lệ (cần bắt đầu bằng 0 hoặc +84 và gồm 10-11 chữ số)."
        )
    return cleaned


def validate_email(email: str) -> str:
    """Kiểm tra định dạng địa chỉ email."""
    cleaned = validate_non_empty(email, "Email")
    if not _EMAIL_PATTERN.match(cleaned):
        raise ValidationError(f"Địa chỉ email '{email}' không đúng định dạng.")
    return cleaned.lower()


def validate_cccd(id_number: str) -> str:
    """Kiểm tra định dạng số CCCD (12 chữ số) hoặc CMND (9 chữ số)."""
    cleaned = validate_non_empty(id_number, "Số CCCD").replace(" ", "")
    if not _CCCD_PATTERN.match(cleaned):
        raise ValidationError(
            f"Số CCCD '{id_number}' không hợp lệ (phải gồm đúng 12 chữ số hoặc 9 chữ số)."
        )
    return cleaned


def validate_positive_int(value: Any, field_name: str) -> int:
    """Kiểm tra và chuyển đổi giá trị sang số nguyên dương (> 0)."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} phải là một số nguyên dương.")
    try:
        num = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} phải là một số nguyên hợp lệ.") from exc
    if num <= 0:
        raise ValidationError(f"{field_name} phải lớn hơn 0.")
    return num


def validate_date(value: str | date, field_name: str = "Ngày") -> date:
    """Chuyển đổi và kiểm tra định dạng ngày YYYY-MM-DD."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field_name} không được để trống.")
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValidationError(
            f"{field_name} '{value}' không đúng định dạng YYYY-MM-DD."
        ) from exc


def validate_date_range(
    start_date: date, end_date: date, allow_equal: bool = False
) -> tuple[date, date]:
    """Kiểm tra khoảng ngày hợp lệ (ngày về phải sau ngày đi)."""
    if allow_equal:
        if end_date < start_date:
            raise ValidationError("Ngày kết thúc không được trước ngày bắt đầu.")
    else:
        if end_date <= start_date:
            raise ValidationError("Ngày về phải sau ngày khởi hành.")
    return start_date, end_date


def validate_non_negative_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} phải là một số nguyên không âm.")
    try:
        num = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field_name} phải là một số nguyên hợp lệ.") from exc
    if num < 0:
        raise ValidationError(f"{field_name} không được âm.")
    return num
