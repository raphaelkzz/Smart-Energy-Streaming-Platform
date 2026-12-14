# Tuần 14 — So sánh thời gian chờ kết quả của Flink và RisingWave

**Trần Võ Anh Khoa · 22133031 · Tiểu luận chuyên ngành Kỹ thuật dữ liệu**

## Kết quả ngày 27/11/2026

**Cả 12 lượt đo chính thức đều đạt.** Mỗi lượt có đủ 7.680 kết quả khớp tham chiếu. Khi phát 500 bản tin/giây, thời gian chờ p95 trung vị là **1,42 giây với RisingWave** và **7,53 giây với Flink + ClickHouse**, chênh khoảng 6,11 giây. Trong bài thử trên máy này, khách hàng truy vấn thấy số liệu mới sớm hơn khi dùng RisingWave.

| Nhánh | Tải đặt (bản tin/s) | p95 (s) | p99 (s) | Kết quả nhìn thấy (khoảng/s) | RAM đỉnh (MiB) | CPU đỉnh (%) |
|---|---:|---:|---:|---:|---:|---:|
| Flink + ClickHouse | 100 | 7,75 | 8,09 | 94,96 | 1.373,2 | 88,65 |
| RisingWave | 100 | 1,55 | 1,67 | 98,82 | 837,7 | 84,23 |
| Flink + ClickHouse | 500 | 7,53 | 7,84 | 364,36 | 1.416,2 | 99,88 |
| RisingWave | 500 | 1,42 | 1,73 | 480,00 | 1.071,8 | 92,03 |

Các giá trị là trung vị của ba lượt. Tại tải 500, p95 từng lượt nằm trong khoảng 7,30–7,61 giây với Flink + ClickHouse và 1,34–1,47 giây với RisingWave. RAM và CPU là đỉnh lấy mẫu của toàn bộ container trong nhánh, gồm cả Redpanda. Docker tính 100% CPU tương ứng một lõi. Ở tải 500 chỉ có 6–7 mẫu tài nguyên mỗi lượt, nên có thể bỏ qua các đỉnh ngắn.

![Độ trễ, tốc độ, RAM và CPU ở từng mức tải](comparison.png)

**Kiểm tra độ đúng.** Trong 12 lượt, broker xác nhận 92.640 bản tin, gồm 92.160 lần phát số đo và 480 bản tin đuôi. Tất cả 92.160 kết quả có đúng công tơ, mốc thời gian và số lượng bản ghi. Sai số số học lớn nhất là 0 ở Flink và 10⁻¹⁴ ở RisingWave, nằm trong dung sai đã chốt. Cả 6 lượt làm nóng cũng đạt và được lưu riêng. Đối chiếu độc lập từ các mốc gửi và truy vấn tái tạo được toàn bộ p50/p95/p99. Không ghi nhận lỗi truy vấn hoặc lỗi thu mẫu tài nguyên trong 12 lượt chính. Sau khi đo đã chạy lại 55 kiểm thử dự án và 28 kiểm thử producer, tất cả đều đạt.

**Giới hạn khi diễn giải.** Phép đo bao gồm cả chờ cửa sổ đóng, truyền dữ liệu, lưu trữ và truy vấn. Riêng thời gian truy vấn trung vị ở tải 500 là khoảng 16 ms trên ClickHouse và 47 ms trên RisingWave. Vì vậy, số liệu hiện có chưa xác định được công đoạn nào gây ra toàn bộ chênh lệch. Mỗi cấu hình chỉ có ba lượt trên một máy Windows/WSL, một partition. Tải cao nhất đã đo là 500 bản tin/giây. Các kết luận áp dụng cho hai kiến trúc cùng cấu hình của đợt thử này.

**Bằng chứng.** [12 lượt đo chi tiết](runs.csv), [trung vị theo cấu hình](medians.csv), [kết quả kiểm tra](verification.json) và [nhật ký gốc kèm môi trường](observations.zip). Tệp nén gồm kết quả từng lượt, mốc gửi/nhìn thấy theo công tơ, lịch truy vấn, mẫu CPU/RAM và phiên bản image. Tuần 15 sẽ dùng các tệp này để phân tích và viết báo cáo tổng hợp.

## Phép đo

Hai nhánh đọc cùng số đo công suất của 20 công tơ trong bốn ngày đầu tháng 1/2014. Mỗi lượt phát 7.680 số đo và 40 bản tin kết thúc cửa sổ. Nhánh Flink ghi kết quả qua Kafka vào ClickHouse. Nhánh RisingWave phục vụ truy vấn trực tiếp từ kết quả SQL đã tính. Thời gian chờ bắt đầu ngay trước khi gửi số đo và kết thúc khi truy vấn lần đầu nhìn thấy kết quả. Ví dụ, p95 bằng 7 giây nghĩa là ít nhất 95% số đo của lượt đó đã nhìn thấy kết quả sau tối đa 7 giây.

Tại mỗi mức tải, mỗi nhánh chạy ba lượt. Mỗi vòng bắt đầu từ kho dữ liệu riêng của nhánh và cùng một lượt làm nóng. So với thử nghiệm tuần 8, lượng dữ liệu mỗi lượt tăng gấp đôi. Đổi thứ tự chạy hai nhánh giữa các vòng giúp giảm ảnh hưởng của thời điểm chạy. [Quy trình đã chốt trước khi đo](PROTOCOL.md).

## Cách chạy lại

Chạy từ thư mục gốc của dự án trên máy đã chuẩn bị bộ UCI, các image và môi trường Python theo [hướng dẫn pipeline](../README.md). Bật Docker Desktop và để trống các cổng của hệ thống nghiên cứu trong suốt phép đo. Mỗi đợt mới dùng một mã riêng. Lệnh đầu khởi động từng nhánh, phát dữ liệu, ghi các mốc quan sát và dừng các container khi kết thúc mỗi khối. Lệnh thứ hai chỉ đọc các tệp đã lưu để tái tạo báo cáo. Python chạy lệnh thứ hai cần có Matplotlib.

```powershell
$py = '.\artifacts\research_runtime\Scripts\python.exe'
$series = 'w14-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
& $py scripts/benchmark_week14.py $series
python scripts/report_week14.py $series --out "artifacts/reports/$series"
```

Lịch phát, kết quả tham chiếu, phản hồi truy vấn và mẫu tài nguyên có cùng tiền tố lượt chạy trong `artifacts/research/`. Mỗi kho Docker của tuần 14 có tên bắt đầu bằng mã đợt. Các volume được giữ lại. Đợt mới tạo kho riêng.
