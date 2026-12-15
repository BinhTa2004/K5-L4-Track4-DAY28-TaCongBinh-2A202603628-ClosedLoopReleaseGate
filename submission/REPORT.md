# Báo cáo & Phiếu phát hành v2 · Lab Day 28 (Buổi 13)

- **MSHV** 2A202603628
- **Họ và tên** Tạ Công Bình
- **Lớp** L4

## 1. Dự đoán

Các dự đoán dưới đây được ghi trước lượt chạy trên dữ liệu MSHV, sau khi đã đọc tài liệu và chạy thử trên P1, P2.

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Tỷ lệ rớt khung của `det-v2` có bằng 0%? | Lớn hơn 0%. Một phần khung có thể quá 33,3 ms dù trung bình thấp hơn ngưỡng. |
| 2 | `EgoMLP` xếp hạng thế nào ở vòng hở và vòng kín? | Xếp cao ở vòng hở nhờ quán tính của tốc độ. Khi tự lái vòng kín, thứ hạng giảm vì policy thiếu thông tin về vật cản. |
| 3 | Điều gì xảy ra nếu xe phía sau phát lại cứng? | Xe sau có thể đâm vào đuôi robot khi robot phanh sớm, do tiếp tục chạy theo chuyển động trong log. |
| 4 | `0/30` va chạm có đủ để kết luận xác suất lỗi dưới 1% ở mức tin cậy 95%? | Chưa đủ. Cận trên sẽ gần 10%. |
| 5 | ADE vòng hở của `PercMLP_plus` thay đổi thế nào so với `PercMLP`? | Dự đoán tăng vì policy DAgger phanh sớm hơn hành vi thường thấy trong log. |

## 2. Phát lại nhật ký và kiểm toán lát cắt (CP1)

Manifest lỗi thiếu `code_commit`, nên khó xác định phiên bản mã đã chạy. Bản phát lại GPU lệch tối đa 0,00004 (dung sai 0,0001). Khi thứ tự thông điệp bị sai, độ lệch lên tới 0,22 và 2,67% phần tử vượt dung sai.

`det-v2` mất trung bình **27,13 ms** mỗi khung. Có **47/300 khung (15,67%)** vượt 33,3 ms. Recall tăng **46,1 điểm phần trăm** ở `night_rain` và giảm **7,3 điểm phần trăm** ở `day_occluded`. Cảnh góc khuất trượt ngưỡng giảm tối đa 2 điểm phần trăm.

## 3. Vòng hở so với vòng kín (CP2)

| Planner | ADE vòng hở (m) | Điểm vòng kín | Tỷ lệ va chạm |
|---|---:|---:|---:|
| `EgoMLP` | 0,029659 | 0,723442 | 13,33% |
| `ConstVel` | 0,239291 | 0,053333 | 93,33% |
| `SafeRule` | 0,383460 | 0,985000 | 0% |
| `PercMLP_plus` | 0,658783 | 1,000000 | 0% |
| `PercMLP` | 0,957988 | 0,646667 | 20% |

`EgoMLP` dẫn đầu vòng hở, còn `PercMLP_plus` dẫn đầu vòng kín. Spearman giữa hai bảng hạng là **−0,20**. `EgoMLP` dự đoán tốt trên log vì chỉ cần bám theo tốc độ gần đây. Khi tự lái, nó thiếu thông tin về vật cản. `PercMLP` học từ các lượt phanh nhẹ và bị giới hạn ở 0,68 m/s². Gặp ca cắt ngang sát, robot vẫn chạy nhanh khi khoảng hở đã ngắn. Trạng thái đó ít xuất hiện trong dữ liệu huấn luyện.

## 4. Kịch bản và tác nhân phản ứng (CP3)

- Với `SafeRule`, phát lại cứng gây **57/60** va chạm đuôi. Khi xe sau được phép phản ứng, con số giảm còn **0/60**. Xe phát lại cứ chạy theo log khi robot phanh để nhường đường.
- 90 đoạn log chỉ phủ **9/20 ô (45%)** vì phần lớn đoạn rơi vào vùng khoảng hở rộng, tốc độ vừa. Cần dựng thêm ca khoảng hở ngắn và tốc độ cao để bù **11 ô** trống.
- Trên 30 ca cắt ngang, `PercMLP` va chạm **30/30**, kể cả ở khoảng hở lớn nhất đã thử. `PercMLP_plus` va chạm **0/30** và qua được ca khoảng hở 1,4 m ở cả năm mức trễ đến 300 ms.

## 5. Thống kê, chẩn đoán và phiếu phát hành (CP4–CP5)

| Ứng viên | Thành công trên 60 kịch bản | Khoảng Wilson 95% |
|---|---:|---:|
| `v1` | 51/60 | 73,89% đến 91,90% |
| `v2_monolith` | 33/60 | 42,49% đến 66,91% |
| `v2_staged_patch` | 59/60 | 91,14% đến 99,71% |

