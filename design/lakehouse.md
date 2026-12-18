# Lakehouse điện năng

## Hai nhánh chung một nguồn

Nhánh luồng tiếp tục phát lại CSV qua Redpanda và Flink. ClickHouse lưu từng kỳ 15 phút của lần chạy `fl-full-v1`. Nhánh xử lý theo lô đọc cùng CSV. Dữ liệu sau khi chuẩn hóa được đối chiếu với kết quả của nhánh luồng. API đọc tổng theo tháng và số đo chi tiết từ hai bảng riêng, không cộng chúng với nhau.

```mermaid
flowchart LR
  CSV[CSV đã kiểm tra SHA-256] --> B[Bronze]
  subgraph MinIO
    B --> S[Silver theo tháng]
    S --> G[Gold]
  end
  CSV --> R[Redpanda] --> F[Flink] --> W[ClickHouse từng kỳ]
  S --> D[Mô hình sao dbt]
  D --> Q{Khớp báo cáo tháng}
  G --> Q
  Q --> C{Đối chiếu hai chiều}
  S --> C
  W --> C
  C -->|Khớp| X[Xuất dữ liệu]
  G --> X
  X --> M[ClickHouse theo tháng]
  M --> A[FastAPI trên máy]
  W --> A
  X --> J[Gold JSON cho Render]
```

## Các bảng

| Tầng | Đầu ra | Quy tắc |
|---|---|---|
| Bronze | CSV gốc và bảng bronze | Lưu theo SHA-256 và đọc lại từ MinIO. Giữ nguyên chuỗi gốc và nhãn tập dữ liệu. |
| Silver | silver | Chia thành sáu phân vùng theo tháng. Mỗi công tơ và nhãn giờ là một khóa. Công suất kW nhân 0,25 thành kWh. Đánh dấu ngày đổi giờ, chạy ngưỡng trung vị và MAD đã khóa. |
| Gold | energy_daily, energy_monthly | Giữ 181 ngày mỗi công tơ. Ngày 30/03 có 96 kỳ nhưng không tính điện năng so sánh. |
| Gold | peak_hour_analysis, meter_statistics | Cộng kWh theo từng giờ trong tháng. Nếu bằng nhau chọn giờ sớm hơn. Giá trị cực đại kW là chỉ tiêu riêng. |
| Gold | anomaly_summary, data_quality_report | Đếm kỳ vượt ngưỡng và kỳ 0 kW đủ điều kiện. Kiểm tra khóa, số 0, ngày đổi giờ và số công tơ. |

Chỉ có dữ liệu từ tháng 1 đến tháng 6 năm 2014. Tổng theo tháng phụ thuộc số ngày. Không suy ra xu hướng cả năm, mức thay đổi cùng kỳ năm trước hay sự cố đã xác nhận.

## Vận hành

- [Chạy trên Windows](../README.md#chạy-lakehouse-trên-máy). Dùng một tiến trình ghi tại một thời điểm. Thư mục `artifacts/lakehouse` chứa catalog SQLite, file làm việc và báo cáo cục bộ. Giữ catalog cùng volume MinIO và tệp bí mật `artifacts/api/lake.env`. Cổng MinIO chỉ mở trên máy, giới hạn 384 MiB, tắt trình duyệt quản trị. Image Bitnami Legacy ghim theo digest chỉ dành cho thử nghiệm cục bộ. Không đưa dịch vụ này ra Internet.
- `python -m lakehouse.build` chỉ chạy nhánh lô. `--clickhouse` kiểm tra hai chiều theo mã công tơ, mốc giờ, kW, kWh và số bản tin. Dữ liệu được ghi vào bảng tạm, đọc lại và đổi bảng nguyên tử. Lần xuất trước được giữ lại trong bảng staging đến lượt chạy tiếp theo. Nếu đọc lại bằng tài khoản API thất bại, đổi bảng trở lại.
- Để xuất [bản Gold](../research/lakehouse/gold.json) kèm kiểm thử và nguồn gốc mô hình, chạy `python -m ops.run batch --drill --export`. Bản rút gọn của lakehouse.build không tạo kết quả Airflow và dbt. Render đọc bản xuất và bản SQLite số đo. Không cần MinIO hay tài khoản ClickHouse trên Render. Thời gian, dung lượng và phiên bản hiển thị là của lần xuất. Chỉ cập nhật khi triển khai bản mới.
- `python -m lakehouse.verify` tính lại 120 dòng từ CSV bằng Decimal và bộ phát hiện cảnh báo gốc, nạp lại để kiểm tra trùng, rồi thử phục hồi bằng cách đọc snapshot cũ và ghi lại 120 dòng trong bảng thử độc lập. CI tự tạo MinIO trên runner. Không dùng dữ liệu tài khoản khách hàng.
- `GET /meters/{meter_id}/monthly` yêu cầu quyền công tơ. `GET /admin/lakehouse` yêu cầu quyền quản trị. Báo cáo lưu tối đa 10 lần xuất thành công ở máy.
- Thời gian trong `timings_ms` là một lượt tính tổng công suất tháng 6 để kiểm tra kết quả truy vấn. CSV và Parquet đọc đĩa cục bộ, Iceberg đọc qua MinIO. So sánh hai đường đọc Iceberg với cùng phép tính cho thấy lọc phân vùng chỉ cần 1 trong 6 tệp. Các số đo chịu ảnh hưởng của bộ nhớ đệm và chi phí truyền dữ liệu. Dung lượng Parquet chỉ tính tệp dữ liệu, chưa tính metadata hay phiên bản cũ.

## Phạm vi kiểm chứng

[Hợp đồng thời gian](../research/week04/replay_plan.json) xác định mốc giả lập. 347.520 khóa hợp lệ, trong đó 1.920 số đo của ngày đổi giờ được giữ nguyên và 345.600 số đo được tính vào báo cáo tiêu thụ. Kiểm tra đủ số lượng, miền khóa và độ dài 15 phút. Tập nguồn có 350 số đo bằng 0. Không đánh đồng giá trị 0 với mất dữ liệu.
