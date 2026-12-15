# Phần mở rộng · Day 28

## ST1 · Bootstrap theo cụm cảnh

Mỗi bộ có 60 lượt chia thành 15 cụm theo `cluster_id`. Chạy cùng cấu hình `v2_dagger_only` cho cả hai phép tính. Bootstrap theo lượt lấy lại 60 lượt riêng lẻ. Bootstrap theo cụm lấy lại 15 cụm và giữ đủ bốn lượt của mỗi cụm được chọn. Mỗi phép lấy 10.000 mẫu với seed 13.

| Bộ dữ liệu | Lượt đạt | CI 95% theo lượt | Độ rộng | CI 95% theo cụm | Độ rộng |
|---|---:|---:|---:|---:|---:|
| P1 | 36/60 | [0,4667; 0,7167] | 0,2500 | [0,4667; 0,7167] | 0,2500 |
| P2 | 57/60 | [0,8833; 1,0000] | 0,1167 | [0,9000; 1,0000] | 0,1000 |
| 2A202603628 | 36/60 | [0,4667; 0,7167] | 0,2500 | [0,4667; 0,7333] | 0,2667 |

Trên dữ liệu cá nhân, lấy mẫu theo cụm làm khoảng rộng thêm 1,67 điểm phần trăm. Ở P1 hai khoảng trùng nhau. Ở P2 khoảng theo cụm hẹp hơn 1,67 điểm phần trăm. Độ rộng phụ thuộc vào cách các lượt đạt và trượt phân bố trong từng cụm. Khi các lượt cùng cụm thường đạt hoặc trượt cùng nhau, lấy mẫu theo cụm giữ được sự biến động đó.

```bash
python -m stretch.cluster_bootstrap --data tests/fixtures/P1
python -m stretch.cluster_bootstrap --data tests/fixtures/P2
python -m stretch.cluster_bootstrap --data data/my_data
```

## ST2 · Tìm kịch bản lỗi bằng CEM

Chạy `PercMLP_plus` trên cùng miền cho hai phương pháp. Tốc độ đầu nằm trong 1,55–1,95 m/s, khoảng cắt ngang 1,35–3,35 m và trễ cộng thêm 0–0,8 s. Một lượt được tính là lỗi khi có va chạm hoặc TTC nhỏ nhất dưới 0,4 s.

CEM dùng 6 vòng, mỗi vòng 10 lượt. Vòng đầu lấy mẫu đều. Sau mỗi vòng, dùng ba ca có va chạm hoặc TTC thấp nhất để cập nhật phân phối cho vòng sau. Monte Carlo dùng 60 mẫu đều. Tổng cộng 120 lượt, seed 13.

| Phương pháp | Ca lỗi | Va chạm | Lượt gặp lỗi đầu tiên |
|---|---:|---:|---:|
| CEM | 43/60 | 22 | 5 |
| Monte Carlo đều | 20/60 | 10 | 2 |

Một ca CEM tìm được có tốc độ đầu 1,6900 m/s, khoảng cắt 1,7525 m và trễ cộng thêm 0,5866 s. Robot va chạm, TTC nhỏ nhất bằng 0.

CEM tìm được nhiều ca lỗi hơn khoảng 2,15 lần trên cùng số lượt. Monte Carlo gặp lỗi đầu tiên sớm hơn trong lần chạy này. Vì ba tham số thay đổi đồng thời, kết quả chỉ xác định được tổ hợp gây lỗi. Muốn đo riêng ảnh hưởng của độ trễ, cần giữ nguyên tốc độ và khoảng cắt rồi quét trễ.

```bash
python -m stretch.cem_hunter
```
