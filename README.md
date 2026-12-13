# Lab Day 28 (Buổi 13): Điểm trên log rất đẹp — có dám bấm nút phát hành bản v2?

AI20K K5, L3–L4, Giai đoạn 2, Track 4, Buổi 13: Đánh giá vòng kín và cải tiến. Hình thức: **cá nhân**, fork repo công khai, hoàn thiện mã và phiếu phát hành, đẩy kết quả lên fork **Public** và nộp đường dẫn lên LMS.

Tiếp nối Buổi 12 (Day 27), đội phát triển đề nghị phát hành gói nâng cấp **`v2`** lên 20 robot giao hàng trong khuôn viên trường. Gói `v2` gồm hai thay đổi cùng lúc:
1. Bộ nhận thức mới **`det-v2`** đã tăng mạnh Recall cảnh đêm mưa, nhưng nặng hơn và chưa được kiểm tra riêng trên cảnh góc tường che khuất (`day_occluded`).
2. Bộ lập kế hoạch tốc độ học từ nhật ký **`PercMLP`** (và ứng viên **`EgoMLP`**) đạt sai số L2 vòng hở trên log thấp hơn hẳn luật an toàn `SafeRule` đang chạy ở bản `v1`.

Đóng vai kỹ sư kiểm định phát hành (*Release & Evaluation Engineer*), học viên xây dựng chuỗi đánh giá 5 bước tương ứng với **Phiếu phát hành 7 chặng** của bài giảng: phát lại nhật ký → đối chiếu vòng hở và vòng kín → tác nhân phản ứng và lưới kịch bản → khoảng tin cậy Wilson và chẩn đoán nút thắt bằng Oracle Substitution → cổng phát hành tự động 6 quy tắc. Toàn bộ lõi mô phỏng hành lang giao hàng (`lib/sim.py`) đã được đóng gói sẵn bằng NumPy và chạy dưới 2 giây trên CPU laptop.

## Thời lượng và điểm

- Thời lượng trên lớp: 180–240 phút.
- Điểm phần chính gồm **70 điểm máy chấm (D)** và **30 điểm giảng viên chấm (J)**. Phần mở rộng (stretch) cộng tối đa +10 điểm; điểm cuối tối đa 100. Chi tiết tại [RUBRIC.md](RUBRIC.md).
- Điểm D chính thức được tính bằng cách chạy lại mã `starter/` trên **5 gói dữ liệu ẩn H1–H5** (có nút thắt cổ chai và phương án thắng cổng khác nhau để chống hard-code). Học viên chạy `python evaluate.py` để tự kiểm tra trên hai bộ fixture công khai `P1, P2`.

## Mục tiêu học tập

| # | Kết quả làm được sau bài lab | Kiểm tra tại |
|---|---|---|
| LO1 | Kiểm tra thẻ kê khai lần chạy (`run_manifest`), đối chiếu phát lại có dung sai, đo tỷ lệ rớt khung thời gian thực (> `33,3 ms`) và phát hiện suy giảm trên lát cắt bị che khuất | CP1 (`starter/replay.py`) |
| LO2 | Đo sai số ADE vòng hở và điểm lái vòng kín; chứng minh bằng số hiện tượng đảo ngược thứ hạng do bẫy shortcut vận tốc (`EgoMLP`) và lệch phân phối (`PercMLP`) | CP2 (`starter/open_vs_closed.py`) |
| LO3 | Tính `min_ttc`, đo độ bao phủ miền vận hành theo ô (`scenario_grid_coverage`) và tách va chạm đuôi giả do phát lại cứng khỏi tác nhân phản ứng | CP3 (`starter/scenarios.py`) |
| LO4 | Tính khoảng tin cậy Wilson 95 %, cận trên quy tắc `3/N`, bảng chạy cặp 2×2 và xác định khối gây nghẽn số 1 bằng **Oracle Substitution** | CP4 (`starter/diagnosis.py`) |
| LO5 | Cài cổng phát hành 6 quy tắc (`PROMOTE / HOLD / ROLLBACK`) kèm stress-test độ trễ 200 ms để chọn phương án triển khai an toàn | CP5 (`starter/release_gate.py`) |
| LO6 | Dùng kiểm thử để tìm và sửa 4 lỗi kỹ thuật cài sẵn (`B1`, `B2`, `B3`, `B4`) | CP1, CP2, CP4, CP5 |

## Liên kết với các ngày khác

- **Nhận từ các buổi trước:** Buổi 06 (`t4d21`) đặt nền tảng mốc thời gian và ngân sách độ trễ; Buổi 10–11 cung cấp khái niệm điều khiển vòng kín và policy học bắt chước; **Buổi 12 (`t4d27`)** bàn giao ứng viên `det-v2` đã cứu được lát cắt `night_rain`.
- **Khép vòng toàn khoá Track 4:** Lỗi phát hiện ở cổng phát hành Buổi 13 (lát cắt `day_occluded` và độ trễ 200 ms) quay trở lại thành yêu cầu thu thập dữ liệu của Buổi 04/12 và tối ưu suy luận của Buổi 05 (*data flywheel*).

## Đọc theo thứ tự

1. [RULES.md](RULES.md) · 2. [SETUP.md](SETUP.md) & [ENVIRONMENT.md](ENVIRONMENT.md) · 3. [CHECKPOINTS.md](CHECKPOINTS.md) & [GUIDE.md](GUIDE.md) · 4. [RUBRIC.md](RUBRIC.md) & [BENCHMARK.md](BENCHMARK.md) · 5. [SUBMISSION.md](SUBMISSION.md).

## Chuẩn bị trước buổi học

- Fork repo này sang tài khoản GitHub cá nhân ở chế độ **Public** ([SETUP.md](SETUP.md)).
- Cài Python 3.11–3.13 (tham chiếu 3.12) và chạy `make setup`. Không cần GPU, Docker hay khoá API.

## Bắt đầu nhanh

```bash
make setup
echo "20241234" > MSHV.txt          # thay bằng mã số học viên của chính mình
python run.py gen-data              # sinh dữ liệu kiểm thử riêng vào data/my_data/
python run.py init-report           # tạo submission/REPORT.md và REFLECTION.md
python run.py preflight             # kiểm tra môi trường
```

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

- `MSHV.txt` và 5 tệp mã đã hoàn thiện trong `starter/`.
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
├── data/generate.py        # bộ sinh dữ liệu kiểm thử theo MSHV (FROZEN)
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
