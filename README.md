# Smart Energy Streaming Platform

Đồ án Kỹ thuật dữ liệu: **Xây dựng nền tảng xử lý dữ liệu thời gian thực để giám sát tiêu thụ điện và phát hiện bất thường từ công tơ thông minh**.

Hệ thống phát lại dữ liệu công tơ 15 phút vào Redpanda, xử lý event time bằng Apache Flink, lưu lớp phục vụ phân tích trong ClickHouse và hiển thị dashboard gần thời gian thực bằng Grafana.

## Kiến trúc

```text
CSV/UCI -> Python replay + fault injection -> Redpanda
                                             |
                                             v
                                       Apache Flink
                                validation / dedup / window
                                  |          |          |
                                valid      15m agg      DLQ
                                  \          |          /
                                   ClickHouse Kafka Engine
                                             |
                                             v
                                          Grafana
```

Khác với dự án Data Lakehouse Olist tham khảo, dự án này sử dụng kiến trúc streaming/Kappa, dữ liệu time-series, Flink, ClickHouse và Grafana; không dùng PostgreSQL CDC, Spark, Delta Lake, MinIO, Trino hoặc Star Schema.

## Chức năng đã triển khai

- Producer Python đọc CSV dạng dài hoặc file UCI dạng rộng.
- Fault injection có seed: duplicate, late, invalid và anomaly.
- Redpanda single-node cùng Console và Schema Registry.
- Flink SQL kiểm tra schema/business rule, dedup theo `event_id`, xử lý watermark 5 phút và tổng hợp cửa sổ 15 phút.
- DLQ cho bản ghi không hợp lệ.
- ClickHouse Kafka Engine và materialized view để nạp dữ liệu liên tục.
- `ReplacingMergeTree` cho bản ghi upsert/dedup ở serving layer.
- Dashboard Grafana được provision tự động.
- Unit test, contract test, Docker Compose validation và script smoke test.

## Yêu cầu

- Docker Desktop và Docker Compose v2.
- Tối thiểu 4 GB RAM trống; khuyến nghị 8 GB RAM trống.
- Python 3.10 trở lên để chạy test/generate data bên ngoài container.
- Các cổng trống: `3000`, `8080`, `8081`, `8123`, `9000`, `18081`, `18082`, `19092`, `19644`.

## Chạy nhanh

Clone repository và mở PowerShell trong thư mục dự án:

```powershell
git clone https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform.git
Set-Location Smart-Energy-Streaming-Platform
```

Khởi tạo cấu hình, sinh dữ liệu mẫu và chạy hệ thống:

```powershell
Copy-Item .env.example .env
python producer/generate_sample_data.py
docker compose build producer jobmanager
docker compose up -d --no-build
```

Hoặc dùng script:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
```

Lần đầu Docker cần tải image và plugin Grafana nên có thể mất vài phút. Kiểm tra trạng thái:

```powershell
docker compose ps
docker compose logs -f --tail=200
powershell -ExecutionPolicy Bypass -File scripts/verify_stack.ps1
```

## Giao diện

| Dịch vụ | URL | Tài khoản |
|---|---|---|
| Grafana | http://localhost:3000 | `admin / admin` |
| Redpanda Console | http://localhost:8080 | Không yêu cầu |
| Flink Dashboard | http://localhost:8081 | Không yêu cầu |
| ClickHouse HTTP | http://localhost:8123 | `energy / energy_dev_password` |

Dashboard nằm trong thư mục **Smart Energy / Smart Energy Streaming Overview**.

## Luồng dữ liệu

### Raw event

```json
{
  "event_id": "sha256...",
  "meter_id": "MT_001",
  "event_time_ms": 1787529600000,
  "produced_at_ms": 1787738400000,
  "power_kw": 2.41,
  "source": "replay",
  "schema_version": 1,
  "injection_flags": []
}
```

- `event_time_ms`: thời điểm số đo xảy ra, dùng cho window và watermark.
- `produced_at_ms`: thời điểm phát lại, dùng để đánh giá độ trễ.
- `event_id`: SHA-256 từ `meter_id`, event time và schema version.
- Kafka key là `meter_id`, giữ thứ tự tương đối của một công tơ trong cùng partition.

### Topic

| Topic | Vai trò |
|---|---|
| `energy.meter.raw.v1` | Dữ liệu producer chưa kiểm tra |
| `energy.meter.valid.v1` | Dữ liệu hợp lệ và upsert theo event ID |
| `energy.meter.15m.v1` | Kết quả tổng hợp 15 phút |
| `energy.dlq.v1` | Dữ liệu không đạt quy tắc chất lượng |

### Quy tắc chất lượng

- Bắt buộc có event ID, meter ID, event time và produced time.
- `power_kw` phải nằm trong `[0, 1000]`.
- Chỉ chấp nhận `schema_version = 1`.
- Trùng `event_id` được giữ theo sự kiện có `produced_at_ms` sớm nhất.
- Watermark cho phép dữ liệu lệch tối đa 5 phút.

Năng lượng 15 phút được tính bằng `average_power_kw * 0.25`. Bản demo gắn cờ bất thường khi công suất cực đại của cửa sổ từ 50 kW trở lên hoặc giá trị nhỏ nhất bằng 0. Ngưỡng này phù hợp với tập con UCI đã chọn; Median/MAD là hướng mở rộng cho báo cáo cuối kỳ.

## Dữ liệu UCI đầy đủ

Bản demo sinh 1.536 bản ghi từ 8 công tơ trong 2 ngày. Để dùng bộ `ElectricityLoadDiagrams20112014`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/download_uci.ps1
```

