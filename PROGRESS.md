# Tiến độ và điểm tiếp tục

Cập nhật ngày **10/09/2026**. Trạng thái: **đã chốt đề cương và lộ trình; chưa triển khai đợt cải tiến**. Tuần trong kế hoạch là mốc tương đối, chưa gán ngày hoặc đánh dấu hoàn thành theo lịch.

## Bằng chứng ở thời điểm bàn giao

- Mã nền tại commit `f1a97da` (`Initial commit: Smart Energy Streaming Platform`); đây là commit trước đợt sửa tài liệu này, không phải định danh vĩnh viễn của bản mới nhất.
- Đã đọc README, Compose, `.env.example`, producer, SQL Flink và các script để xác định chức năng hiện có. Working tree sạch trước khi sửa tài liệu.
- Có Python producer/replay, script tải và chọn subset UCI, Flink validation/dedup/window, ClickHouse serving và Grafana provisioning.
- Có unit/contract tests và `scripts/verify_stack.ps1`. Script verify kiểm tra endpoint, dữ liệu khác 0 và trạng thái job cơ bản; chưa chứng minh độ đúng end-to-end hoặc chất lượng cảnh báo.
- Chưa có RisingWave, Median/MAD, FastAPI, React hoặc bộ đánh giá khoa học hoàn chỉnh.
- Đợt bàn giao này **không tải dữ liệu, không chạy Docker, không chạy lại E2E**; trạng thái container đang chạy/dừng chưa được xác minh.
- Số liệu E2E 28/08/2026 trong README là kết quả lịch sử kế thừa, cần log/tham chiếu và chạy tái lập trước khi dùng làm kết luận nghiên cứu.

## Việc tiếp theo được đề xuất

1. Nhận góp ý giảng viên, chốt ngày bắt đầu và phạm vi 16 tuần; không tự mở rộng sang River hoặc IoT thật.
2. Khi được yêu cầu triển khai: chuẩn hóa chế độ UCI mặc định và chế độ CSV mẫu trong `.env.example`, Compose và bootstrap; cập nhật test tương ứng. Hiện mới hướng dẫn chọn UCI, chưa sửa cấu hình/code.
3. Kiểm kê dữ liệu hiện có, checksum, danh sách công tơ và khoảng thời gian; giữ dữ liệu gốc và dữ liệu chèn lỗi tách biệt.
4. Thiết kế kiểm thử đối chiếu ngoại tuyến và protocol trùng/trễ/cửa sổ cuối trước khi benchmark. Giải thích chênh lệch số bản ghi/cửa sổ trong kết quả cũ.
5. Sau đó thực hiện cải tiến theo kế hoạch, cập nhật tài liệu và kết quả mỗi đợt.

## Lộ trình 16 tuần

Tất cả công việc do **Trần Võ Anh Khoa — 22133031** phụ trách. Đây là kế hoạch, không phải danh sách đã hoàn thành.

| Tuần | Công việc | Sản phẩm bàn giao |
|---|---|---|
| 1 | Chốt bài toán, phạm vi và rà soát bản nền | Đề cương được góp ý, chức năng bắt buộc |
| 2 | Khảo sát ít nhất 5 tài liệu và framework | Bảng tài liệu, câu hỏi nghiên cứu, tiêu chí so sánh |
| 3 | Kiểm tra UCI, chọn khoảng 6 tháng và 20 công tơ | Checksum, từ điển và báo cáo chất lượng dữ liệu |
| 4 | Thiết kế schema, trùng/trễ, chia thời gian và replay | Sơ đồ, hợp đồng dữ liệu, cấu hình tái lập |
| 5 | Hoàn thiện pipeline nền với UCI | Đối chiếu tổng hợp với tham chiếu ngoại tuyến |
| 6 | Đo độ trễ/tài nguyên, kiểm thử phục hồi | Bộ test tích hợp và số đo baseline |
| 7 | Dựng nhánh RisingWave tương đương | Kết quả đối chiếu và khác biệt ngữ nghĩa |
| 8 | Chạy thử benchmark và chốt protocol | Cấu hình cố định, báo cáo giữa kỳ |
| 9 | Chèn bất thường có nhãn, ngưỡng cố định | Seed, nhãn và baseline tái lập |
| 10 | Median/MAD và hiệu chỉnh validation | Hai phương pháp, khóa ngưỡng trước test |
| 11 | API, đăng nhập và quyền công tơ | Đặc tả và kiểm thử quyền truy cập |
| 12 | UI tổng quan và chi tiết công tơ | Biểu đồ đọc dữ liệu thật từ API |
| 13 | Xác nhận cảnh báo, ghi chú và demo | Luồng từ replay đến UI được kiểm thử |
| 14 | Thực nghiệm chính thức, lặp ≥ 3 lần | Log, chỉ số gốc và biểu đồ đánh giá |
| 15 | Phân tích, báo cáo và README tái lập | Kết luận, giới hạn và hướng dẫn chạy |
| 16 | Sửa góp ý, nghiệm thu và bảo vệ | Phiên bản chốt, báo cáo, slide, video dự phòng |

## Những việc chưa được coi là hoàn tất

- UCI chưa là mặc định xuyên suốt mã nguồn; bootstrap vẫn tạo dữ liệu mẫu.
- Chưa xử lý đầy đủ quy ước thời gian nguồn UCI/DST.
- Chưa có phép đo độ đúng toàn bộ pipeline, ảnh hưởng watermark và cửa sổ cuối cho thiết kế nghiên cứu mới.
- Ngưỡng ≥ 50 kW hoặc = 0 chỉ là baseline, chưa có bằng chứng chất lượng trên nhãn thực.
- Chưa có số đo so sánh framework hoặc đánh giá người dùng UI.

## Nhật ký bàn giao

### 10/09/2026 — Chốt bối cảnh và tài liệu

- Cập nhật README để ưu tiên hướng dẫn UCI, phân biệt dữ liệu gốc với fault injection và gắn nhãn kết quả lịch sử.
- Thêm PROJECT_CONTEXT và PROGRESS để lưu quyết định và lộ trình ngoài lịch sử chat.
- Không thay đổi code, `.env`, Compose hoặc dữ liệu. Không commit/push trong yêu cầu này.
- Kiểm tra bàn giao: xem diff và whitespace bằng `git diff --check`, kiểm tra các file được liên kết tồn tại. Không chạy unit test/E2E vì chỉ chỉnh tài liệu.

### Mẫu ghi cho lần làm tiếp

Ghi ngày; yêu cầu/phạm vi; file thay đổi; lệnh và dữ liệu đã dùng; kết quả thực đo và vị trí bằng chứng; lỗi/phần chưa kiểm chứng; quyết định mới; bước tiếp theo. Chỉ đánh dấu hoàn thành khi có bằng chứng tương ứng.
