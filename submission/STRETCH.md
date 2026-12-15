# Phần mở rộng · Day 28

## ST1 · Bootstrap theo cụm cảnh

Chạy `v2_dagger_only` trên 60 lượt thuộc 15 cụm `cluster_id`. Hai cách lấy mẫu là chọn lại 60 lượt riêng lẻ hoặc chọn lại 15 cụm, mỗi cụm giữ cả 4 lượt. Mỗi cách chạy 10.000 mẫu với seed 13.

| Bộ dữ liệu | Lượt đạt | CI 95% theo lượt | Độ rộng | CI 95% theo cụm | Độ rộng |
|---|---:|---:|---:|---:|---:|
| P1 | 36/60 | [0,4667; 0,7167] | 0,2500 | [0,4667; 0,7167] | 0,2500 |
| P2 | 57/60 | [0,8833; 1,0000] | 0,1167 | [0,9000; 1,0000] | 0,1000 |
| 2A202603628 | 36/60 | [0,4667; 0,7167] | 0,2500 | [0,4667; 0,7333] | 0,2667 |

Khoảng theo cụm rộng thêm 1,67 điểm phần trăm trên dữ liệu cá nhân. P1 cho hai khoảng bằng nhau. Ở P2, khoảng theo cụm hẹp hơn 1,67 điểm. Mức chênh phụ thuộc vào cách các lượt đạt và trượt phân bố trong từng cụm.

```bash
python -m stretch.cluster_bootstrap --data tests/fixtures/P1
python -m stretch.cluster_bootstrap --data tests/fixtures/P2
python -m stretch.cluster_bootstrap --data data/my_data
```

## ST2 · Tìm kịch bản lỗi bằng CEM

Chạy `PercMLP_plus` trên cùng miền cho hai phương pháp. Tốc độ đầu nằm trong 1,55–1,95 m/s, khoảng cắt ngang 1,35–3,35 m và trễ cộng thêm 0–0,8 s. Một lượt được tính là lỗi khi có va chạm hoặc TTC nhỏ nhất dưới 0,4 s.

CEM chạy 6 vòng, mỗi vòng 10 lượt. Vòng đầu lấy mẫu đều. Các vòng sau lấy mẫu từ phân phối cập nhật theo ba ca tệ nhất ở vòng trước. Monte Carlo lấy đều 60 mẫu. Tổng cộng 120 lượt, seed 13.

| Phương pháp | Ca lỗi | Va chạm | Lượt gặp lỗi đầu tiên |
|---|---:|---:|---:|
| CEM | 43/60 | 22 | 5 |
| Monte Carlo đều | 20/60 | 10 | 2 |

Một ca CEM tìm được có tốc độ đầu 1,6900 m/s, khoảng cắt 1,7525 m và trễ cộng thêm 0,5866 s. Robot va chạm, TTC nhỏ nhất bằng 0.

Cùng 60 lượt, CEM tìm được số ca lỗi gấp 2,15 lần Monte Carlo. Monte Carlo gặp lỗi sớm hơn ngay ở lượt 2. Cả ba tham số thay đổi trong lần chạy này. Để đo riêng tác động của độ trễ, cần giữ nguyên tốc độ và khoảng cắt.

```bash
python -m stretch.cem_hunter
```