Sau khi giải nén, chạy producer với file TXT được tìm thấy:

```powershell
python producer/prepare_uci_subset.py `
  --source data/raw/uci-electricity/LD2011_2014.txt `
  --output data/uci_meter_readings.csv `
  --days 7 --meters 20 --max-power-kw 50 --min-nonzero-ratio 0.95

# Trong .env: PRODUCER_SOURCE=/data/uci_meter_readings.csv
docker compose build producer jobmanager
docker compose up -d --no-build
```

Nguồn: [UCI ElectricityLoadDiagrams20112014](https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams2011).

## Kết quả kiểm chứng end-to-end

Lần chạy sạch ngày 28/08/2026 dùng 20 công tơ trong 7 ngày cuối của UCI, tốc độ 500 sự kiện/giây và fault injection có seed cố định.

| Chỉ số | Kết quả |
|---|---:|
| Bản ghi nguồn | 13.440 |
| Message producer gửi, gồm bản sao | 13.738 |
| Bản ghi hợp lệ trong ClickHouse | 13.311 |
| Bản ghi bị loại vào DLQ | 130 |
| Cửa sổ tổng hợp 15 phút | 12.468 |
| Cửa sổ bất thường | 291 |
| Tổng năng lượng cửa sổ | 48.822,29 kWh |
| Độ trễ nạp trung bình / p95 | 4,16 giây / 7,38 giây |
| Flink jobs | 2 RUNNING |
| Checkpoint quan sát | 19 thành công, 0 lỗi |

Dashboard `Smart Energy Streaming Overview` và datasource ClickHouse đều đã được kiểm tra qua Grafana API.

## Kiểm thử

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_tests.ps1
```

Kiểm thử gồm:

- Đọc CSV dài và UCI wide-format có dấu phẩy thập phân.
- Event ID ổn định và công thức kWh.
- Quy tắc dữ liệu âm.
- Fault injection xác định bằng seed.
- Topic contract nhất quán giữa Compose, Flink và ClickHouse.
- Dashboard JSON hợp lệ.
- Docker image được pin version.

## Truy vấn mẫu

```sql
SELECT * FROM smart_energy.v_daily_energy
ORDER BY energy_date DESC, total_energy_kwh DESC;

SELECT * FROM smart_energy.v_anomaly_events
ORDER BY window_start DESC;

SELECT rejection_reason, count()
FROM smart_energy.data_quality_rejects
GROUP BY rejection_reason;
```

## Dừng và làm sạch

Giữ lại dữ liệu:

```powershell
docker compose down
```

Xóa toàn bộ volume demo và chạy lại từ đầu:

```powershell
docker compose down --volumes
```

Lệnh thứ hai xóa dữ liệu Redpanda, ClickHouse, checkpoint Flink và cấu hình Grafana trong volume Docker.

## Giới hạn của bản MVP

- Chưa dùng vị trí địa lý hoặc thời tiết vì dữ liệu UCI không cung cấp tọa độ từng khách hàng.
- Thời gian UCI không kèm timezone; prototype diễn giải timestamp nguồn theo UTC để kết quả tái lập. Bản nghiên cứu đầy đủ cần xử lý `Europe/Lisbon` và DST riêng.
- Anomaly rule hiện là threshold dễ kiểm chứng; Median/MAD theo meter, weekday và 15-minute slot là bước tiếp theo.
- Môi trường single-node chỉ dùng cho học tập và demo, không phải cấu hình production.

## Tài liệu tham khảo kỹ thuật

- [Apache Flink: event time và watermarks](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/table/concepts/time_attributes/)
- [Redpanda Self-Managed quickstart](https://docs.redpanda.com/streaming/current/get-started/quick-start/)
- [ClickHouse Kafka table engine](https://clickhouse.com/docs/reference/engines/table-engines/integrations/kafka)
- [Grafana ClickHouse data source](https://grafana.com/docs/plugins/grafana-clickhouse-datasource/latest/configure/)
