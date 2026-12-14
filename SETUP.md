# Cài đặt và chuẩn bị · Lab Day 28 (`t4d28`)

## Bước 0 · Tạo fork Public

1. Bấm **Fork** trên trang GitHub của repo bài lab về tài khoản cá nhân.
2. Ngay trên màn hình tạo fork, sửa ô **Repository name** theo mẫu trong [SUBMISSION.md](SUBMISSION.md) (dùng MSHV của bạn), rồi bấm **Create fork**. Kiểm tra nhãn **Public** cạnh tên repo.
3. Clone bản fork về máy:

```bash
git clone https://github.com/<tai-khoan-cua-hoc-vien>/<ten-repo-fork>.git
cd <ten-repo-fork>
```

## Bước 1 · Cài môi trường Python

Cần Python `3.11`–`3.13` (tham chiếu `3.12`), không cần GPU hay Docker:

```bash
make setup
```

Nếu Windows không có `make`, chạy trực tiếp một trong hai cách:

```bash
uv sync --locked
# hoặc dùng venv chuẩn:
python -m venv .venv
.venv\Scripts\python -m pip install --require-hashes -r requirements.lock
```

(macOS/Linux: thay đường dẫn cuối bằng `.venv/bin/python -m pip install --require-hashes -r requirements.lock`.)

## Bước 2 · Kích hoạt môi trường, ghi MSHV và kiểm tra preflight

Kích hoạt môi trường ảo (nếu bỏ qua, `python run.py ...` có thể báo `ModuleNotFoundError: No module named 'numpy'`):

- macOS / Linux: `source .venv/bin/activate`
- Windows PowerShell: `.venv\Scripts\Activate.ps1` (hoặc chạy mọi lệnh bằng `.venv\Scripts\python ...`)

Phải kích hoạt trước MỌI lệnh `python run.py ...`. Cách chắc chắn nhất là gọi thẳng trình thông dịch trong venv, ví dụ `.venv/bin/python run.py preflight` (Windows: `.venv\Scripts\python run.py preflight`). Lưu ý: trong shell không tương tác (script, công cụ chạy từng lệnh riêng lẻ), `source .venv/bin/activate` KHÔNG được giữ lại giữa các lệnh, nên hãy dùng cách gọi thẳng này.

`MSHV.txt` chỉ chứa đúng một dòng là mã số học viên (4–20 ký tự chữ/số, không có dấu ngoặc kép). Cách ghi sau chạy được trên mọi hệ điều hành (thay `20241234` bằng MSHV của bạn), hoặc bạn tự mở tệp bằng trình soạn thảo văn bản:

```bash
python -c "open('MSHV.txt','w').write('20241234')"
python run.py gen-data
python run.py init-report
python run.py preflight
```

Khi mọi dòng đều in `ĐẠT`, môi trường đã sẵn sàng.

Sau `init-report`, hãy điền đủ 5 dự đoán trong `submission/REPORT.md` TRƯỚC khi chạy `python run.py all`. `python run.py check CP0` chỉ kiểm tra preflight và 5 ô dự đoán không rỗng, không đánh giá nội dung dự đoán.
