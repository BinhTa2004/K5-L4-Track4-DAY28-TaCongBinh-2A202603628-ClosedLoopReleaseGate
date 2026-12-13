# Cài đặt và chuẩn bị · Lab Day 28 (`t4d28`)

## Bước 0 · Tạo fork Public

1. Bấm **Fork** trên trang GitHub của repo bài lab về tài khoản cá nhân.
2. Đặt tên theo mẫu trong [SUBMISSION.md](SUBMISSION.md) và giữ chế độ hiển thị **Public**.
3. Clone bản fork về máy:

```bash
git clone https://github.com/<tai-khoan-cua-hoc-vien>/<ten-repo-fork>.git
cd <ten-repo-fork>
```

## Bước 1 · Cài môi trường Python

```bash
make setup
```

(Hoặc dùng `uv sync --locked` / `python -m venv .venv && .venv/bin/pip install --require-hashes -r requirements.lock`.)

## Bước 2 · Ghi MSHV và kiểm tra preflight

```bash
echo "20241234" > MSHV.txt
python run.py gen-data
python run.py init-report
python run.py preflight
```
