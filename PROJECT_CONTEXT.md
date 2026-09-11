# Bối cảnh và quyết định dự án

Cập nhật ngày 10/09/2026. Tài liệu này cùng README và PROGRESS là điểm bắt đầu khi tiếp tục dự án; đối chiếu với mã nguồn thay vì suy luận từ lịch sử chat.

## Thông tin và mục tiêu đã chốt

- Sinh viên: Trần Võ Anh Khoa, MSSV 22133031, ngành Kỹ thuật dữ liệu; thực hiện cá nhân.
- Tên đề tài: **Xây dựng và đánh giá nền tảng xử lý dữ liệu điện năng gần thời gian thực phục vụ giám sát và phát hiện tiêu thụ bất thường**.
- Thời lượng đề cương: 16 tuần. Chưa chốt ngày bắt đầu và giảng viên hướng dẫn; chỉ điền khi có thông tin được xác nhận.
- Repository: https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform
- Yêu cầu giảng viên được ghi nhận: khảo sát framework mới, bài toán đời sống, nghiên cứu có đánh giá và UI trực quan cho khách hàng.

## Bài toán đời sống

Khách hàng mục tiêu là người quản lý nhà trọ hoặc tòa nhà nhỏ. Hệ thống hỗ trợ xem điện năng từng công tơ, tìm khoảng tiêu thụ tăng bất thường, theo dõi chất lượng dữ liệu và ghi nhận việc kiểm tra cảnh báo.

Dữ liệu UCI là dữ liệu lịch sử được phát lại thành luồng. Tên phòng/tòa nhà gán cho demo không phải thông tin cơ sở đã triển khai thực tế. Chỉ kết luận “tiêu thụ bất thường cần kiểm tra”, không kết luận rò điện, trộm điện hoặc hỏng thiết bị từ số đo tổng.

## Trạng thái kiến trúc

| Thành phần | Hiện tại | Phần dự kiến |
|---|---|---|
| Nguồn dữ liệu | Python replay, UCI subset 7 ngày và CSV mẫu | UCI 20 công tơ trong 6 tháng, quản lý checksum và kỳ dữ liệu |
| Xử lý | Redpanda → Flink → ClickHouse | Nhánh đối chứng Redpanda → RisingWave |
| Cảnh báo | Cực đại cửa sổ ≥ 50 kW hoặc cực tiểu = 0 | Median/MAD theo công tơ và khung giờ, đánh giá với baseline |
| Hiển thị | Grafana dashboard kỹ thuật | FastAPI + React cho người quản lý |
| Triển khai | Docker Compose single-node | Vẫn single-node trong phạm vi tiểu luận |

Không thay toàn bộ pipeline bằng RisingWave ngay. So sánh hai kiến trúc trên cùng tác vụ, dữ liệu và ngân sách tài nguyên; ghi rõ khác biệt ngữ nghĩa. Không tuyên bố framework mới tốt hơn trước thực nghiệm.

River/Half-Space Trees từng là phương án được đề xuất trong trao đổi. **Bản đề cương 16 tuần hiện tại chỉ bắt buộc ngưỡng cố định và Median/MAD**. Chỉ bổ sung phương pháp thứ ba khi thống nhất mở rộng phạm vi; không tự coi là phần đã làm hoặc yêu cầu nghiệm thu hiện tại.

## UI dự kiến

- Tổng quan: điện năng ngày, mức tăng giảm, tình trạng công tơ và cảnh báo chưa xử lý.
- Chi tiết công tơ: biểu đồ và bộ lọc thời gian, đơn vị đo, thời điểm cập nhật.
- Cảnh báo: thời điểm, lý do, xác nhận đã kiểm tra và ghi chú.
- Đăng nhập và kiểm tra quyền truy cập công tơ tại API bằng tài khoản minh họa.

Chưa có API/UI khách hàng trong repository. Không gọi Grafana là UI nghiệp vụ đã hoàn thiện.

## Thiết kế nghiên cứu đã thống nhất trong đề cương

