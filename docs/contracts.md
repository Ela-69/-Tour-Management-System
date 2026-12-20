# Hợp đồng giao tiếp kỹ thuật 
# 1. Quy ước Mã định danh 
* `T001`: TourPackage
* `TS001`: Tourist
* `G001`: TourGuide
* `H001`: Hotel
* `TR001`: Transport
* `B001`: Booking

# 2. Kiểu dữ liệu & Chuẩn JSON
* Tiền tệ: `int` (đơn vị VND).
* Ngày: `datetime.date`, lưu JSON dưới dạng chuỗi `YYYY-MM-DD`.
* Thời điểm thanh toán: `datetime.datetime`, lưu JSON chuẩn `ISO-8601`.
* Enum (`BookingStatus`, `PaymentStatus`, `TourStatus`): kế thừa `str, Enum`, lưu `.value` trong JSON.
* Serialize lồng nhau: Mọi Model cài đặt `to_dict()` và `@classmethod from_dict(data)`. `TourPackage` gọi đệ quy `Itinerary.to_dict()` -> `DayPlan.to_dict()`; `Booking` gọi đệ quy `Payment.to_dict()`.
* Số chỗ đã đặt không lưu trường tĩnh `booked_count` trong JSON mà tính động qua `BookingService.booked_seats(tour_id)`.

# 3. Chuẩn Repository 
Mỗi `JsonRepository(file_path, model_cls)` cài đặt đủ các phương thức (kèm ghi an toàn atomic write):
* `add(obj) -> None`
* `get(id: str) -> T` (ném `NotFoundError` nếu không tìm thấy)
* `get_all() -> list[T]`
* `get_by_ids(ids: list[str]) -> list[T]`
* `update(obj) -> None` (ném `NotFoundError` nếu không tồn tại)
* `delete(id: str) -> None` (ném `NotFoundError` nếu không tồn tại)

# 4. Chữ ký hàm liên module
* `GuideService.is_available(guide_id: str, start: date, end: date) -> bool`
* `GuideService.assign(guide_id: str, tour_id: str, start: date, end: date) -> None`
* `GuideService.release(guide_id: str, tour_id: str) -> None`
* `PartnerService.get_available_partner(partner_id: str) -> BasePartner` (ném `ServiceUnavailableError` nếu `is_available == False`)
* `PartnerService.get_by_ids(partner_ids: list[str]) -> list[BasePartner]`
* `BookingService.booked_seats(tour_id: str) -> int`

# 5. Chính sách nghiệp vụ thống nhất
* **Tổng giá Booking:** `base_price * num_people + sum(partner.calculate_cost(num_people, nights))`
  * `Hotel.calculate_cost(num_people, nights) = price * ceil(num_people / 2) * nights`
  * `Transport.calculate_cost(num_people, nights) = price * ceil(num_people / capacity) * 2`
* **Hủy & Hoàn tiền:**
  * Trước ngày đi `>= 7` ngày: hoàn `100%` số tiền đã trả (`PaymentStatus.REFUNDED` nếu `paid > 0`, `UNPAID` nếu `paid == 0`).
  * Trước ngày đi `1..6` ngày (`< 7` ngày): hoàn `50%` số tiền đã trả.
  * Từ ngày đi trở đi (`<= 0` ngày): không cho phép hủy (`ValidationError`).
* **Doanh thu:** Tổng `(paid_amount - refunded_amount)` trên toàn bộ booking.