Khoảng bootstrap theo cụm của `v2_staged_patch` là **95,00% đến 100,00%**. Trong **10 cặp bất đồng**, bản vá cứu được 9 ca và trượt 1 ca mà `v1` qua. Cần xem lại log của ca trượt này. Với **0 va chạm trong 30 lượt độc lập**, cận trên 95% là **9,50%**.

Thử thay từng khối bằng oracle cho thấy **nhận thức** là nút thắt lớn nhất. Tỷ lệ thành công tăng **33,33 điểm phần trăm** khi thay khối nhận thức, tăng **6,67 điểm** khi thay planner và giảm **6,67 điểm** khi chỉ bỏ trễ nhận diện.

Lá chắn của `PercMLP` dùng ngưỡng TTC **1,1 s** và mức phanh **1,6 m/s²**. Kết quả trên tập kiểm tra riêng là **0/36** va chạm và điểm vòng kín trung bình **1,00**.

| Ứng viên | Quyết định | Quy tắc trượt |
|---|---|---|
| `v2_monolith` | `ROLLBACK` | R2 thời gian thực, R3 Recall theo lát cắt, R4 Wilson, R5 an toàn lưới, R6 thử độ trễ |
| `v2_dagger_only` | `HOLD` | R2, R3, R4, R6 |
| `v2_staged_patch` | `PROMOTE` | Đạt cả 6 quy tắc |

Cổng chọn **`v2_staged_patch`**. `v2_monolith` bị rollback vì va chạm ở 100% ô, vượt ngưỡng 40%. `v2_dagger_only` qua được lưới nhưng detector vẫn rớt nhiều khung và giảm Recall ở góc khuất.

| Cấu hình thử độ trễ | 0 ms | 100 ms | 200 ms |
|---|---:|---:|---:|
| `v1` | 85,00% | 85,00% | 85,00% |
| `v2` với detector chưa vá | 60,00% | 60,00% | 60,00% |
| `v2` đã vá | 98,33% | 98,33% | 98,33% |

Cả ba đường đều phẳng từ 0 đến 200 ms. Bản chưa vá đã chỉ đạt 60% ngay ở 0 ms. Kết quả oracle cho thấy cần ưu tiên xử lý các ca detector bỏ sót. R6 mới kiểm tra tới 200 ms.

| Lỗi | Chỗ sửa | Ảnh hưởng nếu để sót |
|---|---|---|
| B1 | `replay.realtime_drop_rate` đếm từng khung vượt ngân sách | Trung bình thấp có thể che mất 15,67% khung trễ và làm R2 qua sai. |
| B2 | `open_vs_closed.closed_loop_score` cho điểm 0 khi va chạm | Một lượt va chạm nhưng đi được xa vẫn có điểm và làm lệch hạng vòng kín. |
| B3 | `diagnosis.rule_of_three_upper_bound` dùng cận trên nhị thức | 0 va chạm quan sát được sẽ bị báo sai thành rủi ro bằng 0. |
| B4 | `release_gate.stress_degradation_drop` lấy tỷ lệ ở 0 ms trừ tỷ lệ ở 200 ms | Khi hiệu năng giảm, báo cáo sẽ hiện mức suy giảm âm. |

## 6. Đối chiếu dự đoán và lộ trình khắc phục

1. **Đúng.** Có 15,67% khung quá 33,3 ms dù trung bình chỉ 27,13 ms.
2. **Đúng.** `EgoMLP` từ hạng 1 vòng hở xuống hạng 3 vòng kín, với 8/60 lượt va chạm.
3. **Đúng.** Chuyển xe sau từ phát lại cứng sang phản ứng loại bỏ 57 va chạm đuôi của `SafeRule`.
4. **Đúng.** Cận trên 9,50% lớn hơn mức 1% cần chứng minh.
5. **Sai.** ADE giảm từ 0,957988 m xuống 0,658783 m. `PercMLP_plus` giữ tốc độ hành trình khi đường trống và phanh mạnh hơn khi gặp vật cản. Bài này đo ADE gộp. Có thể tách hai nhóm cửa sổ để xem nhóm nào giảm nhiều hơn.

Thu thêm cảnh `day_occluded` có người hoặc xe cắt ngang sát. Giữ riêng một tập `night_rain` để kiểm tra Recall. Để `v1` tiếp tục điều khiển và chạy bản vá ở chế độ bóng. Ghi lại ca bỏ sót, thời gian xử lý mỗi khung và ca hai bản quyết định khác nhau. Nếu độ trễ đo được thường vượt 200 ms, thử lại ở mức trễ cao hơn với các ca cắt ngang sát.
