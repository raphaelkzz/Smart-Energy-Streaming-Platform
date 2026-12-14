# Tiêu chí nghiệm thu tuần 5–9

Chốt ngày 06/11/2026, trước lần chạy bổ sung. Phần trăm là số mục nghiệm thu đạt trên tổng số mục của tuần; không phải tỷ lệ test thành công. Chỉ ghi 100% khi tất cả mục có bằng chứng. Phạm vi nghiên cứu là một partition Kafka, một số đo logic/công tơ/15 phút, lịch UCI đã khóa; không bao gồm HA nhiều máy hoặc chứng minh mọi kiểu lỗi.

| Tuần | Các mục bắt buộc |
|---|---|
| 5 | (1) Lịch UCI đầy đủ khớp oracle; (2) trùng và xung đột giữ bản đầu; (3) trễ trước/sau mốc chốt đúng và có nhật ký; (4) không đuôi giữ cửa sổ mở; (5) bản lỗi/schema/JSON được ghi nhận, không chặn bản hợp lệ sau |
| 6 | (1) Độ trễ quan sát từ client, tải thực và CPU/RAM; (2) baseline lặp ít nhất 3 lần; (3) gián đoạn ClickHouse; (4) gián đoạn TaskManager và kiểm tra checkpoint phục hồi; (5) gián đoạn Redpanda, đối chiếu sau bắt kịp |
| 7 | (1) RisingWave xử lý cùng hợp đồng nhận/loại bản tin; (2) toàn bộ ca tuần 5 trên mẫu khớp oracle; (3) kết quả truy vấn cùng đơn vị/khóa/biên; (4) trạng thái và dữ liệu giữ qua restart, đối chiếu sau phục hồi; (5) ghi khác biệt triển khai và giới hạn |
| 8 | (1) Protocol cố định trước đo; (2) cùng client/mốc độ trễ; (3) pilot ít nhất 3 lần/nhánh ở các mức tải đã chốt; (4) lưu môi trường, cấu hình, số đo gốc và độ đúng; (5) báo cáo giữa kỳ, không suy rộng kết quả pilot thành benchmark chính thức tuần 14 |
| 9 | (1) Chèn ba kiểu bất thường trên bản sao UCI với seed và nhãn; (2) giữ split, không sửa train hoặc ngày DST; (3) ngưỡng cố định được khóa trước chấm; (4) chấm điểm/sự kiện và cảnh báo ngoài vùng chèn đúng nghĩa; (5) tái lập checksum và thử dữ liệu có chèn nhãn qua pipeline |

Phục hồi JobManager toàn cụm, nguồn nhiều partition, UI và Median/MAD là mở rộng hoặc các tuần sau, không tự thêm vào mẫu số ở cuối phép đo. Những thử nghiệm thất bại phải được lưu và khắc phục trước nghiệm thu mục liên quan.
