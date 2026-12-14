# Protocol pilot tuần 8

Khóa ngày 06/11/2026 trước khi chạy pilot. Đây là thử khả thi trên một laptop, không thay benchmark chính thức tuần 14.

- Hai nhánh chạy lần lượt: Redpanda → Flink DataStream → Kafka → ClickHouse; Redpanda → RisingWave SQL. Dùng bản `research`, không trộn số đo với SQL v2 cũ.
- Cùng UCI, 192 khoảng × 20 công tơ = 3.840 số đo, cộng 40 bản tin đuôi; không chèn lỗi. Một partition, song song xử lý = 1. Mỗi lượt có run_id mới, không xóa bằng chứng cũ.
- Tải đặt 100 và 500 bản tin/giây, ba lượt/mức/nhánh. Mỗi vòng chạy warmup 160 số đo riêng trước đo; thứ tự vòng 1 B→A, vòng 2 A→B, vòng 3 B→A. Khởi động dịch vụ không tính vào độ trễ. Các lượt thất bại lưu riêng, không âm thầm bỏ.
- Tổng hạn mức mỗi nhánh 4 CPU, 6 GiB: Flink JM 1 CPU/1,5 GiB + TM 2 CPU/3 GiB + ClickHouse 1 CPU/1,5 GiB; RisingWave 4 CPU/6 GiB. Redpanda chung 1 CPU/1,5 GiB. Đây là trần container, không phải lượng RAM cấp phát trước. RisingWave cần cấu hình compactor 1.024 MiB để khởi động dưới trần này.
- Dùng đồng hồ monotonic trên cùng client: từ ngay trước `produce` đến kết thúc truy vấn đầu tiên nhìn thấy kết quả đã đóng. Bao gồm đợi đóng cửa sổ, broker, xử lý, lưu và truy vấn; không phải độ trễ xử lý thuần. Probe nghỉ 250 ms giữa hai vòng, nên sai số quan sát còn gồm thời gian truy vấn. Lưu mọi mốc bắt đầu/kết thúc và timeout.
- Cả hai nhánh dùng mốc chốt logic theo thứ tự Kafka: max thời gian bản được nhận/đuôi trừ 5 phút. Không dùng timer watermark gốc của framework trong phép so sánh này. Chỉ một số đo logic/công tơ/15 phút; ID và tọa độ thời gian do bộ chuẩn hóa UCI tạo, xung đột kiểm thử chỉ thay giá trị công suất.
- Khóa số/biên/count phải đúng oracle tuần 4; dung sai số thực max(1e-6, |tham chiếu|×1e-9). Audit đủ mọi message, mốc chốt đúng và quan sát ổn định ít nhất 2 giây. Không xếp hạng cấu hình sai dữ liệu.
- Tải thực = message broker xác nhận / thời gian phát và flush. Lưu số cửa sổ thấy được theo thời gian để xem độ trễ bắt kịp. Đây không phải phép đo công suất tối đa.
- CPU/RAM lấy `docker stats --no-stream`, nghỉ 1 giây sau mỗi lệnh; chu kỳ thực dài hơn 1 giây. Lưu riêng container và tổng nhánh, kèm Redpanda. Không gồm WSL, Docker Desktop, producer, client và Windows.
- Trạng thái các lượt cũ được giữ; không phải cold-cache hoặc dữ liệu nền giống hệt. Luân phiên thứ tự giảm một phần ảnh hưởng nhưng không loại bỏ. Báo từng lượt và trung vị, không suy diễn ý nghĩa thống kê từ 3 lượt.
- Nhật ký môi trường lưu version/digest/giới hạn CPU-RAM, checksum mã và dữ liệu; không ghi mật khẩu trong `.env`.

Gián đoạn tuần 6/7 chạy riêng ở 50 message/s, 1.920 số đo, restart sau 10 giây. Phân biệt lệnh restart hoàn thành, truy vấn đầu tiên thành công và thời điểm đối chiếu bắt kịp. Đây là restart có kiểm soát, không mô phỏng mất điện hay hỏng đĩa. TaskManager phải tăng số checkpoint restore, không chỉ thấy job RUNNING.
