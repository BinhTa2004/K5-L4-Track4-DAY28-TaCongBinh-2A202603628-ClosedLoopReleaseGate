# Báo cáo & Phiếu phát hành v2 · Lab Day 28 (Buổi 13)

- **MSHV:** _(điền)_
- **Họ và tên:** _(điền)_
- **Lớp (L3/L4):** _(điền)_

## 1. Dự đoán

Điền 5 dự đoán **trước khi** chạy `python run.py all` (kiểm tra bằng `python run.py check CP0`):

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Bộ nhận thức `det-v2` có độ trễ trung bình ~27 ms (nhỏ hơn ngân sách 33,3 ms ở 30 Hz). Khi phát lại theo thời gian thực trên cảnh đông người, tỷ lệ rớt khung có bằng 0 % không? | _(điền)_ |
| 2 | Planner `EgoMLP` chỉ đọc lịch sử tốc độ 1,5 s qua của chính robot (không nhìn vật cản) sẽ xếp hạng cao hay thấp trên sai số L2 vòng hở? Và chuyện gì xảy ra khi cho tự cầm lái vòng kín? | _(điền)_ |
| 3 | Nếu giữ nguyên chuyển động đã ghi của xe bám đuôi trong log (phát lại không phản ứng), planner an toàn phanh sớm trước người đi bộ sẽ gặp hiện tượng gì? | _(điền)_ |
| 4 | Chạy thử 30 lượt đêm mưa không xảy ra va chạm nào (`0/30`): có đủ bằng chứng kết luận xác suất va chạm dưới 1 % ở mức tin cậy 95 % không? | _(điền)_ |
| 5 | Khi huấn luyện bù vòng kín bằng DAgger (`PercMLP_plus`), sai số L2 vòng hở so với nhật ký người lái sẽ đẹp hơn hay xấu đi so với `PercMLP`? | _(điền)_ |

## 2. Chặng 1 · Phát lại nhật ký và kiểm toán lát cắt (CP1)

- Trường còn thiếu trong thẻ kê khai lỗi (`incomplete_manifest`): _(điền)_ — hậu quả nếu thiếu trường này: _(điền)_
- Độ trễ trung bình của `det-v2` = _(điền)_ ms, nhưng tỷ lệ rớt khung thời gian thực `v2_frame_drop_rate` = _(điền)_.
- Lát cắt bị suy giảm trên `det-v2`: _(điền)_ (mức thay đổi Recall = _(điền)_).

## 3. Chặng 2 · Vòng hở so với Vòng kín (CP2)

- Hạng 1 vòng hở (L2 thấp nhất): _(điền)_ (`ADE` = _(điền)_ m) · Hạng 1 vòng kín: _(điền)_ (`score` = _(điền)_).
- Hệ số tương quan hạng Spearman `spearman_goodness_corr` = _(điền)_. Giải thích cơ chế shortcut của `EgoMLP` và covariate shift của `PercMLP` (đối chiếu `results/fig_cp2_open_vs_closed.png`): _(điền)_

## 4. Chặng 4 & 5 · Kịch bản và Tác nhân phản ứng (CP3)

- Số va chạm đuôi giả được loại bỏ khi chuyển từ `replay` sang `reactive`: _(điền)_ lượt.
- Độ bao phủ miền vận hành của 90 đoạn log tự nhiên: _(điền)_ / 20 ô (`coverage_ratio` = _(điền)_).
- Tỷ lệ ô va chạm trên lưới cắt ngang 30 biến thể: `PercMLP` = _(điền)_ so với `PercMLP_plus` = _(điền)_ (`results/fig_cp3_cutin_grid.png`).

## 5. Chặng 3, 6 & 7 · Thống kê Wilson, Oracle Substitution và Quyết định Cổng phát hành (CP4–CP5)

- Khoảng tin cậy Wilson 95 % trên 60 kịch bản ghép cặp: `v1` = _(điền)_, `v2_monolith` = _(điền)_, `v2_staged_patch` = _(điền)_; khoảng **Scene-Cluster Bootstrap 95 %** của `v2_staged_patch` = _(điền)_; số cặp bất đồng (`discordant_pairs`) = _(điền)_.
- Cận trên xác suất va chạm khi 0/30 lượt lỗi (`rule_of_three_upper_bound`) = _(điền)_.
- Kết quả **Oracle Substitution** trên dữ liệu MSHV của bạn: nút thắt số 1 là khối _(điền)_ (mức tăng thành công +_(điền)_).
- Tham số **lá chắn an toàn (`tune_safety_shield`)** bọc `PercMLP`: `shield_ttc_s` = _(điền)_ s, `shield_brake` = _(điền)_ m/s² → tỷ lệ va chạm trên 36 kịch bản held-out giảm xuống _(điền)_ (điểm vòng kín = _(điền)_).
- **Quyết định cuối cùng của Cổng phát hành 6 quy tắc (`results/release_sheet.json`):**
  - `v2_monolith`: quyết định = _(điền)_, các quy tắc bị chặn = _(điền)_.
  - `v2_dagger_only`: quyết định = _(điền)_, các quy tắc bị chặn = _(điền)_.
  - Phương án được chọn triển khai `selected_candidate` = _(điền)_ (`action` = _(điền)_).
- Bốn lỗi cài sẵn `B1`, `B2`, `B3`, `B4` đã sửa ở đâu và nếu để sót sẽ làm sai lệch phiếu phát hành thế nào? _(điền)_
