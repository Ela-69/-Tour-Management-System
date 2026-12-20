# 1. Chạy bộ kiểm thử tự động 
# Chạy toàn bộ 36 test case
python -m pytest tests/test_all.py -v

# Lọc chạy riêng một nhóm test case (ví dụ TC11, TC12)
python -m pytest tests/test_all.py -k "tc11 or tc12" -v

# 1.1. Đặt tour (Booking) — 7 hàm / 9 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC01 | `test_tc01_create_valid_booking` | Đặt 2 chỗ hợp lệ cho khách `TS001` vào tour `T001` (3.000.000 VND/người, sức chứa 5) | Trạng thái `PENDING`, `total_price = 6,000,000`, còn `3` chỗ trống |
| TC02 | `test_tc02_booking_exceeds_capacity` | Tour đã đặt 4/5 chỗ, tiếp tục đặt thêm 2 chỗ | Ném `TourFullError` |
| TC03 | `test_tc03_booking_exact_remaining_seats_turns_tour_full` | Đặt đúng 5/5 chỗ còn lại của tour `T001` | Còn `0` chỗ trống, trạng thái tour chuyển `FULL` |
| TC04 | `test_tc04_tourist_not_found` | Đặt tour với mã khách không tồn tại (`TS999`) | Ném `NotFoundError` |
| TC05 | `test_tc05_tour_not_found` | Đặt tour với mã tour không tồn tại (`T999`) | Ném `NotFoundError` |
| TC06 | `test_tc06_invalid_num_people` *(3 case)* | Đặt với số người không hợp lệ: `0`, `-2`, `"abc"` | Ném `ValidationError` cho cả 3 giá trị |
| TC07 | `test_tc07_reject_departed_tour` | Đặt tour đúng vào ngày khởi hành (`2026-12-20`) | Ném `ValidationError` |

# 1.2. Thanh toán (Payment) — 3 hàm / 3 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC08 | `test_tc08_partial_payment` | Thanh toán 1.800.000 VND (`TRANSFER`) cho đơn 6.000.000 VND | `paid_amount = 1,800,000`, thanh toán `PARTIAL`, booking giữ `PENDING` |
| TC09 | `test_tc09_full_payment_in_installments` | Thanh toán 2 đợt (2.000.000 `CASH` + 4.000.000 `CARD`) cho đơn 6.000.000 VND | `paid_amount = 6,000,000`, thanh toán `PAID`, booking chuyển `CONFIRMED` |
| TC10 | `test_tc10_overpayment_raises_payment_error` | Thanh toán 3.500.000 VND cho đơn 3.000.000 VND | Ném `PaymentError`, `paid_amount` vẫn giữ `0` |

# 1.3. Hủy booking & hoàn tiền (Cancellation & Refund) — 4 hàm / 4 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC11 | `test_tc11_cancel_early_full_refund_and_reopen_tour` | Hủy đơn 5/5 chỗ đã trả đủ trước ngày đi 10 ngày (`>= 7` ngày) | `CANCELLED`, hoàn `100%`, thanh toán `REFUNDED`, tour mở lại `OPEN` |
| TC12 | `test_tc12_cancel_late_half_refund` | Hủy đơn 6.000.000 VND đã trả đủ trước ngày đi 3 ngày (`< 7` ngày) | `CANCELLED`, hoàn `3,000,000` (`50%`), `net_revenue = 3,000,000` |
| TC13 | `test_tc13_cancel_unpaid_booking_keeps_unpaid` | Hủy đơn chưa thanh toán | `CANCELLED`, hoàn `0`, thanh toán giữ `UNPAID` |
| TC14 | `test_tc14_cancel_after_departure_or_twice_rejected` | Hủy đúng ngày khởi hành (`2026-12-20`) và hủy lại đơn đã hủy | Ném `ValidationError` ở cả hai trường hợp |

# 1.4. Hướng dẫn viên & phân công lịch trình (Tour Guide) — 2 hàm / 2 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC15, TC16 | `TestCrossMemberBServices.test_tc15_and_tc16_guide_conflict_and_reassignment` | Gán `G001` cho 2 tour giao nhau ngày (TC15); đổi `T001` sang `G002` rồi gán lại `G001` cho `T002` (TC16) | Lần trùng ném `GuideConflictError`; sau khi giải phóng thì `T002` gán thành công `G001` |
| — | `test_guide_service_crud_search_and_delete_constraints` | Sinh mã (`G001`, `G002`), tìm không phân biệt hoa thường, cập nhật, phân công, tìm HDV rảnh, chặn/cho phép xóa HDV, giải phóng lịch (kể cả ID không tồn tại `G999`) | Chặn xóa HDV đang phụ trách tour sắp đi (`ValidationError`), cho phép xóa khi tour đã khởi hành, `release` không lỗi với `G999` |

