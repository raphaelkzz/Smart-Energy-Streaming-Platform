# Smart Energy Streaming Platform

Đồ án cá nhân ngành Kỹ thuật dữ liệu của **Trần Võ Anh Khoa — MSSV 22133031**.

Tên đề tài đã chốt trong đề cương: **Xây dựng và đánh giá nền tảng xử lý dữ liệu điện năng gần thời gian thực phục vụ giám sát và phát hiện tiêu thụ bất thường**.

## Đọc trước khi tiếp tục dự án

Mốc bàn giao tài liệu: **10/09/2026**. Dự án hiện có bản nền streaming; phần cải tiến trong đề cương chưa đồng nghĩa với chức năng đã triển khai.

1. Đọc README này để hiểu mã nguồn và cách chạy hiện tại.
2. Đọc [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) để nắm phạm vi, quyết định đã chốt và giới hạn nghiên cứu.
3. Đọc [PROGRESS.md](PROGRESS.md) để biết trạng thái, lộ trình 16 tuần và bước tiếp theo.
4. Kiểm tra `git status`, mã nguồn và cấu hình thực tế trước khi sửa. Khi hoàn thành một đợt làm việc, cập nhật tiến độ và bằng chứng kiểm thử.

**Ưu tiên dữ liệu UCI thật.** RisingWave, Median/MAD, FastAPI và React là phần dự kiến phát triển; chưa có trong bản nền hiện tại. River/Half-Space Trees từng được thảo luận nhưng không nằm trong phạm vi bắt buộc của đề cương 16 tuần hiện tại.

## Bản nền hiện tại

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

Dự án tập trung vào dữ liệu chuỗi thời gian và xử lý luồng phục vụ giám sát điện năng.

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

Khởi tạo cấu hình nếu chưa có, giữ nguyên `.env` đang dùng:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Trong `.env`, đặt nguồn UCI đã chuẩn bị:

```dotenv
PRODUCER_SOURCE=/data/uci_meter_readings.csv
```

File `data/uci_meter_readings.csv` hiện có trong repository là tập con 7 ngày, 20 công tơ. Để tạo lại từ nguồn tải, xem phần dữ liệu UCI bên dưới. Kiểm tra file rồi chạy:

```powershell
Test-Path data/uci_meter_readings.csv
docker compose build producer jobmanager
docker compose up -d --no-build
```

**Lưu ý cấu hình:** `.env.example` và giá trị dự phòng trong `compose.yaml` vẫn trỏ tới `/data/sample_meter_readings.csv`. Phải đặt `PRODUCER_SOURCE` như trên; việc cập nhật tài liệu chưa thay đổi các giá trị mặc định đó. Các tỷ lệ fault injection mặc định khác 0, vì vậy lần chạy này có chèn lỗi và bất thường lên dữ liệu thật.

Để khảo sát dữ liệu nguyên bản không chèn tình huống, đặt cả bốn biến `PRODUCER_DUPLICATE_RATE`, `PRODUCER_LATE_RATE`, `PRODUCER_INVALID_RATE`, `PRODUCER_ANOMALY_RATE` bằng `0` trước khi khởi động. Dữ liệu đã có trong volume không tự bị xóa khi đổi cấu hình; không trộn các lần chạy để báo cáo một thí nghiệm sạch.

Chỉ khi muốn thử bằng **dữ liệu tự sinh**, dùng script sau và chọn nguồn mẫu trong `.env`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
```

Script này luôn tạo file mẫu nhưng không ghi đè `.env` đã tồn tại; nguồn producer vẫn phụ thuộc `.env`. Không dùng việc chạy script này làm bằng chứng đã chạy UCI.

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
- Watermark được tính bằng thời gian sự kiện trừ 5 phút; không phải cam kết mọi bản ghi trễ dưới 5 phút đều được giữ. Cần kiểm chứng theo tiến độ watermark và thời điểm đóng cửa sổ.

Năng lượng 15 phút được tính bằng `average_power_kw * 0.25`. Bản demo gắn cờ bất thường khi công suất cực đại của cửa sổ từ 50 kW trở lên hoặc giá trị nhỏ nhất bằng 0. Đây là baseline kỹ thuật, chưa được xác nhận phù hợp với công tơ thực tế. Không mặc định giá trị 0 là sự cố. Median/MAD là phần sẽ triển khai và đánh giá.

## Chuẩn bị dữ liệu UCI từ nguồn gốc

Dữ liệu mẫu tự sinh gồm 1.536 bản ghi từ 8 công tơ trong 2 ngày, chỉ dành cho kiểm thử nhanh. Nguồn chính của đề tài là `ElectricityLoadDiagrams20112014`:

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

Nguồn: [UCI ElectricityLoadDiagrams20112014](https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014).

Script chọn phần cuối dữ liệu, lọc công tơ theo công suất tối đa và tỷ lệ khác 0. Tập con 7 ngày phục vụ kiểm tra pipeline, không đại diện toàn bộ dữ liệu. Khi mở rộng nghiên cứu lên 6 tháng, cần thiết kế lại cách chọn mẫu và chia thời gian để tránh dùng tập kiểm tra lựa chọn công tơ hoặc hiệu chỉnh ngưỡng.

## Kết quả kiểm chứng end-to-end

Theo kết quả đã ghi nhận trong README trước đợt cập nhật tài liệu, lần chạy sạch ngày 28/08/2026 dùng 20 công tơ trong 7 ngày cuối của UCI, tốc độ 500 sự kiện/giây và fault injection có seed cố định. **Đây là kết quả lịch sử, chưa chạy xác minh lại ngày 10/09/2026**, không phải bằng chứng hệ thống hiện đang chạy.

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

Các chỉ số trên chưa thay thế đánh giá độ đúng hoặc chất lượng phát hiện bất thường. Chênh lệch số bản ghi/cửa sổ, quy tắc dedup, dữ liệu trễ và cửa sổ cuối cần đối chiếu bằng kết quả ngoại tuyến ở lần thực nghiệm tiếp theo.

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

Không chạy lệnh xóa volume nếu chưa chấp nhận mất dữ liệu của các lần chạy cũ. Thực hiện lệnh Compose trong thư mục chứa `compose.yaml`. Không tự tắt toàn bộ WSL để dừng riêng dự án vì có thể ảnh hưởng công việc khác.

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