1. So sánh RisingWave với kiến trúc Flink–ClickHouse về độ đúng, độ trễ, thông lượng, CPU/RAM và phục hồi. Đây là so sánh kiến trúc, không cô lập tác động của riêng framework.
2. So sánh ngưỡng cố định và Median/MAD về chất lượng cảnh báo. Chia thời gian 60% xây dựng thống kê, 20% hiệu chỉnh, 20% kiểm tra; không dùng dữ liệu tương lai hoặc tập test để chọn ngưỡng.
3. Chèn bất thường có kiểm soát trên nền UCI: tăng đột biến, tăng kéo dài, khung giờ khác thường. Giữ seed, nhãn, vị trí và cường độ; dữ liệu nguồn thật được giữ nguyên riêng biệt.
4. UCI không cung cấp nhãn sự cố đã xác minh. Kết quả trên bất thường mô phỏng không chứng minh hiệu quả tại nhà trọ thực; không gán mọi cảnh báo trên dữ liệu chưa có nhãn thành false positive.
5. Chốt quy tắc gộp cảnh báo thành sự kiện, ghép nhãn, warmup, số mẫu tối thiểu và MAD bằng 0 trước khi test. Đo Precision/Recall/F1, cảnh báo sai theo công tơ/ngày trong kịch bản được gán nhãn, và thời gian phát hiện.
6. Đối chiếu tổng hợp với tham chiếu ngoại tuyến cùng quy tắc trùng/trễ. Đo p50/p95/p99 từ thời điểm phát/nhận được định nghĩa rõ đến lúc truy vấn được; không lấy timestamp lịch sử UCI làm mốc tính độ trễ xử lý. Đo độ trễ UI riêng.
7. Dự kiến tải 100/500/1.000 sự kiện mỗi giây khi máy đáp ứng, ít nhất 3 lần mỗi cấu hình sau warmup. Chạy từng nhánh để hạn chế RAM; ghi tải thực đạt, cấu hình máy và thất bại. Đây là thiết kế thí nghiệm, không phải cam kết hiệu năng.

## Những điểm phải giữ đúng về dữ liệu

- Công suất gốc là kW theo khoảng 15 phút; điện năng tương ứng là kW chia 4. Không nhầm công suất với chỉ số công tơ tích lũy.
- Nguồn UCI có quy ước giờ Bồ Đào Nha và đổi giờ mùa hè. Mã hiện diễn giải timestamp không timezone theo UTC để tái lập; đây là hạn chế phải xử lý, không phải ngữ nghĩa đúng của nguồn.
- Script subset hiện chọn phần cuối dữ liệu và lọc dựa trên cả khoảng được chọn. Không tái sử dụng nguyên cách lọc này cho nghiên cứu mà bỏ qua nguy cơ thiên lệch/rò rỉ tập test.
- Không xem giá trị 0 là lỗi một cách tự động; có thể liên quan thời gian công tơ chưa hoạt động hoặc quy ước nguồn.
- Dữ liệu đo mỗi 15 phút không thể cho biết biến động giữa hai lần đo. “Gần thời gian thực” nói về xử lý sau khi dữ liệu đến.
- `.env.example` và Compose vẫn mặc định CSV mẫu; đọc hướng dẫn UCI trong README và kiểm tra cấu hình trước chạy.

## Tài liệu ngoài mã nguồn

Các file hiện được giữ tại `E:\bao_cao_tieu_luan`, không đưa Word/PDF vào Git:

- `De_cuong_TLCN_Tran_Vo_Anh_Khoa_Smart_Energy.docx`: đề cương 16 tuần, bản 10/09/2026.
- `Bao_cao_tong_quan_du_an_Smart_Energy_Streaming.docx`.
- `Bao_cao_kiem_thu_end_to_end_Smart_Energy.docx`.
- `Khoi_phuc_trao_doi_Framework_va_bai_toan_doi_song.md`: trích nguyên văn trao đổi cũ; có phương án mở rộng chưa được chọn hết vào đề cương.

Đường dẫn trên chỉ có trên máy hiện tại. Không đổi kết quả dự kiến thành kết quả thực tế khi cập nhật báo cáo. Nếu yêu cầu mới khác đề cương, ghi quyết định thay đổi và ngày chốt vào tài liệu này.

## Nguyên tắc tiếp tục

Tài liệu, báo cáo và nội dung trình bày chỉ tập trung vào dự án Smart Energy của sinh viên. Không nhắc, dẫn liên kết hoặc so sánh với bài làm của nhóm sinh viên khác. Vẫn trích dẫn nguồn dữ liệu và tài liệu kỹ thuật chính thức khi cần.

Giữ các thay đổi đang có của người làm; chỉ triển khai phần được yêu cầu. Không tự chạy tải lớn, xóa volume, tắt toàn bộ WSL hoặc push GitHub khi chỉ được yêu cầu cập nhật tài liệu. Không lưu mật khẩu thật trong tài liệu. Sau mỗi đợt làm việc, cập nhật PROGRESS với lệnh đã chạy, bằng chứng, phần chưa kiểm chứng và bước tiếp theo.
