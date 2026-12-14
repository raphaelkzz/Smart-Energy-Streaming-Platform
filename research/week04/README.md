# Báo cáo tuần 4 — Thiết kế dữ liệu và cách chạy thử có thể lặp lại

Ngày thực hiện: **30/09/2026**. Sinh viên: **Trần Võ Anh Khoa — MSSV 22133031**.

## Kết quả công việc

Đã hoàn thành sản phẩm tuần 4 theo lộ trình: sơ đồ xử lý, quy tắc bản ghi và thời gian, cách nhận biết dữ liệu trùng/đến muộn, cấu hình phát lại cố định và công cụ kiểm tra ngoại tuyến. Phần này chuẩn bị cho việc nối tập sáu tháng vào pipeline ở tuần 5.

| Việc trong kế hoạch | Việc đã làm | Kết quả kiểm tra |
|---|---|---|
| Thống nhất cấu trúc dữ liệu | Định nghĩa bản tin phiên bản 2, mã số đo, mã lần chạy và đơn vị điện | 347.520 số đo có 347.520 ID riêng; giữ nguyên chữ số công suất |
| Thống nhất thời gian | Giữ giờ nguồn, tạo trục thời gian mô phỏng riêng, quy định đầu/cuối khoảng | Kiểm tra đủ lưới 15 phút, biên chia dữ liệu và mốc cuối |
| Xử lý ngày đổi giờ | Giữ dữ liệu để kiểm tra pipeline, đánh dấu để bỏ khỏi đánh giá tiêu thụ thông thường | 1.920 số đo được đánh dấu; còn 345.600 số đo đủ điều kiện theo quy tắc thời gian |
| Xử lý trùng và đến muộn | Tạo lịch gửi bản sao, bản xung đột và trì hoãn gửi | Bảy kịch bản nhỏ cho kết quả mong đợi |
| Kiểm tra kết thúc dữ liệu | Thiết kế bản ghi đuôi để đẩy mốc chốt qua khoảng đo cuối | Không đuôi: còn 40 khoảng mở; có đuôi: đủ 160 khoảng được chốt trong mô hình |
| Bảo đảm có thể làm lại | Khóa checksum đầu vào, seed và lưu lịch phát/kết quả tham chiếu | Chạy hai lần, toàn bộ báo cáo checksum giống nhau |

Các con số 160 và 40 thuộc bộ thử nhỏ **8 mốc đầu của 20 công tơ**. Toàn bộ 347.520 số đo chỉ được kiểm tra cấu trúc, mã, thời gian, cách chia và mặt nạ; chưa phát toàn bộ qua broker hoặc đo hiệu năng.

## Sơ đồ bàn giao

```mermaid
flowchart TD
    A["CSV UCI tuần 3: 347.520 số đo"] --> B["Kiểm checksum, thứ tự, split và ngày đổi giờ"]
    B --> C["Giữ giờ nguồn; tạo ID và thời gian mô phỏng"]
    C --> D["Kiểm toàn bộ; ghi checksum và ví dụ biên"]
    C --> E["160 số đo đầu: tạo 7 lịch phát thử"]
    E --> F["Mô hình ngoại tuyến: trùng, trễ và khoảng cuối"]
    F --> G["Lưu kết quả mong đợi để đối chiếu"]
    E -. "Tích hợp tuần 5" .-> H["Redpanda → Flink → ClickHouse"]
    H -. "Đối chiếu tuần 5" .-> G
```

## Bằng chứng và tài liệu

- [Quy tắc dữ liệu và thời gian](DATA_CONTRACT.md): trường dữ liệu, khóa, DST, chia dữ liệu, số đo và dung sai.
- [Cách phát lại và kiểm tra](REPLAY_PROTOCOL.md): bảy tình huống, cách chốt khoảng cuối và yêu cầu tích hợp.
- [Cấu hình tái lập](replay_plan.json), [kết quả kiểm tra máy đọc được](verification.json).
- [Công cụ tạo bộ thử](../../scripts/plan_replay_week04.py), [14 bài kiểm thử mới](../../producer/tests/test_replay_week04.py).
- `artifacts/week04/`: bảy lịch phát JSONL, bảy file kết quả tham chiếu và `local-tests.log`, giữ ở máy hiện tại, không đưa vào Git.

