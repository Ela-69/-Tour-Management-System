"""Hệ thống ngoại lệ tùy chỉnh (Custom Exceptions) cho Tour Management System."""


class TourManagementError(Exception):
    """Ngoại lệ gốc cho toàn bộ lỗi nghiệp vụ trong hệ thống."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class NotFoundError(TourManagementError):
    """Ném ra khi không tìm thấy thực thể theo mã định danh (ID)."""


class TourFullError(TourManagementError):
    """Ném ra khi số lượng khách đặt vượt quá số chỗ trống còn lại của tour."""


class GuideConflictError(TourManagementError):
    """Ném ra khi hướng dẫn viên bị trùng lịch với tour khác trong khoảng ngày giao nhau."""


class ServiceUnavailableError(TourManagementError):
    """Ném ra khi dịch vụ đối tác (khách sạn, phương tiện) có trạng thái is_available = False."""


class ValidationError(TourManagementError):
    """Ném ra khi dữ liệu đầu vào hoặc thao tác vi phạm ràng buộc nghiệp vụ."""


class PaymentError(TourManagementError):
    """Ném ra khi giao dịch thanh toán không hợp lệ (ví dụ: thanh toán vượt tổng tiền)."""
