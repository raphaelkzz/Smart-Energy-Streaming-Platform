# Báo cáo tuần 2 — Khảo sát tài liệu và framework

Sinh viên: **Trần Võ Anh Khoa — 22133031**. Ngày thực hiện: **13/09/2026**.

Đề tài: **Xây dựng và đánh giá nền tảng xử lý dữ liệu điện năng gần thời gian thực phục vụ giám sát và phát hiện tiêu thụ bất thường**.

## 1. Kết quả tuần 2

Giữ kiến trúc Flink–ClickHouse làm bản nền và chọn RisingWave làm nhánh đối chứng theo đề cương. Phần cảnh báo giới hạn ở ngưỡng cố định và Median/MAD. Hai câu hỏi nghiên cứu và bộ tiêu chí đánh giá đã được cụ thể hóa; chưa có kết quả benchmark hay kết luận phương án nào tốt hơn.

Sản phẩm của tuần:

- [Khảo sát 10 nguồn sơ cấp](LITERATURE_REVIEW.md): hai bài nghiên cứu, tài liệu thống kê, nguồn dữ liệu và tài liệu kỹ thuật chính thức. Mỗi nguồn có nội dung sử dụng và giới hạn áp dụng.
- [Ma trận framework và thiết kế đánh giá sơ bộ](FRAMEWORK_AND_EVALUATION.md): phạm vi so sánh, chỉ số, điều kiện công bằng và các điểm cần thử nghiệm.
- Đối chiếu mã nguồn tại commit `602d315` để xác định khoảng cách giữa bản nền và thiết kế nghiên cứu.

Đây là khảo sát có mục tiêu cho tiểu luận, không phải tổng quan hệ thống toàn bộ lĩnh vực. Tuần 2 không bao gồm cài RisingWave, mở rộng dữ liệu, huấn luyện hoặc chạy thử tải.

## 2. Bài toán và giá trị sử dụng

Người quản lý nhà trọ hoặc tòa nhà nhỏ cần biết công tơ nào tiêu thụ tăng khác thường, thời điểm xảy ra và cảnh báo nào đã được kiểm tra. Demo sẽ cho phép xem biểu đồ, lọc thời gian, xem lý do cảnh báo và ghi chú xử lý. API và UI khách hàng vẫn thuộc tuần 11–13, chưa được triển khai trong tuần này.

Dữ liệu điện UCI được phát lại để mô phỏng dòng số đo. Không coi tên phòng được gán trong demo là bằng chứng triển khai tại công trình thực. Kết quả cảnh báo là gợi ý kiểm tra, không phải chẩn đoán thiết bị hay kết luận gian lận.

## 3. Tổng hợp từ khảo sát

Các nguồn dẫn chi tiết nằm trong [bảng khảo sát](LITERATURE_REVIEW.md). Những quyết định dưới đây là **suy luận thiết kế cho dự án**, không phải kết quả thực nghiệm được sao chép từ nguồn:

1. Chỉ so độ trễ sau khi kết quả của hai nhánh có cùng ý nghĩa. Không so kết quả tạm thời của một nhánh với cửa sổ đã chốt của nhánh còn lại.
2. Đánh giá luồng dữ liệu tới tầng truy vấn, không chỉ quan sát trạng thái RUNNING hoặc checkpoint thành công.
3. Tách lỗi dữ liệu khỏi tiêu thụ bất thường. Bản ghi sai schema, trùng hoặc gửi trễ không tự trở thành nhãn bất thường tiêu thụ.
4. Đánh giá cảnh báo cả theo điểm và theo sự kiện kéo dài. Một khoảng bất thường không nên tạo vô hạn cảnh báo nghiệp vụ.
5. Dùng thống kê theo lịch sử từng công tơ làm phương án so sánh có thể giải thích. Không bổ sung River hoặc mô hình học máy vào phạm vi bắt buộc.

## 4. Khoảng trống cần giải quyết trong dự án

Khảo sát này không đủ để tuyên bố một khoảng trống mới của toàn ngành. Đóng góp phù hợp của tiểu luận là **một thực nghiệm tái lập trong phạm vi cụ thể**, gắn chất lượng dữ liệu, tính đúng của tổng hợp, chi phí xử lý và chất lượng cảnh báo với nhu cầu người quản lý.

