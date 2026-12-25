# Tour Management System (Hệ thống Quản lý Tour Du lịch)

Ứng dụng Console (CLI) quản lý tour du lịch viết bằng Python 3.10+, sử dụng dữ liệu mẫu JSON trong `data/sample/`.

## 1. Yêu cầu môi trường

- **Python:** 3.10+ (tương thích Windows, macOS, Linux)
- **Thư viện phụ thuộc** (`requirements.txt`):
  - `tabulate>=0.9.0`
  - `pytest>=8.0.0`

## 2. Cài đặt

```bash
# 1. Tải mã nguồn
git clone https://github.com/Ela-69/-Tour-Management-System.git
cd -Tour-Management-System

# 2. (Tùy chọn) Tạo và kích hoạt môi trường ảo
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 3. Cài đặt thư viện phụ thuộc
pip install -r requirements.txt
```

## 3. Khởi chạy ứng dụng

```bash
python main.py
```

Chương trình sử dụng đường dẫn tương đối (`Path(__file__).resolve().parent`) và tự nạp dữ liệu JSON mẫu từ thư mục `data/sample/` (không cần cấu hình tệp `.env` hay cài đặt cơ sở dữ liệu).

## 4. Chạy bộ kiểm thử tự động

```bash
# Chạy toàn bộ 36 test case
python -m pytest tests/test_all.py -v

# Lọc chạy riêng một nhóm test case (ví dụ TC11, TC12)
python -m pytest tests/test_all.py -k "tc11 or tc12" -v
```

## 5. Xử lý lỗi cài đặt thường gặp

- **`python` không được nhận diện:** Thử thay bằng `python3` (trên macOS/Linux) hoặc `py` (trên Windows).
- **Thiếu thư viện `tabulate` hoặc `pytest`:** Kiểm tra đã kích hoạt đúng môi trường ảo (nếu có) và chạy lại `pip install -r requirements.txt`.
