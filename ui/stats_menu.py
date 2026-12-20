from typing import Any

from utils.exceptions import TourManagementError
from utils.formatters import format_vnd, print_table


class StatsMenu:
    def __init__(self, statistics_service: Any) -> None:
        self._stats_service = statistics_service

    def run(self) -> None:
        while True:
            print("\n--- BÁO CÁO & THỐNG KÊ DOANH THU ---")
            print("1. Tổng quan doanh thu & đơn đặt tour")
            print("2. Doanh thu & số khách theo Tour")
            print("3. Doanh thu & số khách theo Tháng")
            print("4. Xuất báo cáo doanh thu theo Tour ra CSV")
            print("0. Quay lại menu chính")

            choice = input("Chọn thao tác (0-4): ").strip()
            try:
                if choice == "1":
                    self._show_summary()
                elif choice == "2":
                    self._show_by_tour()
                elif choice == "3":
                    self._show_by_month()
                elif choice == "4":
                    self._export_csv()
                elif choice == "0":
                    break
                else:
                    print("[CẢNH BÁO] Lựa chọn không hợp lệ.")
            except TourManagementError as exc:
                print(f"[LỖI] {exc}")
            except ValueError as exc:
                print(f"[LỖI DỮ LIỆU] Giá trị nhập không hợp lệ: {exc}")

    def _prompt_range(self) -> tuple[str | None, str | None]:
        start = input("Từ ngày khởi hành YYYY-MM-DD (Enter để bỏ qua): ").strip() or None
        end = input("Đến ngày khởi hành YYYY-MM-DD (Enter để bỏ qua): ").strip() or None
        return start, end

    def _show_summary(self) -> None:
        start, end = self._prompt_range()
        data = self._stats_service.summary(start_date=start, end_date=end)
        if data["total_bookings"] == 0:
            print("Chưa có dữ liệu booking để thống kê.")
            return
        rows = [
            ["Tổng số tour", data["total_tours"]],
            ["Tổng số booking", data["total_bookings"]],
            ["Booking hiệu lực", data["active_bookings"]],
            ["Booking đã hủy", data["cancelled_bookings"]],
            ["Tổng số khách (hiệu lực)", data["total_guests"]],
            ["Tổng tiền đã thu", format_vnd(data["total_paid"])],
            ["Tổng tiền đã hoàn", format_vnd(data["total_refunded"])],
            ["Doanh thu thực nhận", format_vnd(data["net_revenue"])],
        ]
        print_table(rows, ["Chỉ tiêu", "Giá trị"])

    def _show_by_tour(self) -> None:
        start, end = self._prompt_range()
        stats = self._stats_service.revenue_by_tour(start_date=start, end_date=end)
        rows = [
            [
                item["tour_id"],
                item["tour_name"],
                item["destination"],
                item["start_date"],
                item["booking_count"],
                item["cancelled_count"],
                item["total_guests"],
                format_vnd(item["refunded_total"]),
                format_vnd(item["revenue"]),
            ]
            for item in stats
        ]
        headers = [
            "Mã tour",
            "Tên tour",
            "Điểm đến",
            "Khởi hành",
            "BK hiệu lực",
            "BK hủy",
            "Số khách",
            "Đã hoàn",
            "Doanh thu thực",
        ]
        print_table(rows, headers, empty_message="Chưa có dữ liệu thống kê theo tour.")

    def _show_by_month(self) -> None:
        year_raw = input("Lọc theo năm (Enter để xem tất cả): ").strip()
        year = int(year_raw) if year_raw else None
        stats = self._stats_service.revenue_by_month(year=year)
        rows = [
            [
                item["month"],
                item["booking_count"],
                item["cancelled_count"],
                item["total_guests"],
                format_vnd(item["refunded_total"]),
                format_vnd(item["revenue"]),
            ]
            for item in stats
        ]
        headers = ["Tháng", "BK hiệu lực", "BK hủy", "Số khách", "Đã hoàn", "Doanh thu thực"]
        print_table(rows, headers, empty_message="Chưa có dữ liệu thống kê theo tháng.")

    def _export_csv(self) -> None:
        start, end = self._prompt_range()
        out_path = input("Đường dẫn tệp CSV [mặc định reports/revenue_by_tour.csv]: ").strip()
        dest = self._stats_service.export_report_csv(
            out_path or "reports/revenue_by_tour.csv",
            start_date=start,
            end_date=end,
        )
        print(f"[THÀNH CÔNG] Đã xuất báo cáo CSV tại: {dest}")