Môi trường kiểm tra: Python **3.10.0**, dùng thư viện chuẩn. Đã chạy:

```powershell
python scripts/plan_replay_week04.py
python -m unittest discover -s producer/tests -p test_replay_week04.py -v
powershell -ExecutionPolicy Bypass -File scripts/run_tests.ps1
```

Công cụ được chạy hai lần; SHA-256 của `verification.json` giống nhau: `e388d4288d2d17100a92feadaa5dbac7023304681a73b480f1a9ef9359bab089`. Báo cáo này chứa cả checksum nguồn, mã công cụ, cấu hình, luồng chuẩn hóa và các file kịch bản/kết quả.

**32 bài kiểm thử cục bộ đạt**: 28 bài dữ liệu/producer, trong đó 14 bài mới tuần 4, và 4 bài kiểm tra cấu trúc dự án. Cấu hình Docker Compose cũng hợp lệ; lệnh này chỉ đọc cấu hình, không khởi động container. Hai lần chạy công cụ không thay checksum tập UCI tuần 3.

## Điều đã làm rõ và phần tiếp tục

Điểm cần lưu ý nhất là giờ nguồn và giờ mô phỏng có ý nghĩa khác nhau. Dự án chưa có đủ căn cứ khôi phục chính xác UTC lịch sử vào ngày đổi giờ; giữ nhãn nguồn giúp tra cứu và tránh báo sai ngày tiêu thụ. Mốc mô phỏng chỉ giúp so sánh cách xử lý dữ liệu giữa các kiến trúc.

Việc gửi muộn đã được mô tả và thử bằng cách dời thứ tự gửi, giữ nguyên số đo. Khi đưa lên Flink cần quan sát mốc chốt thật vì tốc độ xử lý và partition có thể làm kết quả khác mô hình. Không dùng bảy kết quả ngoại tuyến làm bằng chứng đã chạy end-to-end.

Tuần 5 sẽ triển khai producer và đường xử lý tương thích hợp đồng v2, xử lý đuôi ở cả hai chặng, cấu hình nguồn UCI thống nhất và đối chiếu từng kết quả ClickHouse với tham chiếu. Cần kiểm cả bản lỗi, xung đột, bản trễ, khoảng cuối và cách tách từng lần chạy. Chưa chạy Docker, benchmark, phục hồi, RisingWave hoặc UI trong tuần 4; các phần đó theo lịch đã chốt.

## Nội dung ngắn để đưa vào báo cáo tiến độ

**Công việc đã thực hiện:** Thống nhất cách lưu số đo, thời gian đo và mã nhận biết từng bản ghi. Giữ nguyên cách chia dữ liệu từ tuần 3. Xây dựng các tình huống gửi trùng, gửi muộn, gửi bản lỗi và kiểm tra phần dữ liệu cuối cùng.

**Kết quả đạt được:** Kiểm tra đủ 347.520 số đo và tạo bảy bộ tình huống thử nhỏ. Kết quả cho thấy bản gửi trùng không làm tăng điện năng, bản đến muộn được xử lý theo quy tắc đã đặt và khoảng đo cuối được tính đủ khi có bước kết thúc phù hợp. 32 bài kiểm thử cục bộ đều đạt; chạy lại cho cùng kết quả.

**Khó khăn và cách xử lý:** Dữ liệu có ngày đổi giờ nên chưa thể coi toàn bộ nhãn giờ là giờ quốc tế chính xác. Đã giữ giờ gốc, đánh dấu ngày này và dùng thời gian mô phỏng riêng để thử hệ thống.

**Kế hoạch tiếp theo:** Nối tập dữ liệu sáu tháng vào hệ thống xử lý, chạy từ đầu đến cuối và so sánh kết quả lưu được với kết quả tính kiểm tra.

**Trạng thái:** Hoàn thành phạm vi tuần 4; chưa hoàn thành tích hợp tuần 5.