Bản nền chưa trả lời được: kết quả có còn đúng khi trùng/trễ và khởi động lại không; RisingWave có phù hợp hơn với cùng tác vụ và tài nguyên không; ngưỡng theo công tơ có giúp giảm cảnh báo không mong muốn trên bộ kịch bản đánh giá không. Các câu hỏi này sẽ được kiểm chứng, kể cả khi kết quả không ủng hộ phương án mới.

## 5. Đối chiếu mã nguồn hiện tại

Các nhận xét sau là kiểm tra tĩnh, không phải lỗi đã tái hiện bằng chạy hệ thống:

| Vị trí | Quan sát | Hệ quả cho kế hoạch |
|---|---|---|
| `flink/sql/pipeline.sql` | Watermark 5 phút, cửa sổ 15 phút, TTL trạng thái 24 giờ | Phải thử partition nhàn rỗi, cửa sổ cuối và bản sao tới sau khi trạng thái hết hạn |
| `flink/sql/pipeline.sql` | Bật checkpoint EXACTLY_ONCE nhưng không khai báo `sink.delivery-guarantee` hay transactional prefix cho upsert sink | Không kết luận toàn pipeline có exactly-once; xem S3 và thử phục hồi xuyên các chặng |
| `clickhouse/init/001_schema.sql` | Bảng serving dùng ReplacingMergeTree; các view đọc với `FINAL` | Truy vấn benchmark phải dùng cùng ý nghĩa dedup, không so bảng vật lý có bản sao với kết quả logic |
| `producer/core.py` | Nhánh injected_late trừ 10 phút khỏi event_time | Đây là dịch timestamp, chưa mô phỏng giữ nguyên số đo nhưng trì hoãn lúc gửi; cần kịch bản trễ đúng nghĩa khi triển khai |
| `producer/prepare_uci_subset.py` | Chọn công tơ bằng thống kê trên toàn khoảng subset | Khi chia thời gian, không dùng tập test để quyết định lựa chọn công tơ hoặc ngưỡng |
| `compose.yaml`, `.env.example` | Giá trị nguồn dự phòng vẫn là CSV mẫu | Tuần tiếp theo phải phân biệt cấu hình UCI và chế độ demo mẫu |

Các file được dẫn theo đường dẫn tương đối từ gốc repository. Không chỉnh code trong đợt khảo sát này; những điểm trên là đầu vào cho tuần 3–8.

## 6. Bàn giao và bước tiếp theo

- Đã hoàn thành sản phẩm khảo sát tuần 2 ở mức tài liệu; **có thể tiếp tục tuần 3 theo quy trình tự thực hiện**.
- Chưa chốt phiên bản RisingWave để chạy. Tuần 7 cần thử khả năng tương thích, sau đó pin version/digest trước benchmark.
- Tuần 3: kiểm kê dữ liệu gốc, checksum, kỳ dữ liệu, đơn vị, quy ước thời gian và phương án chọn 20 công tơ trong 6 tháng. Chưa tải hoặc tạo subset mới trong tuần 2.
- Tuần 4: khóa hợp đồng thời gian, dedup, mẫu kiểm thử và cách gán nhãn. Tuần 8 khóa protocol benchmark sau thử nghiệm khả thi.
- Tự rà soát phạm vi hai kiến trúc, giới hạn đánh giá trên bất thường mô phỏng và tiêu chí UI theo đề cương; không đặt bước chờ giảng viên góp ý.

## 7. Checklist sản phẩm tuần 2

- [x] Có tối thiểu 5 nguồn liên quan, có liên kết và phân loại.
- [x] Có bảng tổng hợp nội dung, giới hạn và cách áp dụng.
- [x] Có ma trận khảo sát Flink–ClickHouse và RisingWave.
- [x] Có câu hỏi nghiên cứu, giả thuyết cần kiểm tra và thước đo.
- [x] Đối chiếu thiết kế với mã nguồn thực tế.
- [x] Cập nhật README, PROJECT_CONTEXT và PROGRESS.
- [x] Xác nhận quy trình tự triển khai, không chờ giảng viên góp ý giữa các tuần.

Không đánh dấu các tuần khác hoàn thành chỉ vì tuần 2 đã có tài liệu.
