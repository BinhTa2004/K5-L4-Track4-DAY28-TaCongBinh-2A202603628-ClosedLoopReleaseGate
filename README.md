# Lab Day 28 (Buổi 13): Điểm trên log rất đẹp — có dám bấm nút phát hành bản v2?

AI20K K5, L3–L4, Giai đoạn 2, Track 4, Buổi 13: Đánh giá vòng kín và cải tiến. Hình thức: **cá nhân**, fork repo công khai, hoàn thiện mã và phiếu phát hành, đẩy kết quả lên fork **Public** và nộp đường dẫn lên LMS.

Tiếp nối Buổi 12 (Day 27), đội phát triển đề nghị phát hành gói nâng cấp **`v2`** lên 20 robot giao hàng trong khuôn viên trường. Gói `v2` gồm hai thay đổi cùng lúc:
1. Bộ nhận thức mới **`det-v2`** đã tăng mạnh Recall cảnh đêm mưa, nhưng nặng hơn và chưa được kiểm tra riêng trên cảnh góc tường che khuất (`day_occluded`).
2. Bộ lập kế hoạch tốc độ học từ nhật ký **`PercMLP`** (và ứng viên **`EgoMLP`**) đạt sai số L2 vòng hở trên log thấp hơn hẳn luật an toàn `SafeRule` đang chạy ở bản `v1`.

Bạn đóng vai kỹ sư kiểm định phát hành (*Release & Evaluation Engineer*) và xây dựng chuỗi đánh giá 5 bước, tương ứng với **Phiếu phát hành 7 chặng** của bài giảng:

1. Phát lại nhật ký.
2. Đối chiếu vòng hở và vòng kín.
3. Tác nhân phản ứng và lưới kịch bản.
4. Khoảng tin cậy Wilson và chẩn đoán nút thắt.
5. Cổng phát hành tự động 6 quy tắc.

Chẩn đoán nút thắt dùng kỹ thuật *Oracle Substitution* (xem bảng thuật ngữ bên dưới). Lõi mô phỏng hành lang giao hàng (`lib/sim.py`) đã viết sẵn bằng NumPy; mỗi lệnh `python run.py all` hoặc `python evaluate.py` chạy khoảng 2,5 giây trên CPU laptop (tuỳ máy).

### Thuật ngữ cần biết

| Thuật ngữ | Nghĩa đơn giản |
|---|---|
| *Oracle Substitution* | Thay từng khối của hệ thống (ví dụ nhận thức, lập kế hoạch) bằng một khối "lý tưởng" biết đáp án, rồi xem điểm tăng bao nhiêu. Khối nào thay vào mà điểm tăng nhiều nhất chính là nút thắt số 1. |
| *Scene-Cluster Bootstrap* | Cách ước lượng khoảng tin cậy khi nhiều lượt chạy cùng thuộc một cảnh (nên giống nhau): lấy mẫu lại có hoàn lại theo **cả cảnh**, không theo từng lượt riêng lẻ. |
| *Covariate shift* (lệch phân phối) | Dữ liệu lúc chạy thật khác dữ liệu lúc huấn luyện (ví dụ gặp cảnh góc khuất mà log ít có), nên điểm trên log không còn đúng. |
| *Shortcut* (đường tắt) | Mô hình học một mẹo dễ nhưng không đúng bản chất (ví dụ chỉ đoán theo vận tốc cũ của robot, không nhìn vật cản): điểm trên log đẹp nhưng lái thật thì hỏng. |
| *Shadow mode* (chạy bóng) | Chạy bản mới song song với bản đang dùng nhưng chưa cho điều khiển robot, chỉ ghi lại để so sánh trước khi quyết định phát hành. |

## Thời lượng và điểm

- Thời lượng trên lớp: 180–240 phút. Thời lượng từng checkpoint trong [CHECKPOINTS.md](CHECKPOINTS.md) là ước lượng cho người mới (gồm đọc tài liệu, chạy thử và điền báo cáo); riêng phần viết code thường ngắn hơn nhiều.
- Điểm phần chính gồm **70 điểm máy chấm (D)** và **30 điểm giảng viên chấm (J)**. Phần mở rộng (stretch) cộng tối đa +10 điểm; điểm cuối tối đa 100. Chi tiết tại [RUBRIC.md](RUBRIC.md).
- Điểm D chính thức được tính bằng cách chạy lại mã `starter/`: **55 điểm** trên bộ kiểm thử ẩn và 5 gói dữ liệu ẩn `H1–H5` (có nút thắt cổ chai và phương án thắng cổng khác nhau để chống hard-code); **15 điểm** cho *thử thách mở* `safe_policy_action` (cuối `starter/release_gate.py`), chấm trên gói Release Pack `E1–E5` mà giảng viên phát cuối buổi (`t4d28-final-eval-pack.zip`, không nằm trong repo này). Bạn chạy `python evaluate.py` để tự kiểm tra trên hai bộ dữ liệu kiểm thử mẫu công khai (fixture) `P1, P2`; khi đã có gói Release Pack, chạy thêm `python evaluate.py --pack <đường-dẫn-tới-tệp-zip>`.

