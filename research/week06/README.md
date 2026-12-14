# Báo cáo tuần 6 — Đường cơ sở và thử phục hồi

**Bổ sung ngày 06/11/2026:** xem [nghiệm thu mới](../RECHECK_20261106.md). Đã bổ sung baseline ba lượt, restart ClickHouse/TaskManager/Redpanda, checkpoint restore và mốc query từ client. Các số đo dưới đây là lịch sử 18/10, không trộn với phép đo client mới.

Ngày chạy: 18/10/2026. Đã đo nhánh UCI `v2` Redpanda → Flink → ClickHouse trên 96 mốc 15 phút của 20 công tơ (1.920 số đo và 40 bản tin đuôi). Dữ liệu lấy từ tập UCI tuần 3, không tự sinh số đo. Mỗi lần chạy dùng `run_id` riêng, cùng file tham chiếu ngoại tuyến có SHA-256 `a9c92db0699ed3b945aa3f54d7e6e3c918f71ccba6a1c147f7d13d4ff3c93308`.

## Việc đã làm

- Thêm `scripts/measure_week06.py` để lấy mẫu CPU/RAM container và tính độ trễ từ lúc producer gắn `produced_at_ms` đến lúc cửa sổ có `stored_at` trong ClickHouse. Đọc đúng dải offset Kafka của lần chạy để ghép 1.920 bản tin đo với 1.920 cửa sổ; tính p50/p95/p99 theo nearest-rank. Có kiểm thử hàm đổi đơn vị RAM và percentile tại `tests/test_week06.py`.
- Chạy đường cơ sở ở tốc độ đặt 100 bản tin/giây. Producer xác nhận 1.960 bản tin trong 19,601 giây. Bộ đối chiếu báo 1.920/1.920 cửa sổ đúng, không thiếu/thừa/sai vượt ngưỡng.
- Chạy lại cùng cỡ dữ liệu, khởi động lại hai job Flink để đặt lại watermark, rồi khởi động lại **riêng ClickHouse trong lúc producer đang phát**. Sau khi ClickHouse nhận bù, 1.920/1.920 cửa sổ vẫn khớp tham chiếu. Thao tác `docker compose restart clickhouse` mất khoảng 1,998 giây; thời gian khôi phục dữ liệu đầy đủ dài hơn và **chưa được đo riêng**.

| Lần chạy | Đúng / dự kiến | p50 | p95 | p99 | RAM container cao nhất* | Tổng CPU container cao nhất* |
|---|---:|---:|---:|---:|---:|---:|
| Bình thường | 1.920 / 1.920 | 3.824 ms | 7.440 ms | 7.824 ms | 2.022,1 MiB | 105,6% |
| Khởi động lại ClickHouse | 1.920 / 1.920 | 6.412 ms | 49.691 ms | 50.461 ms | 2.197,1 MiB | 299,1% |

\* Chỉ cộng Redpanda, Flink JobManager, Flink TaskManager và ClickHouse; không gồm Docker Desktop/WSL, producer hoặc hệ điều hành. Lấy mẫu mỗi khoảng 2 giây (7 và 8 mẫu); CPU cộng theo cách `docker stats` báo nên có thể trên 100% khi dùng nhiều lõi. Độ trễ **bao gồm chờ đóng cửa sổ theo watermark và nạp sink**, không phải thời gian xử lý thuần. Lần thử chỉ có một lượt mỗi cấu hình, chưa đủ kết luận hiệu năng ổn định.

## Bằng chứng và chạy lại

- [Số đo baseline](verification.json), [số đo phục hồi](recovery.json). JSON chi tiết của từng lần tại `artifacts/week06/`; kết quả đối chiếu ở `artifacts/week05/`. `artifacts/` không đưa vào Git.
- Dùng hướng dẫn khởi động nhánh `v2` ở [tuần 5](../week05/README.md), sau đó chuẩn bị lượt mới: `python scripts/prepare_week05.py --intervals 96 --run-id <run-id>`. Khởi động `python scripts/measure_week06.py sample --run-id <run-id> --duration 35` song song với lệnh producer tuần 5 (`--rate 100`), rồi `python scripts/verify_week05.py --run-id <run-id>`. Ghi offset đầu của topic `energy.meter.raw.v2` trước khi phát; sau đó chạy `python scripts/measure_week06.py analyze --run-id <run-id> --raw-offset <offset> --messages 1960`. Dùng `run_id` mới cho mỗi lượt.

## Giới hạn

Thử phục hồi mới tác động ClickHouse, chưa tắt Flink/Redpanda, chưa kiểm checkpoint hoặc bảo đảm exactly-once trong mọi kiểu lỗi. Chưa đo thời gian từ lúc ClickHouse sẵn sàng đến khi dữ liệu đã bắt kịp. Lịch này không chèn bản tin trùng/trễ/xung đột; các ca đó vẫn cần kiểm thử end-to-end. Không dùng hai con số RAM/CPU này để kết luận kiến trúc nào tốt hơn khi chưa khóa cùng điều kiện đo và lặp nhiều lượt.
