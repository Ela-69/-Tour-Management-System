"""Giao diện Console điều hướng chính (MainMenu) - Thành viên A phụ trách."""

from __future__ import annotations

from typing import Any

from utils.exceptions import TourManagementError


class MainMenu:
    """Menu chính kết nối và điều hướng tới các phân hệ nghiệp vụ."""

    def __init__(
        self,
        tour_menu: Any,
        booking_menu: Any,
        tourist_menu: Any,
        guide_menu: Any,
        partner_menu: Any,
        stats_menu: Any,
    ) -> None:
        self._tour_menu = tour_menu
        self._booking_menu = booking_menu
        self._tourist_menu = tourist_menu
        self._guide_menu = guide_menu
        self._partner_menu = partner_menu
        self._stats_menu = stats_menu

    def run(self) -> None:
        """Vòng lặp hiển thị menu chính trên Console."""
        while True:
            print("\n" + "=" * 54)
            print("   HỆ THỐNG QUẢN LÝ TOUR DU LỊCH (TOUR MANAGEMENT)   ")
            print("=" * 54)
            print("1. Quản lý Tour du lịch & Lịch trình")
            print("2. Quản lý Khách du lịch")
            print("3. Quản lý Hướng dẫn viên")
            print("4. Quản lý Đối tác (Khách sạn & Vận chuyển)")
            print("5. Đặt tour, Thanh toán & Hủy booking")
            print("6. Báo cáo & Thống kê doanh thu")
            print("0. Thoát chương trình")
            print("-" * 54)

            choice = input("Chọn chức năng (0-6): ").strip()
            try:
                if choice == "1":
                    self._tour_menu.run()
                elif choice == "2":
                    self._tourist_menu.run()
                elif choice == "3":
                    self._guide_menu.run()
                elif choice == "4":
                    self._partner_menu.run()
                elif choice == "5":
                    self._booking_menu.run()
                elif choice == "6":
                    self._stats_menu.run()
                elif choice == "0":
                    print("Đã thoát hệ thống. Hẹn gặp lại!")
                    break
                else:
                    print("[CẢNH BÁO] Lựa chọn không hợp lệ. Vui lòng nhập số từ 0 đến 6.")
            except TourManagementError as exc:
                print(f"[LỖI NGHIỆP VỤ] {exc}")
            except Exception as exc:
                print(f"[LỖI] Đã xảy ra sự cố: {exc}")
