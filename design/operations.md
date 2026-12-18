# Vận hành Smart Energy trên máy cá nhân

## Chạy thử

Dùng Docker Desktop với Linux containers, Python 3.10 hoặc 3.12 và thư mục gốc của kho mã nguồn. Hoàn thành [cài đặt lần đầu](../README.md#cài-đặt-lần-đầu) để có tệp .env, quyền đọc ClickHouse và 347.520 kỳ Flink trong fl-full-v1. Nếu chưa có artifacts/api/lake.env, tạo môi trường Python và chạy [bước khởi tạo Lakehouse](../README.md#chạy-lakehouse-trên-máy). Cần giữ tệp này cùng catalog và volume MinIO.

```powershell
python -m ops.run batch --drill
python -m ops.run backfill --month 2014-06
python -m ops.run monitor
```

- Lệnh đầu dựng image và chạy Airflow một lượt. Thêm `--export` để cập nhật bản Gold cho lần triển khai Render kế tiếp. Lần build đầu cần mạng và dung lượng lưu image. Lần chạy tiếp theo tận dụng bộ nhớ đệm Docker.
- Lệnh thứ hai chỉ tính lại một tháng từ bảng sự kiện dbt hiện có. Tác vụ kiểm tra mã mô hình và Parquet, chạy trên bản sao DuckDB, đối chiếu đủ 120 dòng rồi thay tệp cục bộ. Dữ liệu UCI, bản Gold và ClickHouse giữ nguyên. Khi đổi nguồn hoặc SQL, chạy lại batch đầy đủ.
- Lệnh thứ ba mở [Grafana](http://127.0.0.1:13000/d/smart-batch/energy) và [Prometheus](http://127.0.0.1:19090/targets). Dừng bằng `python -m ops.run stop`. Khi bật trước một lượt mới, dashboard lấy mẫu 10 giây một lần, có thể bỏ qua tác vụ ngắn. Thời lượng từng tác vụ cuối cùng vẫn được ghi.
- Web React chỉ cần API và ClickHouse sau khi có bản xuất. Quản trị viên vào **Lakehouse** để chọn **Vận hành**, **Chất lượng** hoặc **Nguồn gốc dữ liệu**. Đây là kết quả lần xuất thành công gần nhất. Theo dõi cả lần chạy thất bại mới nhất bằng Grafana hoặc artifacts/ops/metrics/state.json.

## Điều phối và giới hạn RAM

Airflow 2.10.5 chạy DAG energy_h1 theo thứ tự bằng dag.test() trong một container tự thoát. Các tác vụ thực thi đầy đủ trên dữ liệu thật. Không duy trì scheduler, webserver Airflow hay Redis. DAG khai báo lịch 02:00 UTC cho môi trường có scheduler. Cấu hình trên laptop chỉ chạy theo lệnh, chưa bật lịch tự động. Mỗi bước được thử lại một lần, thông báo thất bại cuối gửi tới Mailpit cục bộ. Mỗi thời điểm chỉ chạy một tác vụ ghi.

| Dịch vụ | Giới hạn RAM | Khi nào chạy |
|---|---:|---|
| Airflow cùng tiến trình phân tích | 1.152 MiB | Trong lượt batch, tối đa 2 CPU và một luồng dbt |
| MinIO | 384 MiB | Tự dừng nếu do lệnh batch khởi động |
| Exporter | 48 MiB | Khi bật monitor |
| Prometheus | 192 MiB | Khi bật monitor, lưu tối đa 24 giờ và cấu hình giới hạn 64 MB cho TSDB |
| Grafana | 256 MiB | Khi bật monitor, chỉ đọc trên localhost |

Đây là trần cấu hình từng container. Chỉ số memory.peak lấy từ cgroup của container Airflow lúc kết thúc các bước. Tổng RAM của Windows, WSL, Docker, ClickHouse, MinIO và quá trình build image nằm ngoài con số này. Không cần chạy lại Flink và RisingWave nếu bảng đối chiếu đã đầy đủ.

## Quy tắc và bằng chứng

| Tác vụ | Đầu ra và cách phát hiện sai lệch |
|---|---|
| quality | Python đọc từng dòng, kiểm tra kiểu, mốc 15 phút, phạm vi, công suất, nhãn và khóa. Great Expectations kiểm tra năm số liệu tổng hợp gồm tổng dòng, dòng hợp lệ, dòng bị loại, số cặp công tơ và ngày, số cặp đủ 96 kỳ. Kiểm tra SHA-256 khóa nguồn. |
| iceberg | Đọc lại từ MinIO, tính kWh, tạo bảng Silver chia theo tháng và sáu bảng Gold. |
| dbt_star | Một view, ba bảng chiều, hai bảng sự kiện và bảng monthly_usage. 17 kiểm thử về khóa, tham chiếu, đơn vị và độ đầy đủ. |
| lineage | Đọc quan hệ phụ thuộc từ manifest.json và kiểm tra run_results.json cùng lần gọi dbt. So sánh các chỉ tiêu tháng với Gold sau khi làm tròn 6 chữ số. |
| publish | Đối chiếu hai chiều 347.520 số đo Silver với kết quả Flink trong ClickHouse, ghi bảng tạm và kiểm tra trước khi chuyển sang sử dụng. |

Dữ liệu lỗi lưu ở `artifacts/ops/quarantine.jsonl` kèm số dòng và lý do. `--drill` tạo riêng 1.007 dòng thử, gồm 1 dòng hợp lệ, 1.000 bản trùng và 6 dòng lỗi khác. Tệp drill_rejected.jsonl hoàn toàn tách biệt với dữ liệu gốc. Bản xuất chỉ chứa thống kê tổng hợp và SHA-256. Không đưa tệp cách ly, thông tin đăng nhập hoặc nhật ký nội bộ lên Git.

[Danh sách bảng và số liệu xuất](../research/lakehouse/gold.json) · [Sơ đồ và ERD](diagrams.md) · [Quy tắc phân quyền](SRS.md)

## Phạm vi đo

Prometheus đọc các chỉ số của nhánh xử lý theo lô qua exporter. Các chỉ số bao gồm thời gian chạy, tốc độ trung bình theo lô, trạng thái tác vụ, số dòng đạt hoặc lỗi, RAM đỉnh, số kiểm thử dbt và thời gian từ lần xuất gần nhất. Thời gian này đo tuổi bản xuất dữ liệu lịch sử. Độ trễ luồng và tốc độ xử lý Redpanda được đánh giá riêng trong [thực nghiệm xử lý luồng](../research/week14/medians.csv). Không dùng tốc độ batch để suy ra độ trễ Flink.