## Mục tiêu học tập

| # | Kết quả làm được sau bài lab | Kiểm tra tại |
|---|---|---|
| LO1 | Kiểm tra hồ sơ cấu hình lần chạy (`run_manifest`), đối chiếu phát lại có dung sai, đo tỷ lệ rớt khung thời gian thực (> `33,3 ms`) và phát hiện suy giảm trên lát cắt bị che khuất | CP1 (`starter/replay.py`) |
| LO2 | Đo sai số dịch chuyển trung bình (ADE, *Average Displacement Error*) ở vòng hở và điểm lái vòng kín; chứng minh bằng số hiện tượng đảo ngược thứ hạng do bẫy shortcut vận tốc (`EgoMLP`) và lệch phân phối (`PercMLP`) | CP2 (`starter/open_vs_closed.py`) |
| LO3 | Tính thời gian tới va chạm nhỏ nhất (`min_ttc`, *Time-To-Collision*), đo độ bao phủ miền vận hành theo ô (`scenario_grid_coverage`) và tách va chạm đuôi giả do phát lại cứng khỏi tác nhân phản ứng | CP3 (`starter/scenarios.py`) |
| LO4 | Tính khoảng tin cậy Wilson 95 %, cận trên quy tắc `3/N`, bảng đối chiếu ghép cặp 2×2 (so sánh 2 phiên bản trên cùng bộ kịch bản) và xác định khối gây nghẽn số 1 bằng **Oracle Substitution** | CP4 (`starter/diagnosis.py`) |
| LO5 | Cài cổng phát hành 6 quy tắc (`PROMOTE / HOLD / ROLLBACK`) kèm stress-test cộng thêm độ trễ 200 ms (cổng an toàn dự phòng, xem lưu ý ở `BENCHMARK.md`) để chọn phương án triển khai an toàn | CP5 (`starter/release_gate.py`) |
| LO6 | Dùng kiểm thử để tìm và sửa 4 lỗi kỹ thuật cài sẵn (`B1`, `B2`, `B3`, `B4`) | CP1, CP2, CP4, CP5 |

## Liên kết với các ngày khác

- **Nhận từ các buổi trước:** Buổi 06 (`t4d21`) đặt nền tảng mốc thời gian và ngân sách độ trễ; Buổi 10–11 cung cấp khái niệm điều khiển vòng kín và policy học bắt chước; **Buổi 12 (`t4d27`)** bàn giao ứng viên `det-v2` đã cứu được lát cắt `night_rain`.
- **Khép vòng toàn khoá Track 4:** Lỗi phát hiện ở cổng phát hành Buổi 13 (lát cắt `day_occluded` và độ trễ nhận diện của `det-v2`; mức trễ truyền lệnh thêm 200 ms chỉ là cổng dự phòng, xem `BENCHMARK.md`) quay trở lại thành yêu cầu thu thập dữ liệu của Buổi 04/12 và tối ưu suy luận của Buổi 05 (*data flywheel*).

## Đọc theo thứ tự

1. [RULES.md](RULES.md): tệp được sửa, tệp đóng băng (`FROZEN.sha256`), quy định dùng AI.
2. [SETUP.md](SETUP.md) và [ENVIRONMENT.md](ENVIRONMENT.md): tạo fork Public, cài môi trường, ghi MSHV.
3. [CHECKPOINTS.md](CHECKPOINTS.md) và [GUIDE.md](GUIDE.md): trình tự CP0–CP6 và gợi ý gỡ lỗi.
4. [RUBRIC.md](RUBRIC.md) và [BENCHMARK.md](BENCHMARK.md): biểu điểm, định nghĩa chỉ số và ngưỡng.
5. [SUBMISSION.md](SUBMISSION.md): kiểm tra, đẩy lên fork Public và nộp link lên LMS.
6. Tra cứu khi cần: [data/README.md](data/README.md) (mô tả dữ liệu), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (luồng xử lý), [docs/CONTRACTS.md](docs/CONTRACTS.md) (danh sách hàm cần cài), [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) (xử lý sự cố), [docs/STRETCH.md](docs/STRETCH.md) (phần cộng điểm).

## Chuẩn bị trước buổi học

- Fork repo này sang tài khoản GitHub cá nhân ở chế độ **Public** ([SETUP.md](SETUP.md)).
- Cài Python 3.11–3.13 (tham chiếu 3.12) và chạy `make setup` (Windows không có `make`: xem [SETUP.md](SETUP.md)). Không cần GPU, Docker hay khoá API.

## Bắt đầu nhanh

```bash
make setup
source .venv/bin/activate           # Windows PowerShell: .venv\Scripts\Activate.ps1
python -c "open('MSHV.txt','w').write('20241234')"   # thay 20241234 bằng MSHV của bạn
python run.py gen-data              # sinh dữ liệu kiểm thử riêng vào data/my_data/
python run.py init-report           # tạo submission/REPORT.md và REFLECTION.md
python run.py preflight             # kiểm tra môi trường
```

Lưu ý:

