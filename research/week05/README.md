# Báo cáo tuần 5 — Tích hợp UCI vào pipeline nền

**Bổ sung ngày 06/11/2026:** xem [kết quả nghiệm thu mới](../RECHECK_20261106.md) và [cách chạy bản research](../README.md). Bản mới kiểm các ca trùng/trễ/xung đột/lỗi; nội dung dưới giữ nguyên lịch sử SQL v2 ban đầu, không phải trạng thái nghiệm thu mới nhất.

## Mục tiêu và phạm vi

Nối tập nghiên cứu UCI sáu tháng, 20 công tơ vào Redpanda → Flink → ClickHouse, giữ nhãn giờ nguồn riêng với trục thời gian mô phỏng; kiểm tra từng kết quả gộp 15 phút với phép tính độc lập từ CSV. Đây là luồng `v2` tách khỏi bản demo `v1`; không đổi `.env` hoặc sửa dữ liệu gốc.

## Đã triển khai

- `scripts/prepare_week05.py` kiểm SHA-256 của CSV tuần 3, chuyển số đo sang hợp đồng v2, tạo lịch phát một partition và 40 bản tin đuôi để đóng các cửa sổ cuối. Cùng lúc tính file tham chiếu bằng `Decimal`, không dùng kết quả Flink.
- `producer/replay_week05.py` gửi đúng thứ tự lịch phát, đánh số bản tin, có xác nhận từ broker và gắn `run_id` cho từng lần chạy.
- Hai job Flink SQL: kiểm tra bản tin/đẩy lỗi sang DLQ, rồi gộp 15 phút; hai topic mới tách `raw.v2`, `valid.v2`, `15m.v2` và `dlq.v2` khỏi luồng cũ. ClickHouse nạp kết quả vào bảng/view riêng tuần 5.
- `scripts/verify_week05.py` đợi dữ liệu tới ClickHouse, đối chiếu khóa, số mẫu, thời gian cửa sổ, công suất và điện năng với tham chiếu theo sai số đã chốt ở tuần 4. Bằng chứng từng lần nằm trong `artifacts/week05/*.verification.json` (không đưa Git vì là dữ liệu chạy).

## Chạy lại trên Windows PowerShell

Cần tập `artifacts/week03/uci_2014_h1_20meters.csv` đã tạo ở tuần 3, Docker Desktop đang chạy và cổng chưa bị dịch vụ khác chiếm. Nếu clone mới chưa có dữ liệu lớn (không lưu trong Git), chạy `powershell -ExecutionPolicy Bypass -File scripts/download_uci.ps1` rồi `python scripts/audit_uci_week03.py` để tạo lại subset; cần đủ dung lượng cho ZIP/TXT gốc. Chạy từ thư mục gốc repository. Dùng `run_id` mới mỗi lần; kết quả cũ trong volume không bị xóa. Chỉ phát khi log job hiện `Week-5 Flink jobs running: 2`.

```powershell
python scripts/prepare_week05.py --run-id week05-lan-moi
docker compose build producer
docker compose --profile week05 up -d redpanda topic-init jobmanager taskmanager clickhouse
Get-Content -Raw clickhouse/init/002_week05.sql | docker compose exec -T clickhouse bash -c 'clickhouse-client --user "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD" --multiquery'
docker compose --profile week05 up -d week05-flink-job
docker compose logs --tail 10 week05-flink-job
docker compose run --rm --no-deps producer python replay_week05.py --schedule /artifacts/week05/week05-lan-moi.jsonl --rate 100
python scripts/verify_week05.py --run-id week05-lan-moi --timeout 600
docker compose --profile week05 down
```

Mặc định `prepare` lấy toàn bộ 17.376 mốc × 20 công tơ. Để thử nhanh, thêm `--intervals 8` ở lệnh đầu. Bài thử đầy đủ nên dùng tốc độ phù hợp RAM/CPU máy, ví dụ `--rate 2000`, và tăng `--timeout` nếu ClickHouse còn đang nạp. Chạy lại từ đầu sau một lần có bản tin đuôi thì phải dừng hai job Flink hoặc `docker compose --profile week05 down` rồi `up` trước khi phát, vì watermark đang ở cuối lần chạy trước. Lệnh `down` **không** xóa volume; không dùng `--volumes` nếu cần giữ dữ liệu.

## Bằng chứng chạy và giới hạn

- Ngày 09/10/2026: Docker Compose hợp lệ; 34 bài unit/contract test cục bộ đạt.
- Mẫu `week05-smoke-20261009`: 160 số đo + 40 bản tin đuôi được broker xác nhận; 160/160 cửa sổ xuất hiện ở ClickHouse, thiếu/thừa 0, sai khác lớn nhất `1E-14` kWh/kW, nhỏ hơn ngưỡng đối chiếu. Bằng chứng: `artifacts/week05/week05-smoke-20261009.verification.json`.
- Toàn bộ sáu tháng `week05-full-20261009`: 347.520 số đo + 40 bản tin đuôi được broker xác nhận trong 173,781 giây ở tốc độ đặt 2.000 bản tin/giây. ClickHouse có 347.520/347.520 cửa sổ, thiếu/thừa 0, không có khóa/giá trị sai vượt ngưỡng; sai khác số học lớn nhất `1E-14`. Hai job Flink vẫn `RUNNING` sau lần chạy. Bằng chứng chi tiết: [verification.json](verification.json) và `artifacts/week05/week05-full-20261009.verification.json`.

Giới hạn hiện tại: lần tích hợp này kiểm **lịch phát chuẩn không chèn trùng/trễ/lỗi**, chưa chứng minh các kịch bản tuần 4 trên Flink thật. Luồng `v2` đang dùng nguồn append-only, chưa loại bản sao trùng; test trùng/trễ/xung đột và cơ chế ghi riêng bản đến quá trễ là việc tiếp theo trước khi tuyên bố hợp đồng tuần 4 được triển khai đầy đủ. Bộ dữ liệu UCI không có nhãn sự cố điện thực; kết quả này chỉ kiểm tính đúng của gộp dữ liệu, không đánh giá cảnh báo. Chưa đo độ trễ hoặc tài nguyên; đó là kế hoạch tuần 6. Dashboard Grafana cũ vẫn đọc `v1`, chưa trực quan hóa `v2`.
