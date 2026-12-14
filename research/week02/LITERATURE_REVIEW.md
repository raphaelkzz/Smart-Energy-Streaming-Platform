# Khảo sát tài liệu tuần 2

Ngày truy cập các nguồn: **13/09/2026**. Người thực hiện: **Trần Võ Anh Khoa — 22133031**.

## Cách chọn và đọc tài liệu

Chọn nguồn phục vụ trực tiếp ba vấn đề: ngữ nghĩa xử lý luồng; phát hiện bất thường điện năng; thiết kế phép đánh giá. Ưu tiên tài liệu chính thức và bài báo do tác giả công bố. Không lấy số quảng bá hiệu năng của nhà cung cấp làm kết quả của dự án.

Từ khóa khảo sát gồm `Flink 1.20 time attributes`, `upsert Kafka consistency guarantees`, `RisingWave watermarks emit on window close`, `median absolute deviation`, `precision recall time series`, `electricity consumption anomaly detection`.

Đọc các mục được nêu trong bảng; không tuyên bố tái lập thí nghiệm của bài báo. Tài liệu Flink dùng nhánh 1.20 để gần với cấu hình dự án, không có nghĩa 1.20 là bản mới nhất. Tài liệu RisingWave và ClickHouse trực tuyến thay đổi theo thời gian; cần đối chiếu lại với phiên bản triển khai ở tuần 7.

## Bảng tổng hợp 10 nguồn

