"""Giao diện Console quản lý Khách du lịch - Chuyển giao từ Thành viên B sang Thành viên A."""

from __future__ import annotations

from typing import Any

from tabulate import tabulate

from utils.exceptions import TourManagementError


class TouristMenu:
    """Menu giao diện Console cho F03 (CRUD hồ sơ khách du lịch)."""

    def __init__(self, tourist_service: Any) -> None:
        self._tourist_service = tourist_service

    def run(self) -> None:
        """Vòng lặp menu quản lý khách du lịch."""
        while True:
            print("\n--- QUẢN LÝ HỒ SƠ KHÁCH DU LỊCH ---")
            print("1. Danh sách khách du lịch")
            print("2. Thêm khách du lịch mới")
            print("3. Cập nhật hồ sơ khách du lịch")
            print("4. Xóa khách du lịch")
            print("5. Tìm kiếm khách du lịch")
            print("0. Quay lại menu chính")

            choice = input("Chọn thao tác (0-5): ").strip()
            try:
                if choice == "1":
                    self._list_tourists()
                elif choice == "2":
                    self._create_tourist()
                elif choice == "3":
                    self._update_tourist()
                elif choice == "4":
                    self._delete_tourist()
                elif choice == "5":
                    self._search_tourists()
                elif choice == "0":
                    break
                else:
                    print("[CẢNH BÁO] Lựa chọn không hợp lệ.")
            except TourManagementError as exc:
                print(f"[LỖI] {exc}")

    def _print_tourists_table(self, tourists: list[Any]) -> None:
        if not tourists:
            print("Chưa có hồ sơ khách du lịch nào.")
            return
        rows = [
            [t.id, t.name, t.phone, t.email, t.id_number, t.nationality]
            for t in tourists
        ]
        headers = ["Mã", "Họ tên", "SĐT", "Email", "CCCD", "Quốc tịch"]
        print(tabulate(rows, headers=headers, tablefmt="grid"))

    def _list_tourists(self) -> None:
        self._print_tourists_table(self._tourist_service.get_all_tourists())

    def _create_tourist(self) -> None:
        name = input("Họ tên: ")
        phone = input("Số điện thoại: ")
        email = input("Email: ")
        id_number = input("Số CCCD (12 chữ số): ")
        nationality = input("Quốc tịch [mặc định Việt Nam]: ").strip() or "Việt Nam"

        tourist = self._tourist_service.create_tourist(
            name=name,
            phone=phone,
            email=email,
            id_number=id_number,
            nationality=nationality,
        )
        print(f"[THÀNH CÔNG] Đã thêm khách du lịch {tourist.id}: {tourist.name}")

    def _update_tourist(self) -> None:
        tourist_id = input("Nhập mã khách cần sửa (VD: TS001): ").strip()
        print("Để trống nếu giữ nguyên:")
        name = input("Họ tên mới: ").strip() or None
        phone = input("SĐT mới: ").strip() or None
        email = input("Email mới: ").strip() or None
        id_number = input("Số CCCD mới: ").strip() or None
        nationality = input("Quốc tịch mới: ").strip() or None

        tourist = self._tourist_service.update_tourist(
            tourist_id=tourist_id,
            name=name,
            phone=phone,
            email=email,
            id_number=id_number,
            nationality=nationality,
        )
        print(f"[THÀNH CÔNG] Đã cập nhật hồ sơ khách {tourist.id}.")

    def _delete_tourist(self) -> None:
        tourist_id = input("Nhập mã khách cần xóa: ").strip()
        self._tourist_service.delete_tourist(tourist_id)
        print(f"[THÀNH CÔNG] Đã xóa hồ sơ khách {tourist_id}.")

    def _search_tourists(self) -> None:
        keyword = input("Nhập tên, SĐT hoặc CCCD cần tìm: ")
        results = self._tourist_service.search_tourists(keyword)
        self._print_tourists_table(results)
