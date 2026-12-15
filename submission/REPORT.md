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

Manifest lỗi thiếu `code_commit`. Thiếu trường này thì khó xác định đúng phiên bản mã để phát lại hoặc truy nguyên sự khác biệt. Bản phát lại GPU lệch tối đa 0,00004, trong dung sai 0,0001. Bản có lỗi thứ tự thông điệp lệch tối đa 0,22, với 2,67% phần tử vượt dung sai.

`det-v2` xử lý trung bình **27,13 ms** nhưng **15,67%** khung vượt ngân sách 33,3 ms. So với `det-v1`, Recall ở `night_rain` tăng **46,1 điểm phần trăm**, còn `day_occluded` giảm **7,3 điểm phần trăm**. Mức giảm ở cảnh góc khuất vượt ngưỡng 2 điểm phần trăm của cổng.

## 3. Vòng hở so với vòng kín (CP2)

| Planner | ADE vòng hở (m) | Điểm vòng kín | Tỷ lệ va chạm |
|---|---:|---:|---:|
| `EgoMLP` | 0,029659 | 0,723442 | 13,33% |
| `ConstVel` | 0,239291 | 0,053333 | 93,33% |
| `SafeRule` | 0,383460 | 0,985000 | 0% |
| `PercMLP_plus` | 0,658783 | 1,000000 | 0% |
| `PercMLP` | 0,957988 | 0,646667 | 20% |

`EgoMLP` đứng đầu vòng hở. `PercMLP_plus` đứng đầu vòng kín. Tương quan hạng Spearman là **−0,20**. `EgoMLP` tận dụng đà tốc độ gần đây để dự đoán tốt đoạn log, nhưng thiếu thông tin vật cản khi tự cầm lái. Với `PercMLP`, trần phanh 0,68 m/s² phản ánh các thao tác nhẹ trong dữ liệu học bắt chước. Khi phanh muộn, robot tự đưa mình vào trạng thái khoảng hở ngắn hơn và tốc độ áp sát cao hơn, làm lệch phân phối so với lúc huấn luyện.

## 4. Kịch bản và tác nhân phản ứng (CP3)

- `SafeRule` có **57/60** va chạm đuôi khi xe sau phát lại cứng và **0/60** khi xe sau phản ứng. Khi robot phanh để nhường vật cản, xe phát lại giữ tốc độ trong log, còn xe phản ứng giảm tốc theo khoảng cách và tốc độ áp sát.
- 90 đoạn log phủ **9/20 ô (45%)**. Dữ liệu tập trung ở khoảng hở rộng và tốc độ vừa, nên việc có thêm đoạn trong cùng ô vẫn để trống **11 ô**. Các tình huống khoảng hở ngắn và tốc độ cao cần được dựng thêm.
- Trên lưới 30 biến thể cắt ngang, `PercMLP` va chạm **30/30**, `PercMLP_plus` va chạm **0/30**. Trên lưới đã thử, khoảng hở 1,4 m của `PercMLP_plus` vẫn an toàn ở cả năm mức trễ đến 300 ms. `PercMLP` vẫn va chạm ở khoảng hở lớn nhất của lưới.

## 5. Thống kê, chẩn đoán và phiếu phát hành (CP4–CP5)

| Ứng viên | Thành công trên 60 kịch bản | Khoảng Wilson 95% |
|---|---:|---:|
| `v1` | 51/60 | 73,89% đến 91,90% |
| `v2_monolith` | 33/60 | 42,49% đến 66,91% |
| `v2_staged_patch` | 59/60 | 91,14% đến 99,71% |

Khoảng bootstrap theo cụm cảnh của `v2_staged_patch` là **95,00% đến 100,00%**. Có **10 cặp bất đồng** giữa `v1` và bản vá. Trong đó, bản vá cứu được 9 ca và làm trượt 1 ca mà `v1` đạt. Cần mở lại log của ca suy giảm đó trước khi triển khai thực tế. Với **0 va chạm trong 30 lượt độc lập**, cận trên 95% là **9,50%**.

Oracle Substitution xác định **khối nhận thức** là nút thắt lớn nhất. Khi thay riêng khối này bằng oracle, tỷ lệ thành công tăng **33,33 điểm phần trăm**. Mức tăng khi thay planner là **6,67 điểm phần trăm**. Việc chỉ bỏ độ trễ nhận diện trên cấu hình gốc cho kết quả thấp hơn **6,67 điểm phần trăm** trên chính bộ ca này.

Lá chắn bọc `PercMLP` dùng ngưỡng TTC **1,1 s** và độ lớn lệnh phanh **1,6 m/s²**. Trên 36 kịch bản kiểm tra tách riêng, tỷ lệ va chạm là **0/36**, điểm vòng kín trung bình là **1,00**.

| Ứng viên | Quyết định | Quy tắc trượt |
|---|---|---|
| `v2_monolith` | `ROLLBACK` | R2 thời gian thực, R3 Recall theo lát cắt, R4 Wilson, R5 an toàn lưới, R6 thử độ trễ |
| `v2_dagger_only` | `HOLD` | R2, R3, R4, R6 |
| `v2_staged_patch` | `PROMOTE` | Đạt cả 6 quy tắc |

Cổng chọn **`v2_staged_patch`** với hành động **`PROMOTE`**. Với `v2_monolith`, tỷ lệ va chạm lưới 100% vượt ngưỡng rollback 40%. `v2_dagger_only` qua được lưới nhưng vẫn dùng detector có tỷ lệ rớt khung và suy giảm Recall vượt ngưỡng.

| Cấu hình thử độ trễ | 0 ms | 100 ms | 200 ms |
|---|---:|---:|---:|
| `v1` | 85,00% | 85,00% | 85,00% |
| `v2` với detector chưa vá | 60,00% | 60,00% | 60,00% |
| `v2` đã vá | 98,33% | 98,33% | 98,33% |

Ba đường cong đều phẳng trong dải thử. Bản chưa vá đã ở 60% tại 0 ms, nên 200 ms trễ cộng thêm không giải thích mức thấp đó. Việc bỏ sót vật cản và độ trễ nhận diện nằm trong cấu hình detector; chẩn đoán oracle cho thấy việc bỏ sót là vấn đề nổi bật trên bộ dữ liệu này. R6 chỉ cung cấp bằng chứng trong phạm vi đã thử.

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
5. **Sai trên bộ dữ liệu này.** ADE giảm từ 0,957988 m xuống 0,658783 m. Trong mô hình mô phỏng, `PercMLP_plus` bám tốc độ hành trình khi trống và có phản ứng phanh mạnh hơn khi có vật cản. Kết quả gộp trên các cửa sổ log cho thấy ADE giảm, còn cơ chế đóng góp của mỗi loại cửa sổ cần được kiểm tra bằng cách tách nhóm.

Trước lần phát hành tiếp theo, ưu tiên thu thêm cảnh `day_occluded` có người hoặc xe cắt ngang ở khoảng cách ngắn. Giữ riêng một tập `night_rain` để xác nhận mức cải thiện Recall. Chạy `v2_staged_patch` ở chế độ bóng, để `v1` tiếp tục điều khiển. Ghi nhận ca bỏ sót, thời gian xử lý từng khung và những kịch bản hai phiên bản đưa ra quyết định khác nhau. Nếu độ trễ truyền lệnh đo được thường vượt phạm vi 200 ms đã thử, mở rộng quét trễ và ghép với các ca cắt ngang sát trước khi quyết định triển khai.
