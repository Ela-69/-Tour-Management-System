"""Giao diện Console quản lý Tour, Lịch trình và Phân công HDV/Đối tác - Thành viên A."""

from __future__ import annotations

from typing import Any

from tabulate import tabulate

from utils.exceptions import TourManagementError


class TourMenu:
    """Menu giao diện Console cho F01, F02 và gắn HDV/Đối tác vào tour."""

    def __init__(
        self,
        tour_service: Any,
        guide_service: Any = None,
        partner_service: Any = None,
        booking_service: Any = None,
    ) -> None:
        self._tour_service = tour_service
        self._guide_service = guide_service
        self._partner_service = partner_service
        self._booking_service = booking_service

    def run(self) -> None:
        """Vòng lặp menu quản lý tour."""
        while True:
            print("\n--- QUẢN LÝ TOUR DU LỊCH & LỊCH TRÌNH ---")
            print("1. Danh sách tất cả tour")
            print("2. Tạo tour mới")
            print("3. Cập nhật thông tin tour")
            print("4. Xóa tour")
            print("5. Tìm kiếm tour theo điểm đến")
            print("6. Quản lý lịch trình theo ngày (Thêm / Sửa / Xóa ngày)")
            print("7. Phân công hướng dẫn viên vào tour")
            print("8. Gắn / Gỡ dịch vụ đối tác (Khách sạn / Xe) vào tour")
            print("0. Quay lại menu chính")

            choice = input("Chọn thao tác (0-8): ").strip()
            try:
                if choice == "1":
                    self._list_tours()
                elif choice == "2":
                    self._create_tour()
                elif choice == "3":
                    self._update_tour()
                elif choice == "4":
                    self._delete_tour()
                elif choice == "5":
                    self._search_tours()
                elif choice == "6":
                    self._manage_itinerary()
                elif choice == "7":
                    self._assign_guide()
                elif choice == "8":
                    self._manage_partners()
                elif choice == "0":
                    break
                else:
                    print("[CẢNH BÁO] Lựa chọn không hợp lệ.")
            except TourManagementError as exc:
                print(f"[LỖI] {exc}")
            except ValueError as exc:
                print(f"[LỖI DỮ LIỆU] Giá trị nhập không hợp lệ: {exc}")

    def _print_tours_table(self, tours: list[Any]) -> None:
        if not tours:
            print("Chưa có dữ liệu tour nào.")
            return
        rows = []
        for t in tours:
            booked = (
                self._booking_service.booked_seats(t.id)
                if self._booking_service is not None
                else 0
            )
            rows.append(
                [
                    t.id,
                    t.name,
                    t.destination,
                    f"{t.start_date} -> {t.end_date}",
                    f"{t.base_price:,} VND",
                    f"{booked}/{t.max_capacity}",
                    t.get_status(booked).value,
                    t.guide_id or "Chưa gán",
                    ", ".join(t.partner_ids) if t.partner_ids else "Không",
                ]
            )
        headers = [
            "Mã",
            "Tên tour",
            "Điểm đến",
            "Thời gian",
            "Giá gốc",
            "Đã đặt",
            "Trạng thái",
            "HDV",
            "Đối tác",
        ]
        print(tabulate(rows, headers=headers, tablefmt="grid"))

    def _list_tours(self) -> None:
        self._print_tours_table(self._tour_service.get_all_tours())

    def _create_tour(self) -> None:
        name = input("Tên tour: ")
        destination = input("Điểm đến: ")
        start_date = input("Ngày khởi hành (YYYY-MM-DD): ")
        end_date = input("Ngày về (YYYY-MM-DD): ")
        base_price = int(input("Giá cơ bản/người (VND): "))
        max_capacity = int(input("Số chỗ tối đa: "))

        tour = self._tour_service.create_tour(
            name=name,
            destination=destination,
            start_date=start_date,
            end_date=end_date,
            base_price=base_price,
            max_capacity=max_capacity,
        )
        print(f"[THÀNH CÔNG] Đã tạo tour {tour.id}: {tour.name}")

    def _update_tour(self) -> None:
        tour_id = input("Nhập mã tour cần sửa (VD: T001): ").strip()
        print("Để trống nếu muốn giữ nguyên giá trị hiện tại:")
        name = input("Tên tour mới: ").strip() or None
        destination = input("Điểm đến mới: ").strip() or None
        start_date = input("Ngày khởi hành mới (YYYY-MM-DD): ").strip() or None
        end_date = input("Ngày về mới (YYYY-MM-DD): ").strip() or None
        price_raw = input("Giá cơ bản mới (VND): ").strip()
        cap_raw = input("Số chỗ tối đa mới: ").strip()

        base_price = int(price_raw) if price_raw else None
        max_capacity = int(cap_raw) if cap_raw else None

        tour = self._tour_service.update_tour(
            tour_id=tour_id,
            name=name,
            destination=destination,
            start_date=start_date,
            end_date=end_date,
            base_price=base_price,
            max_capacity=max_capacity,
        )
        print(f"[THÀNH CÔNG] Đã cập nhật tour {tour.id}.")

    def _delete_tour(self) -> None:
        tour_id = input("Nhập mã tour cần xóa: ").strip()
        self._tour_service.delete_tour(tour_id)
        print(f"[THÀNH CÔNG] Đã xóa tour {tour_id}.")

    def _search_tours(self) -> None:
        keyword = input("Nhập điểm đến cần tìm: ")
        results = self._tour_service.search_by_destination(keyword)
        self._print_tours_table(results)

    def _manage_itinerary(self) -> None:
        tour_id = input("Nhập mã tour: ").strip()
        tour = self._tour_service.get_tour(tour_id)
        print(f"\nLịch trình tour [{tour.id}] {tour.name} ({tour.duration_days()} ngày):")
        if tour.itinerary.days:
            for d in tour.itinerary.days:
                print(f"  - {d}")
        else:
            print("  (Chưa có ngày nào trong lịch trình)")

        print("\n1. Thêm ngày mới | 2. Sửa ngày | 3. Xóa ngày | 0. Quay lại")
        sub = input("Chọn: ").strip()
        if sub == "1":
            day_num = int(input("Số thứ tự ngày: "))
            title = input("Tiêu đề ngày: ")
            acts_raw = input("Các hoạt động (phân cách bằng dấu phẩy ','): ")
            activities = [a.strip() for a in acts_raw.split(",") if a.strip()]
            self._tour_service.add_day_plan(tour_id, day_num, title, activities)
            print(f"[THÀNH CÔNG] Đã thêm ngày {day_num} vào lịch trình.")
        elif sub == "2":
            day_num = int(input("Số thứ tự ngày cần sửa: "))
            title = input("Tiêu đề mới (Enter để bỏ qua): ").strip() or None
            acts_raw = input("Hoạt động mới (phân cách dấu ',', Enter để bỏ qua): ").strip()
            activities = (
                [a.strip() for a in acts_raw.split(",") if a.strip()]
                if acts_raw
                else None
            )
            self._tour_service.update_day_plan(tour_id, day_num, title, activities)
            print(f"[THÀNH CÔNG] Đã cập nhật ngày {day_num}.")
        elif sub == "3":
            day_num = int(input("Số thứ tự ngày cần xóa: "))
            self._tour_service.remove_day_plan(tour_id, day_num)
            print(f"[THÀNH CÔNG] Đã xóa ngày {day_num}.")

    def _assign_guide(self) -> None:
        tour_id = input("Nhập mã tour: ").strip()
        guide_id = input("Nhập mã hướng dẫn viên (VD: G001): ").strip()
        self._tour_service.assign_guide(tour_id, guide_id)
        print(f"[THÀNH CÔNG] Đã phân công HDV {guide_id} cho tour {tour_id}.")

    def _manage_partners(self) -> None:
        tour_id = input("Nhập mã tour: ").strip()
        print("1. Gắn đối tác vào tour | 2. Gỡ đối tác khỏi tour")
        sub = input("Chọn: ").strip()
        partner_id = input("Nhập mã đối tác (VD: H001 hoặc TR001): ").strip()
        if sub == "1":
            self._tour_service.add_partner(tour_id, partner_id)
            print(f"[THÀNH CÔNG] Đã gắn đối tác {partner_id} vào tour {tour_id}.")
        elif sub == "2":
            self._tour_service.remove_partner(tour_id, partner_id)
            print(f"[THÀNH CÔNG] Đã gỡ đối tác {partner_id} khỏi tour {tour_id}.")
