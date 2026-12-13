# Kiến trúc hệ thống · Lab Day 28 (`t4d28`)

```text
data/my_data/ (sinh từ MSHV.txt) + lib/sim.py (trình mô phỏng hành lang vòng kín)
 │
 ├── [CP1: starter/replay.py]         ──► Kiểm manifest, dung sai replay, rớt khung >33,3 ms & lát cắt
 ├── [CP2: starter/open_vs_closed.py] ──► Đo ADE vòng hở vs điểm lái vòng kín (đảo ngược thứ hạng!)
 ├── [CP3: starter/scenarios.py]      ──► Đo TTC, độ bao phủ ô 2D & tách va chạm giả của replay cứng + tìm biên thất bại
 ├── [CP4: starter/diagnosis.py]      ──► Khoảng Wilson, quy tắc 3/N, bảng 2×2, bootstrap theo cụm cảnh & Oracle Substitution
 └── [CP5: starter/release_gate.py]   ──► Cổng phát hành 6 quy tắc (PROMOTE / HOLD / ROLLBACK) + chỉnh lá chắn an toàn
                                                │
                                                ▼
                                   results/release_sheet.json
```
