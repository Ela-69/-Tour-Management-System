from typing import Any

from utils.exceptions import TourManagementError
from utils.formatters import format_vnd, print_table


class PartnerMenu:
    def __init__(self, partner_service: Any) -> None:
        self._partner_service = partner_service

    def run(self) -> None:
        while True:
            print("\n--- QUẢN LÝ ĐỐI TÁC (KHÁCH SẠN & VẬN CHUYỂN) ---")
            print("1. Danh sách khách sạn")
            print("2. Thêm khách sạn mới")
            print("3. Cập nhật khách sạn")
            print("4. Xóa khách sạn")
            print("5. Danh sách phương tiện vận chuyển")
            print("6. Thêm phương tiện mới")
            print("7. Cập nhật phương tiện")
            print("8. Xóa phương tiện")
            print("9. Bật / tắt trạng thái khả dụng đối tác")
            print("0. Quay lại menu chính")

            choice = input("Chọn thao tác (0-9): ").strip()
            try:
                if choice == "1":
                    self._list_hotels()
                elif choice == "2":
                    self._create_hotel()
                elif choice == "3":
                    self._update_hotel()
                elif choice == "4":
                    self._delete_hotel()
                elif choice == "5":
                    self._list_transports()
                elif choice == "6":
                    self._create_transport()
                elif choice == "7":
                    self._update_transport()
                elif choice == "8":
                    self._delete_transport()
                elif choice == "9":
                    self._toggle_availability()
                elif choice == "0":
                    break
                else:
                    print("[CẢNH BÁO] Lựa chọn không hợp lệ.")
            except TourManagementError as exc:
                print(f"[LỖI] {exc}")
            except ValueError as exc:
                print(f"[LỖI DỮ LIỆU] Giá trị nhập không hợp lệ: {exc}")

    def _list_hotels(self) -> None:
        hotels = self._partner_service.get_all_hotels()
        rows = [
            [
                h.id,
                h.name,
                f"{h.stars} sao",
                h.rooms,
                format_vnd(h.price),
                "Sẵn sàng" if h.is_available else "Tạm ngưng",
            ]
            for h in hotels
        ]
        print_table(
            rows,
            ["Mã", "Tên khách sạn", "Hạng sao", "Số phòng", "Giá/phòng/đêm", "Trạng thái"],
            empty_message="Chưa có dữ liệu khách sạn.",
        )

    def _create_hotel(self) -> None:
        name = input("Tên khách sạn: ")
        stars = int(input("Hạng sao (1-5): "))
        rooms = int(input("Số phòng: "))
        price = int(input("Giá/phòng/đêm (VND): "))
        hotel = self._partner_service.create_hotel(
            name=name, price=price, stars=stars, rooms=rooms
        )
        print(f"[THÀNH CÔNG] Đã thêm khách sạn {hotel.id}: {hotel.name}")

    def _update_hotel(self) -> None:
        hotel_id = input("Nhập mã khách sạn (VD: H001): ").strip()
        print("Để trống nếu giữ nguyên:")
        name = input("Tên mới: ").strip() or None
        stars_raw = input("Hạng sao mới (1-5): ").strip()
        rooms_raw = input("Số phòng mới: ").strip()
        price_raw = input("Giá/phòng/đêm mới (VND): ").strip()
        hotel = self._partner_service.update_hotel(
            hotel_id=hotel_id,
            name=name,
            stars=int(stars_raw) if stars_raw else None,
            rooms=int(rooms_raw) if rooms_raw else None,
            price=int(price_raw) if price_raw else None,
        )
        print(f"[THÀNH CÔNG] Đã cập nhật khách sạn {hotel.id}.")

    def _delete_hotel(self) -> None:
        hotel_id = input("Nhập mã khách sạn cần xóa: ").strip()
        self._partner_service.delete_hotel(hotel_id)
        print(f"[THÀNH CÔNG] Đã xóa khách sạn {hotel_id}.")

    def _list_transports(self) -> None:
        transports = self._partner_service.get_all_transports()
        rows = [
            [
                t.id,
                t.name,
                t.vehicle_type,
                f"{t.capacity} chỗ",
                format_vnd(t.price),
                "Sẵn sàng" if t.is_available else "Tạm ngưng",
            ]
            for t in transports
        ]
        print_table(
            rows,
            ["Mã", "Tên nhà xe / gói", "Loại xe", "Sức chứa", "Giá/lượt/xe", "Trạng thái"],
            empty_message="Chưa có dữ liệu phương tiện vận chuyển.",
        )

    def _create_transport(self) -> None:
        name = input("Tên phương tiện / nhà xe: ")
        vehicle_type = input("Loại xe (VD: Limousine, Giường nằm): ")
        capacity = int(input("Sức chứa (số chỗ): "))
        price = int(input("Giá/chuyến/xe (VND): "))
        transport = self._partner_service.create_transport(
            name=name, vehicle_type=vehicle_type, capacity=capacity, price=price
        )
        print(f"[THÀNH CÔNG] Đã thêm phương tiện {transport.id}: {transport.name}")

    def _update_transport(self) -> None:
        transport_id = input("Nhập mã phương tiện (VD: TR001): ").strip()
        print("Để trống nếu giữ nguyên:")
        name = input("Tên mới: ").strip() or None
        vehicle_type = input("Loại xe mới: ").strip() or None
        capacity_raw = input("Sức chứa mới: ").strip()
        price_raw = input("Giá/chuyến/xe mới (VND): ").strip()
        transport = self._partner_service.update_transport(
            transport_id=transport_id,
            name=name,
            vehicle_type=vehicle_type,
            capacity=int(capacity_raw) if capacity_raw else None,
            price=int(price_raw) if price_raw else None,
        )
        print(f"[THÀNH CÔNG] Đã cập nhật phương tiện {transport.id}.")

    def _delete_transport(self) -> None:
        transport_id = input("Nhập mã phương tiện cần xóa: ").strip()
        self._partner_service.delete_transport(transport_id)
        print(f"[THÀNH CÔNG] Đã xóa phương tiện {transport_id}.")

    def _toggle_availability(self) -> None:
        partner_id = input("Nhập mã đối tác (VD: H001 hoặc TR001): ").strip()
        partner = self._partner_service.get_partner(partner_id)
        new_status = not partner.is_available
        updated = self._partner_service.set_availability(partner_id, new_status)
        label = "Sẵn sàng" if updated.is_available else "Tạm ngưng"
        print(f"[THÀNH CÔNG] Đã cập nhật {updated.id} -> {label}.")