- **Phải kích hoạt `.venv` trước mọi lệnh `python run.py ...`**, nếu không sẽ gặp `ModuleNotFoundError: No module named 'numpy'`. Cách chắc chắn nhất là luôn gọi thẳng `.venv/bin/python run.py ...` (Windows: `.venv\Scripts\python run.py ...`). Trong shell không tương tác (script, công cụ chạy từng lệnh riêng lẻ), lệnh `source .venv/bin/activate` KHÔNG được giữ lại giữa các lệnh, nên hãy dùng cách gọi thẳng này.
- **`init-report` và dự đoán:** sau khi chạy `init-report`, hãy điền đủ 5 dự đoán ở mục 1 của `submission/REPORT.md` TRƯỚC khi chạy `python run.py all` (dự đoán là để so với kết quả thật, điền sau sẽ mất ý nghĩa).
- **`check CP0` chỉ kiểm tra môi trường (preflight) và 5 ô dự đoán không rỗng**; nó không đọc nội dung. Tương tự `submit-check` chỉ kiểm tra tệp nộp đủ, bằng chứng hợp lệ và báo cáo không còn ô `_(điền)_`, KHÔNG chấm nội dung báo cáo (điểm báo cáo do người chấm).
- **CP0 là bước cài đặt và điền dự đoán, không có gợi ý (hint):** `python run.py hint CP0` chỉ in ghi chú ngắn trong [GUIDE.md](GUIDE.md); gợi ý kỹ thuật bắt đầu từ CP1.

## Các bước thực hiện

| Bước | Lệnh tự kiểm tra | Tệp làm việc | Đầu ra chính |
|---|---|---|---|
| CP0 | `python run.py check CP0` | `MSHV.txt`, `submission/REPORT.md` | 5 dự đoán ban đầu |
| CP1 | `python run.py check CP1` | `starter/replay.py` (+ sửa `B1`) | `results/cp1_replay.json` |
| CP2 | `python run.py check CP2` | `starter/open_vs_closed.py` (+ sửa `B2`) | `results/cp2_open_vs_closed.json`, `fig_cp2_open_vs_closed.png` |
| CP3 | `python run.py check CP3` | `starter/scenarios.py` | `results/cp3_scenarios.json`, `fig_cp3_cutin_grid.png` |
| CP4 | `python run.py check CP4` | `starter/diagnosis.py` (+ sửa `B3`) | `results/cp4_diagnosis.json`, `fig_cp4_oracle_latency.png` |
| CP5 | `python run.py check CP5` | `starter/release_gate.py` (+ sửa `B4`) | `results/cp5_release_gate.json`, `release_sheet.json`, `fig_cp5_release_gate.png` |
| CP6 | `python run.py all && python evaluate.py && python run.py submit-check` | `submission/REPORT.md`, `REFLECTION.md` | Phiếu phát hành hoàn chỉnh trên fork Public |

## Sản phẩm cần nộp

- `MSHV.txt` và 5 tệp mã đã hoàn thiện trong `starter/` (gồm cả hàm thử thách mở `safe_policy_action` nếu bạn làm).
- Toàn bộ tệp JSON và PNG trong `results/` do `python run.py all` sinh ra (kèm `release_sheet.json` và `run_status.json`).
- `submission/REPORT.md` và `submission/REFLECTION.md` đã điền đầy đủ.

## Cấu trúc repo

```text
.
├── README.md SETUP.md ENVIRONMENT.md GUIDE.md CHECKPOINTS.md RUBRIC.md
├── SUBMISSION.md RULES.md BENCHMARK.md REPORT_TEMPLATE.md REFLECTION_TEMPLATE.md
├── pyproject.toml uv.lock requirements.lock Makefile FROZEN.sha256
├── run.py                  # CLI điều phối duy nhất của lab
├── evaluate.py             # chấm thử công khai trên fixture P1, P2
├── lib/                    # trình mô phỏng hành lang vòng kín & vẽ hình (FROZEN)
├── data/                   # generate.py (bộ sinh dữ liệu theo MSHV, FROZEN) và README.md
├── docs/                   # ARCHITECTURE, CONTRACTS, STRETCH, TROUBLESHOOTING
├── starter/                # 5 tệp học viên sửa: replay, open_vs_closed, scenarios, diagnosis, release_gate
├── tests/                  # bộ pytest công khai và fixtures/P1, P2 (FROZEN)
├── results/                # đầu ra JSON và PNG theo dõi bằng Git
└── submission/             # REPORT.md và REFLECTION.md của học viên
```

## Quy định

Chỉ sửa các tệp được liệt kê trong [RULES.md](RULES.md). Không sửa bất kỳ tệp nào nằm trong `FROZEN.sha256`.

## Nộp bài

Đẩy mã, `results/` và `submission/` lên repo fork **Public** trên GitHub cá nhân và nộp URL repo kèm SHA commit 40 ký tự lên LMS theo [SUBMISSION.md](SUBMISSION.md).

## Xử lý sự cố

Xem [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) hoặc chạy `python run.py hint CP<n>`.
