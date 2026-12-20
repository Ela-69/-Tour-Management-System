from typing import Any

from utils.exceptions import TourManagementError
from utils.formatters import print_table


class GuideMenu:
    def __init__(self, guide_service: Any) -> None:
        self._guide_service = guide_service

    def run(self) -> None:
        while True:
            print("\n--- QUẢN LÝ HƯỚNG DẪN VIÊN ---")
            print("1. Danh sách hướng dẫn viên")
            print("2. Thêm hướng dẫn viên mới")
            print("3. Cập nhật thông tin hướng dẫn viên")
            print("4. Xóa hướng dẫn viên")
            print("5. Tìm kiếm hướng dẫn viên")
            print("6. Tìm hướng dẫn viên rảnh theo khoảng ngày")
            print("0. Quay lại menu chính")

            choice = input("Chọn thao tác (0-6): ").strip()
            try:
                if choice == "1":
                    self._print_guides(self._guide_service.get_all_guides())
                elif choice == "2":
                    self._create_guide()
                elif choice == "3":
                    self._update_guide()
                elif choice == "4":
                    self._delete_guide()
                elif choice == "5":
                    keyword = input("Nhập tên, SĐT hoặc ngôn ngữ cần tìm: ")
                    self._print_guides(self._guide_service.search_guides(keyword))
                elif choice == "6":
                    self._find_available()
                elif choice == "0":
                    break
                else:
                    print("[CẢNH BÁO] Lựa chọn không hợp lệ.")
            except TourManagementError as exc:
                print(f"[LỖI] {exc}")
            except ValueError as exc:
                print(f"[LỖI DỮ LIỆU] Giá trị nhập không hợp lệ: {exc}")

    def _print_guides(self, guides: list[Any]) -> None:
        rows = [
            [
                g.id,
                g.name,
                g.phone,
                g.email,
                ", ".join(g.languages),
                f"{g.experience_years} năm",
                ", ".join(
                    f"{s['tour_id']} ({s['start_date']}->{s['end_date']})"
                    for s in g.schedule
                )
                or "Trống",
            ]
            for g in guides
        ]
        headers = ["Mã", "Họ tên", "SĐT", "Email", "Ngôn ngữ", "Kinh nghiệm", "Lịch công tác"]
        print_table(rows, headers, empty_message="Chưa có dữ liệu hướng dẫn viên.")

    def _create_guide(self) -> None:
        name = input("Họ tên: ")
        phone = input("Số điện thoại: ")
        email = input("Email: ")
        langs_raw = input("Ngôn ngữ (phân cách bằng dấu phẩy ','): ")
        languages = [item.strip() for item in langs_raw.split(",") if item.strip()]
        exp = int(input("Số năm kinh nghiệm: "))
        guide = self._guide_service.create_guide(
            name=name,
            phone=phone,
            email=email,
            languages=languages,
            experience_years=exp,
        )
        print(f"[THÀNH CÔNG] Đã thêm HDV {guide.id}: {guide.name}")

    def _update_guide(self) -> None:
        guide_id = input("Nhập mã HDV cần sửa (VD: G001): ").strip()
        print("Để trống nếu giữ nguyên:")
        name = input("Họ tên mới: ").strip() or None
        phone = input("SĐT mới: ").strip() or None
        email = input("Email mới: ").strip() or None
        langs_raw = input("Ngôn ngữ mới (phân cách dấu ','): ").strip()
        languages = [item.strip() for item in langs_raw.split(",") if item.strip()] if langs_raw else None
        exp_raw = input("Số năm kinh nghiệm mới: ").strip()
        experience_years = int(exp_raw) if exp_raw else None

        guide = self._guide_service.update_guide(
            guide_id=guide_id,
            name=name,
            phone=phone,
            email=email,
            languages=languages,
            experience_years=experience_years,
        )
        print(f"[THÀNH CÔNG] Đã cập nhật HDV {guide.id}.")

    def _delete_guide(self) -> None:
        guide_id = input("Nhập mã HDV cần xóa: ").strip()
        self._guide_service.delete_guide(guide_id)
        print(f"[THÀNH CÔNG] Đã xóa HDV {guide_id}.")

    def _find_available(self) -> None:
        start = input("Ngày bắt đầu (YYYY-MM-DD): ").strip()
        end = input("Ngày kết thúc (YYYY-MM-DD): ").strip()
        guides = self._guide_service.find_available_guides(start, end)
        self._print_guides(guides)
