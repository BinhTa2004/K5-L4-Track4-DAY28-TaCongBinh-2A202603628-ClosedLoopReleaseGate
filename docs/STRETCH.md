# Phần mở rộng (Stretch · tối đa +10 điểm) · Lab Day 28 (`t4d28`)

Đặt mã mở rộng trong `stretch/` và báo cáo tại `submission/STRETCH.md`.

## ST1 (+5 điểm) · Khoảng tin cậy Bootstrap theo cụm cảnh (Scene-Cluster Bootstrap)

Khi một đoạn phố 10 giây sinh ra nhiều cửa sổ đánh giá liên tiếp, giả định độc lập của công thức nhị thức làm khoảng tin cậy hẹp giả tạo. Viết `stretch/cluster_bootstrap.py` nhóm 60 kịch bản thành 15 cụm cảnh và so sánh độ rộng khoảng tin cậy 95 % giữa *frame/episode bootstrap* và *scene-cluster bootstrap*. Bạn có thể tái sử dụng hàm `scene_cluster_bootstrap_ci` đã cài ở CP4.

## ST2 (+5 điểm) · Săn biên va chạm hiếm bằng Cross-Entropy Method (CEM)

Viết `stretch/cem_hunter.py` tìm tổ hợp `(v_init, gap_cut, extra_delay_s)` nguy hiểm nhất làm `PercMLP_plus` xảy ra va chạm hoặc `min_ttc < 0,4 s` chỉ với ngân sách 120 lượt gọi `lib.sim.run_episode`, đối chiếu hiệu suất phát hiện lỗi với lấy mẫu Monte Carlo ngẫu nhiên đều. Lưu ý: ở dải `extra_delay_s` nhỏ (`≤ 0,2 s`) trục này gần như không làm đổi kết quả trên hành lang này; hãy báo cáo trung thực nếu CEM không tìm thấy ảnh hưởng của trễ, hoặc thử mở rộng dải lên `0,4–0,8 s`.
