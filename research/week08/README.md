# Tuần 8 — Pilot và báo cáo giữa kỳ

Ngày chạy 06/11/2026. [Protocol](PROTOCOL.md) được chốt trước pilot. [Môi trường](environment.json) ghi image digest, CPU/RAM và checksum mã, không lưu thông tin đăng nhập. Số liệu từng lượt nằm trong [bảng bằng chứng](../completion_20261106.json).

## Thiết kế đã thực hiện

Hai nhánh đọc cùng số đo UCI và trả cùng kết quả logic: A dùng Flink DataStream + ClickHouse, B dùng RisingWave SQL. Mỗi nhánh chạy riêng, tổng trần 4 CPU/6 GiB, thêm Redpanda chung 1 CPU/1,5 GiB. Có 12 lượt đo chính: hai nhánh × hai mức 100/500 message/s × ba lần lặp. Mỗi lượt gồm 3.840 số đo và 40 bản tin đuôi, có warmup riêng 160 số đo. Thứ tự B→A, A→B, B→A; không chạy hai nhánh cạnh tranh RAM.

Độ trễ được đo bằng cùng đồng hồ monotonic trên client, tới lúc truy vấn nhìn thấy kết quả đóng. Không dùng `stored_at` cho một nhánh và thời điểm query cho nhánh kia. Chu kỳ là thời gian query cộng 250 ms nghỉ, không phải cam kết lấy mẫu đúng mỗi 250 ms. Lưu mốc đầu/cuối mọi lần query để kiểm tra sai số quan sát.

## Kết quả pilot

Tất cả 12 lượt đều có 3.840/3.840 cửa sổ đúng, audit đủ 3.880 bản tin và mốc chốt đúng. Không thiếu/thừa/sai biên hoặc count. Sai số công suất/điện năng lớn nhất là 0 trên Flink (thập phân) và 1E-14 trên RisingWave (số thực), trong dung sai đã chốt.

| Nhánh | Tải đặt (message/s) | Trung vị p95 của 3 lượt | Trung vị p99 | Trung vị RAM đỉnh container* |
|---|---:|---:|---:|---:|
| Flink + ClickHouse | 100 | 7.687 ms | 8.047 ms | 1.669,6 MiB |
| Flink + ClickHouse | 500 | 7.453 ms | 7.765 ms | 1.681,1 MiB |
| RisingWave | 100 | 1.625 ms | 1.719 ms | 1.034,9 MiB |
| RisingWave | 500 | 1.469 ms | 1.593 ms | 1.151,0 MiB |

\* Gồm Redpanda và các container của nhánh, không gồm Windows, WSL, Docker Desktop, client hoặc producer. Đây là trung vị các **đỉnh lấy mẫu**, không phải tổng RAM toàn máy hoặc trung bình trong thời gian chạy. Tải thực xấp xỉ 100,01 và 499,61–499,68 message/s; không phải thông lượng cực đại của framework.

Trong cấu hình pilot này RisingWave cho kết quả truy vấn sớm hơn. Chưa kết luận framework luôn nhanh hoặc nhẹ hơn: nhánh A có thêm chặng Kafka/ClickHouse và chu kỳ nạp, mỗi lượt chỉ phát khoảng 39 hoặc 8 giây; state/cache lịch sử vẫn giữ, desktop có tác vụ nền. Lượt B 100/s đầu trùng thời gian ngắn với tạo nhãn ngoại tuyến trên Windows; tác vụ soạn tài liệu/xem trước báo cáo cũng không được cô lập ở cấp hệ điều hành. Tất cả lượt vẫn được giữ, không chọn bỏ số đo bất lợi.

## Giữa kỳ: đã có gì, còn gì

- Đã có nguồn UCI kiểm checksum, hợp đồng thời gian, chia tập cố định, replay, xử lý trùng/trễ/lỗi, hai nhánh nghiên cứu và phép đối chiếu độc lập.
- Đã kiểm khởi động lại dịch vụ có kiểm soát ở tuần 6–7. Pilot chốt được cách đo chung, ngân sách tài nguyên, warmup và dữ liệu bằng chứng cho thực nghiệm sau.
- Chuyển việc đóng cửa sổ sang quy tắc logic xác định theo thứ tự offset ở cả hai nhánh. Do đó phép so sánh đánh giá **hai triển khai của hợp đồng nghiên cứu**, không phải watermark native hoặc cấu hình tối ưu nhất của từng framework. Chi tiết ở [hướng dẫn nghiên cứu](../README.md).
- Chưa có UI/API khách hàng, phân quyền, xác nhận cảnh báo, Median/MAD hoặc benchmark dài hạn. Không gọi prototype là sản phẩm sẵn sàng vận hành thực tế.

## Điều chỉnh cần thực hiện ở tuần 14

Giữ các trường đo và quy tắc độ đúng đã khóa; tăng thời lượng và cỡ dữ liệu, cố định trạng thái đầu/mức dữ liệu nền, tách máy đo nếu có, không chạy tác vụ khác trong thời gian benchmark. Chạy lại >=3 lần mỗi cấu hình; chỉ thêm mức 1.000 message/s sau thử khả thi và khóa protocol mới trước đo. Báo tốc độ sau khi chờ đóng cửa sổ, thời gian truy vấn và ảnh hưởng nạp sink riêng nếu cần phân tích nguyên nhân, không suy nguyên nhân chỉ từ p95.

Mã tái lập: `scripts/research_pilot.py`, `scripts/research_runner.py`, `scripts/research_environment.py`. `scripts/summarize_research.py` chỉ tổng hợp kết quả đã lưu, không tạo số đo giả. Chưa thực hiện tuần 14 trong đợt này.