# 1.5. Đối tác dịch vụ & tính chi phí tour (Partner & Pricing) — 2 hàm / 2 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC17, TC18 | `test_partner_service_tc17_tc18` | Tạm ngưng `H001` rồi gọi `get_available_partner` (TC17); `get_by_ids` với đối tác tạm ngưng; xóa khách sạn/xe đang gắn tour sắp đi (TC18); cập nhật thông tin | TC17 ném `ServiceUnavailableError` nhưng `get_by_ids` vẫn trả đủ để không lỗi tính giá tour cũ; TC18 ném `ValidationError` |
| TC19 | `test_tc19_calculate_total_tour_cost_with_partners` | Tour 3N2Đ (4 khách), giá gốc 12.000.000 + `H001` (800.000 × 2 phòng × 2 đêm = 3.200.000) + `TR001` (2.000.000 × 1 xe × 2 lượt = 4.000.000) | `total_price = 19,200,000` |

# 1.6. Thống kê doanh thu & xuất báo cáo (Statistics & Reporting) — 2 hàm / 2 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC20, TC21 | `TestCrossMemberBServices.test_tc20_and_tc21_statistics_revenue` | Chưa có booking (TC21); tính tổng `paid_amount - refunded` từ 3 đơn (4M, hoàn 100% từ 2M, hoàn 50% từ 2M) (TC20) | Danh sách rỗng trả `[]`; tổng doanh thu thuần = `5,000,000` |
| TC20, TC21 | `test_statistics_service_tc20_tc21_and_csv_export` | Thống kê rỗng (TC21); tổng hợp 3 đơn (đủ, hoàn 50%, trả một phần), lọc theo năm `2027` và tháng `12/2026` (TC20); xuất CSV (`utf-8-sig`) | Rỗng trả `0`/`[]`; doanh thu `8,000,000`, 2 đơn hiệu lực, 1 đơn hủy, 5 khách; tệp CSV có đủ 2 dòng |

# 1.7. Ràng buộc dữ liệu Tour & Khách du lịch (Validation & Constraints) — 4 hàm / 4 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC22a | `test_tc22a_invalid_phone_or_email` | Tạo khách với SĐT `"12345"` hoặc email `"invalid-email"` | Ném `ValidationError` |
| TC22b | `test_tc22b_duplicate_cccd_rejected` | Tạo khách trùng CCCD `"001200012345"` | Ném `ValidationError` |
| TC22c | `test_tc22c_add_day_4_to_3_day_tour_rejected` | Thêm ngày thứ 4 vào lịch trình tour 3 ngày | Ném `ValidationError` |
| TC22d | `test_tc22d_delete_tour_with_active_booking_rejected` | Xóa tour đang có booking hiệu lực | Ném `ValidationError` |

# 1.8. Lưu trữ JSON, tuần tự hóa & mô hình OOP — 6 hàm / 6 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| TC23 | `test_json_repository_crud_and_atomic_write` | CRUD trên `JsonRepository`, thêm trùng ID, `get_by_ids` có ID thiếu (`H999`), sửa/xóa/lấy ID không tồn tại và kiểm tra ghi nguyên tử | Chặn trùng ID (`ValidationError`), ID thiếu ném `NotFoundError`, không sót tệp `*.tmp` |
| — | `test_json_repository_corrupted_and_invalid_json` | Đọc JSON hỏng cú pháp, gốc là object thay vì list, và tệp chỉ gồm khoảng trắng | 2 trường hợp lỗi ném `ValidationError`; tệp rỗng/khoảng trắng trả `[]` |
| — | `test_nested_serialization_roundtrip` | Chuyển đổi `to_dict()` / `from_dict()` cho `TourPackage` (kèm `Itinerary`, `DayPlan`, `guide_id`, `partner_ids`) và `Booking` (kèm `Payment`) | Dữ liệu lồng nhau và trạng thái `PARTIAL` được bảo toàn nguyên vẹn |
| — | `test_abstract_classes_cannot_be_instantiated` | Khởi tạo trực tiếp lớp trừu tượng `Person` và `BasePartner` | Ném `TypeError` |
| — | `test_tourist_and_tour_guide_models` | Kiểm tra `Tourist` (`get_role()`, roundtrip) và `TourGuide` (ràng buộc ngôn ngữ/kinh nghiệm, loại trùng, đóng gói bản sao `languages`, chạm biên lịch, trùng lịch, roundtrip) | Đảm bảo đóng gói dữ liệu; chạm biên ngày báo bận, trùng lịch ném `GuideConflictError` |
| — | `test_hotel_and_transport_polymorphic_cost` | Chặn `stars=6`; tính đa hình `Hotel.calculate_cost(5, 2)` và `Transport.calculate_cost(5, 99)`; roundtrip | `Hotel` trả `6,000,000`; `Transport` trả `8,000,000` (không phụ thuộc số đêm) |