| Mã và nguồn | Loại và phần đã khảo sát | Nội dung rút ra | Áp dụng và giới hạn |
|---|---|---|---|
| S1 — [Trindade, ElectricityLoadDiagrams20112014, UCI, 2015](https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014) | Metadata và mô tả dữ liệu gốc; DOI 10.24432/C58C86 | Có 370 điểm/khách hàng, số đo kW mỗi 15 phút; đổi sang kWh bằng chia 4. Nguồn mô tả quy ước đổi giờ và công tơ chưa hoạt động | Lập từ điển và quy tắc thời gian ở tuần 3. Nguồn không cung cấp nhãn sự cố đã xác minh để đánh giá trực tiếp |
| S2 — [Apache Flink 1.20, Time Attributes](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/table/concepts/time_attributes/) | Event time, khai báo watermark và idle source | Event time dựa trên timestamp bản ghi, khác processing time. Watermark hỗ trợ tiến độ xử lý theo thời gian | Thiết kế cửa sổ 15 phút và các kiểm thử trễ. Cùng biểu thức watermark chưa chứng minh hai triển khai xử lý giống nhau |
| S3 — [Apache Flink 1.20, Upsert Kafka](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/connectors/table/upsert-kafka/) | Changelog, consistency guarantees, watermark theo partition | Upsert biểu diễn cập nhật/xóa theo khóa. Exactly-once delivery cần cấu hình sink, không chỉ checkpoint; partition nhàn rỗi có thể cản watermark | Kiểm tra sink, tombstone và phục hồi. Không suy rộng bảo đảm connector thành bảo đảm toàn hệ thống |
| S4 — [RisingWave, What is RisingWave](https://docs.risingwave.com/get-started/intro) | Incremental processing và giao diện SQL | Tích hợp nhận luồng, xử lý tăng dần và phục vụ kết quả qua giao thức tương thích PostgreSQL | Phù hợp để dựng nhánh đối chứng xử lý và serving. Tuyên bố độ trễ trong trang giới thiệu là thông tin nhà cung cấp, không dùng làm số đo |
| S5 — [RisingWave, Watermarks](https://docs.risingwave.com/processing/watermarks) | Cách sinh watermark, dữ liệu trễ và cú pháp | Watermark biểu diễn tiến độ event time; tài liệu mô tả tác động lên bản ghi trễ và trạng thái | Kiểm tra bằng dữ liệu nhỏ trước benchmark. Không coi ví dụ tài liệu là bằng chứng tương thích với source/changelog của dự án |
| S6 — [RisingWave, Emit on window close](https://docs.risingwave.com/processing/emit-on-window-close) | Emit-on-update và emit-on-window-close | Mặc định cập nhật kết quả từng phần; có tùy chọn chốt theo watermark | Dùng kết quả đã chốt cho phép so sánh chính. Khả năng hỗ trợ truy vấn cụ thể phải kiểm chứng trên phiên bản sẽ cài |
| S7 — [ClickHouse, Kafka table engine](https://clickhouse.com/docs/reference/engines/table-engines/integrations/kafka) | Description và mô hình materialized view | Kafka engine kết hợp materialized view nạp dữ liệu vào bảng đích; nhận dữ liệu theo block | Đo cả chặng nạp tới bảng serving. Không chỉ lấy thời điểm Flink phát kết quả làm độ trễ end-to-end |
| S8 — [NIST Dataplot, Median Absolute Deviation](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm) | Định nghĩa MAD và scaled MAD | MAD là trung vị của độ lệch tuyệt đối so với trung vị; có thể dùng làm thước đo phân tán bền vững | Là nền tảng thống kê cho baseline theo công tơ. Tài liệu không chứng minh ngưỡng cụ thể phù hợp điện năng hoặc xác suất báo động nào |
| S9 — [Tatbul và cộng sự, Precision and Recall for Time Series, NeurIPS 2018](https://arxiv.org/html/1803.03639v3) | Động cơ, mục tiêu thiết kế và mô hình đánh giá theo khoảng | Bất thường kéo dài có chồng lấn một phần; vị trí và số lượng khoảng dự báo ảnh hưởng ý nghĩa phép đánh giá | Báo cáo điểm và sự kiện riêng. Quy tắc sự kiện đơn giản của dự án là lựa chọn riêng, không gọi là tái hiện đầy đủ thước đo của bài |
| S10 — [Oprea và cộng sự, Anomaly Detection with Machine Learning Algorithms and Big Data in Electricity Consumption, Sustainability 2021](https://www.mdpi.com/2071-1050/13/19/10963) | Abstract, mô tả phương pháp và kết luận; DOI 10.3390/su131910963 | Dùng dữ liệu công tơ Ireland; phát hiện không giám sát để tạo nhận định nghi vấn, sau đó phân loại. Tác giả nêu đánh giá thời gian thực và kiểm tra hiện trường là hướng mở rộng | Tham khảo cách nối phát hiện với nhu cầu kiểm tra. Không đưa chỉ số của bài vào kết quả Smart Energy; không chuyển nhãn nghi vấn thành sự cố đã xác nhận |

## Ghi chú về hai bài nghiên cứu

### S9 — Đánh giá bất thường theo khoảng

Nesime Tatbul, Tae Jun Lee, Stan Zdonik, Mejbah Alam và Justin Gottschlich trình bày cách mở rộng precision/recall cho bất thường dạng khoảng, với các lựa chọn phù hợp nhu cầu miền ứng dụng. Bản đọc là arXiv v3, sửa ngày 02/01/2019; bài thuộc NeurIPS 2018. [Bài gốc](https://arxiv.org/abs/1803.03639).

Suy luận cho dự án: sự kiện tải tăng kéo dài cần đánh giá khả năng phát hiện và thời gian phát hiện, đồng thời phạt cảnh báo trải quá rộng. Không dùng cách “phát hiện một điểm thì tính đúng toàn khoảng” để làm đẹp F1. Chi tiết ghép sự kiện của dự án phải được khóa trước tập test.

### S10 — Bất thường tiêu thụ và xác nhận thực tế

Simona-Vasilica Oprea, Adela Bâra, Florina Camelia Puican và Ioan Cosmin Radu nghiên cứu dữ liệu điện ghi nhận từ thử nghiệm ở Ireland. Phương pháp, dữ liệu và cách hình thành nhãn khác phạm vi UCI của dự án. [Phương pháp và giới hạn trong bài gốc](https://www.mdpi.com/2071-1050/13/19/10963).

Suy luận cho dự án: UI nên giữ trạng thái “cần kiểm tra” và phản hồi của người quản lý. Không dùng cảnh báo thống kê làm bằng chứng kỹ thuật kết luận gian lận. Phạm vi tuần 2 chỉ khảo sát bài, không cài các thuật toán của tác giả.

## Kết luận lựa chọn

Khảo sát hỗ trợ tiếp tục kế hoạch **hai kiến trúc và hai baseline cảnh báo** đã có trong đề cương. Các nguồn không thiết lập rằng RisingWave nhanh hơn trên máy hiện tại hoặc Median/MAD tốt hơn trên UCI. Cần thực nghiệm riêng để trả lời; đóng góp của tiểu luận nằm ở tính tái lập và đánh giá phù hợp bài toán, không ở việc tự xây một framework xử lý luồng mới.
