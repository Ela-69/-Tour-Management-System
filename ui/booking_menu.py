"""Giao diện Console quản lý Đặt tour, Thanh toán và Hủy booking - Thành viên A."""

from __future__ import annotations

from typing import Any

from tabulate import tabulate

from utils.exceptions import TourManagementError


class BookingMenu:
    """Menu giao diện Console cho F06 (Đặt tour) và F07 (Thanh toán & Hủy booking)."""

    def __init__(
        self,
        booking_service: Any,
        tour_service: Any = None,
        tourist_service: Any = None,
    ) -> None:
        self._booking_service = booking_service
        self._tour_service = tour_service
        self._tourist_service = tourist_service

    def run(self) -> None:
        """Vòng lặp menu đặt tour và thanh toán."""
        while True:
            print("\n--- ĐẶT TOUR, THANH TOÁN & HỦY BOOKING ---")
            print("1. Danh sách tất cả booking")
            print("2. Tạo booking đặt tour mới")
            print("3. Thanh toán booking (một phần hoặc toàn bộ)")
            print("4. Hủy booking & Tính hoàn tiền")
            print("5. Xem chi tiết lịch sử thanh toán của booking")
            print("0. Quay lại menu chính")

            choice = input("Chọn thao tác (0-5): ").strip()
            try:
                if choice == "1":
                    self._list_bookings()
                elif choice == "2":
                    self._create_booking()
                elif choice == "3":
                    self._pay_booking()
                elif choice == "4":
                    self._cancel_booking()
                elif choice == "5":
                    self._view_booking_detail()
                elif choice == "0":
                    break
                else:
                    print("[CẢNH BÁO] Lựa chọn không hợp lệ.")
            except TourManagementError as exc:
                print(f"[LỖI] {exc}")
            except ValueError as exc:
                print(f"[LỖI DỮ LIỆU] Giá trị nhập không hợp lệ: {exc}")

    def _list_bookings(self) -> None:
        bookings = self._booking_service.get_all_bookings()
        if not bookings:
            print("Chưa có đơn đặt tour nào.")
            return
        rows = [
            [
                b.id,
                b.tourist_id,
                b.tour_id,
                b.num_people,
                f"{b.total_price:,} VND",
                f"{b.paid_amount():,} VND",
                f"{b.refunded:,} VND",
                b.status.value,
                b.payment_status().value,
            ]
            for b in bookings
        ]
        headers = [
            "Mã BK",
            "Mã khách",
            "Mã tour",
            "Số người",
            "Tổng tiền",
            "Đã trả",
            "Đã hoàn",
            "Trạng thái",
            "Thanh toán",
        ]
        print(tabulate(rows, headers=headers, tablefmt="grid"))

    def _create_booking(self) -> None:
        tourist_id = input("Nhập mã khách du lịch (VD: TS001): ").strip()
        tour_id = input("Nhập mã tour (VD: T001): ").strip()
        num_people = int(input("Nhập số lượng khách đặt: "))

        booking = self._booking_service.create_booking(
            tourist_id=tourist_id,
            tour_id=tour_id,
            num_people=num_people,
        )
        print(
            f"[THÀNH CÔNG] Đã tạo booking {booking.id} | "
            f"Tổng tiền: {booking.total_price:,} VND | Trạng thái: {booking.status.value}"
        )

    def _pay_booking(self) -> None:
        booking_id = input("Nhập mã booking cần thanh toán (VD: B001): ").strip()
        booking = self._booking_service.get_booking(booking_id)
        print(
            f"Tổng tiền: {booking.total_price:,} VND | "
            f"Đã trả: {booking.paid_amount():,} VND | "
            f"Còn thiếu: {booking.remaining_amount():,} VND"
        )
        amount = int(input("Nhập số tiền thanh toán (VND): "))
        method = input("Phương thức (CASH / TRANSFER / CARD) [mặc định CASH]: ").strip() or "CASH"

        updated = self._booking_service.pay(
            booking_id=booking_id,
            amount=amount,
            method=method,
        )
        print(
            f"[THÀNH CÔNG] Đã ghi nhận {amount:,} VND. "
            f"Trạng thái booking: {updated.status.value} | "
            f"Thanh toán: {updated.payment_status().value}"
        )

    def _cancel_booking(self) -> None:
        booking_id = input("Nhập mã booking cần hủy: ").strip()
        booking, refund_amount = self._booking_service.cancel_booking(booking_id)
        print(
            f"[THÀNH CÔNG] Đã hủy booking {booking.id}. "
            f"Số tiền hoàn trả: {refund_amount:,} VND | "
            f"Trạng thái thanh toán: {booking.payment_status().value}"
        )

    def _view_booking_detail(self) -> None:
        booking_id = input("Nhập mã booking cần xem: ").strip()
        booking = self._booking_service.get_booking(booking_id)
        print(f"\n{booking}")
        print(
            f"Đã thanh toán: {booking.paid_amount():,} VND | "
            f"Còn thiếu: {booking.remaining_amount():,} VND | "
            f"Đã hoàn: {booking.refunded:,} VND"
        )
        if booking.payments:
            print("Lịch sử các đợt thanh toán:")
            for idx, p in enumerate(booking.payments, start=1):
                print(f"  {idx}. {p}")
        else:
            print("Chưa có giao dịch thanh toán nào.")