# 1.9. Tiện ích hệ thống (Utilities) — 2 hàm / 2 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| — | `test_id_generator_avoids_prefix_collision` | Sinh ID kế tiếp khi danh sách trộn tiền tố `T`, `TS`, `TR` hoặc rỗng | Trả đúng `T002`, `TS004`, `TR002`, `B001` |
| — | `test_formatters` | Định dạng tiền tệ, ngày (`date` / `None`) và bảng dữ liệu (rỗng / có dòng) | `"1,500,000 VND"`, `"2026-12-20"`, `"N/A"`, `"Trống"` và chứa chuỗi dữ liệu |

# 1.10. Kiểm thử tích hợp toàn luồng (End-to-End & Smoke Test) — 2 hàm / 2 test case

| Mã TC | Hàm kiểm thử | Kịch bản kiểm tra | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| — | `test_build_application_smoke_with_sample_data` | Khởi tạo `build_application()` trên bản sao `data/sample/*.json` | `TourMenu` đã tiêm `_booking_service`; `tours.json` không lưu tĩnh `booked_count`; nạp đủ 3 tour, 4 khách, 3 HDV, 3 khách sạn, 2 xe, 4 booking; doanh thu mẫu `22,400,000` VND |
| TC01–TC23 | `test_end_to_end_full_workflow_and_persistence` | Luồng 2 phiên trên `JsonRepository` thật: tạo thực thể, lập lịch trình, gán HDV, gắn đối tác (chặn đối tác tạm ngưng), đặt 3 chỗ (`11,000,000`), trả 2 đợt (`CONFIRMED`), đặt chỗ cuối (`FULL`), hủy đơn 2 chưa trả (mở lại `OPEN`), đọc lại từ JSON ở phiên mới | Dữ liệu `guide_id`, 1 ngày lịch trình và doanh thu `11,000,000` được bảo toàn hoàn toàn qua tệp JSON |

# 2. Cấu trúc thư mục

```text
tour_management/
├── main.py                      # Điểm vào chương trình (Composition Root / DI)
├── requirements.txt             # tabulate, pytest
├── data/
│   └── sample/                  # 6 tệp JSON dữ liệu mẫu sẵn sàng chạy demo
├── docs/
│   ├── contracts.md             # Hợp đồng giao tiếp kỹ thuật
│   └── uml_diagrams.md          # Class Diagram & 3 Sequence Diagram (Mermaid)
├── models/                      # Person, Tourist, TourGuide, BasePartner, Hotel, Transport, TourPackage, Itinerary, DayPlan, Booking, Payment, enums
├── repositories/                # BaseRepository (ABC), JsonRepository (atomic write)
├── services/                    # TourService, BookingService, TouristService, GuideService, PartnerService, StatisticsService
├── ui/                          # MainMenu + 6 menu con Console (input/print/tabulate)
├── utils/                       # exceptions, validators, id_generator, formatters
└── tests/
    └── test_all.py              # Bộ kiểm thử pytest hợp nhất (36 test case)
```

# 3. Thiết kế đã thống nhất

* **Mã định danh (ID):** `T001` (tour), `TS001` (khách), `G001` (HDV), `H001` (khách sạn), `TR001` (xe), `B001` (booking).
* **Kiểu dữ liệu:** Tiền là `int` (VND); ngày là `YYYY-MM-DD`; giờ thanh toán là `ISO-8601`.
* **Số chỗ đã đặt:** Không lưu tĩnh `booked_count` trong JSON mà tính động qua `BookingService.booked_seats(tour_id)`.
* **Liên kết đối tác:** `TourPackage` lưu danh sách `partner_ids`; tầng Service nạp đối tượng `Hotel`/`Transport` khi gọi đa hình `calculate_cost()`.
* **Chính sách hoàn tiền:** Trước ngày đi `>= 7` ngày hoàn `100%`; `1–6` ngày hoàn `50%`; từ ngày đi trở đi (`<= 0` ngày) không cho phép hủy.
* **Giới hạn phạm vi có chủ ý:** Thuộc tính `rooms` của `Hotel` hiện chỉ mang tính mô tả thông tin khách sạn, hệ thống chưa ràng buộc kiểm tra tồn kho số phòng khi đặt tour.