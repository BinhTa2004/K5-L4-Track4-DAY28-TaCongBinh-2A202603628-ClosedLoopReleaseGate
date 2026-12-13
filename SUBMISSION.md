# Hướng dẫn nộp bài · Lab Day 28 (`t4d28`)

## 1. Hình thức và đặt tên repo Public

Học viên làm bài cá nhân trên bản **fork Public** từ repo gốc của lớp:

- Mẫu tên repo trên GitHub cá nhân: `K5-<Level>-Track4-DAY28-HoVaTen-MSSV-ClosedLoopReleaseGate` (chọn `L3` hoặc `L4`, họ tên viết liền không dấu).
- Ví dụ: `K5-L4-Track4-DAY28-NguyenVanAn-20241234-ClosedLoopReleaseGate`.
- Repo **bắt buộc để chế độ Public** để giảng viên và hệ thống chấm truy cập được.
- Nộp trên LMS: **URL trang chính của repo fork Public** kèm **mã SHA đầy đủ (40 ký tự)** của commit nộp bài.

## 2. Danh sách tệp bắt buộc trong commit nộp

- `MSHV.txt` và toàn bộ mã trong `starter/*.py`.
- Toàn bộ bằng chứng trong `results/` do lệnh `python run.py all` sinh ra:
  - 7 tệp JSON: `cp1_replay.json`, `cp2_open_vs_closed.json`, `cp3_scenarios.json`, `cp4_diagnosis.json`, `cp5_release_gate.json`, `release_sheet.json`, `run_status.json`.
  - 4 biểu đồ PNG: `fig_cp2_open_vs_closed.png`, `fig_cp3_cutin_grid.png`, `fig_cp4_oracle_latency.png`, `fig_cp5_release_gate.png`.
- `submission/REPORT.md` và `submission/REFLECTION.md` đã điền hoàn chỉnh (không còn chuỗi `_(điền)_`).

## 3. Kiểm tra và đẩy bài lên GitHub

```bash
python run.py all
python evaluate.py
python run.py submit-check
git add -- MSHV.txt starter/ results/ submission/
git commit -m "CP6: complete t4d28 release sheet and report"
git push -u origin HEAD
git rev-parse HEAD
```

Mở URL repo trong cửa sổ ẩn danh (Incognito) để xác nhận repo ở chế độ **Public** và hiển thị đủ biểu đồ, mã nguồn và báo cáo trước khi nộp link lên LMS.
