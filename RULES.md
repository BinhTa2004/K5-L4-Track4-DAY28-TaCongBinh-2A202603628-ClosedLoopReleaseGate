# Nội quy làm bài · Lab Day 28 (`t4d28`)

## 1. Tệp được phép sửa và tệp đóng băng

- **Được phép sửa:** `MSHV.txt`, 5 tệp trong `starter/` (`replay.py`, `open_vs_closed.py`, `scenarios.py`, `diagnosis.py`, `release_gate.py`), các tệp báo cáo trong `submission/` (`REPORT.md`, `REFLECTION.md`), thư mục `stretch/` và `submission/STRETCH.md` (nếu làm phần mở rộng).
- **Không được sửa (FROZEN):** Mọi tệp có trong `FROZEN.sha256` (`lib/*`, `data/generate.py`, `run.py`, `evaluate.py`, `tests/*`, `pyproject.toml`, `uv.lock`, `requirements.lock`, `Makefile`, `REPORT_TEMPLATE.md`, `REFLECTION_TEMPLATE.md`).

## 2. Quy định sử dụng công cụ AI

- Được phép dùng công cụ AI hỗ trợ tra cứu và giải thích, nhưng phải khai báo trung thực trong `submission/REFLECTION.md` và tự kiểm chứng kết quả bằng test.
- Học viên phải giải thích được mã nguồn và quyết định trên Phiếu phát hành khi vấn đáp ngẫu nhiên.

## 3. Điều kiện không công nhận bài nộp

- Sửa tệp trong `FROZEN.sha256` hoặc sửa tay tệp trong `results/`.
- Hard-code đáp án hoặc dùng dữ liệu `MSHV.txt` của người khác.
- Để lộ API key / token bí mật lên repo công khai.
