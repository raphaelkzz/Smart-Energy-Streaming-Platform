# Ma trận framework và thiết kế đánh giá sơ bộ

Ngày: **13/09/2026**. Chủ nhiệm thực hiện: **Trần Võ Anh Khoa — 22133031**.

Trạng thái: thiết kế khảo sát tuần 2, chưa benchmark. Các giá trị thử nghiệm dưới đây là đề xuất để hiệu chỉnh và khóa ở tuần 4/8, không phải số đo hoặc ngưỡng đã được kiểm chứng. Sinh viên tự đánh giá và chốt thiết kế bằng bằng chứng, không chờ giảng viên góp ý. Mã nguồn không thay đổi theo tài liệu này.

## 1. Đơn vị so sánh

- A — Python replay → Redpanda → Flink → các topic kết quả → ClickHouse → truy vấn.
- B — Cùng replay → Redpanda → RisingWave → truy vấn materialized view.

Redpanda, dữ liệu và replay là phần chung. Chạy hai nhánh lần lượt; đo riêng phần chung và tổng tài nguyên từng nhánh. So sánh **đường xử lý đến kết quả có thể truy vấn**, không chỉ so hai engine. Tầng UI không tham gia benchmark chính.

## 2. Ma trận khảo sát

| Tiêu chí | A — Flink và ClickHouse | B — RisingWave | Cách kiểm chứng sau khảo sát |
|---|---|---|---|
| Phân vai | SQL Flink xử lý, ClickHouse lưu và truy vấn; đã có mã | SQL xử lý và phục vụ kết quả trong một hệ thống; chưa cài | Lập danh sách dịch vụ, cấu hình và số bước triển khai |
| Nhận dữ liệu | Kafka JSON và upsert Kafka trong mã nền | Khả năng Kafka được mô tả trong tài liệu | Thử schema nguồn giống nhau, giá trị null và bản ghi lỗi |
| Cửa sổ | TUMBLE 15 phút, watermark 5 phút trong SQL hiện có | Khảo sát watermark và chế độ phát khi đóng cửa sổ | So khóa và giá trị sau khi cả hai nhánh chốt cùng kỳ dữ liệu |
| Khử trùng | Chọn produced_at sớm nhất theo event_id; serving có view FINAL | Phải viết quy tắc tương đương, chưa có mã | Cùng ID, giá trị xung đột và thời điểm bằng nhau |
| Phục hồi | Có cấu hình checkpoint; chưa đủ bằng chứng xuyên các chặng | Chưa kiểm chứng phục hồi trên máy dự án | Khởi động lại có kiểm soát, đối chiếu thiếu/trùng kết quả |
| Serving | SQL qua HTTP ClickHouse; đã có dashboard | SQL tương thích PostgreSQL theo tài liệu | Cùng truy vấn logic và cách xác định hoàn thành |
| Tài nguyên | Nhiều dịch vụ; chưa có benchmark mới | Số thành phần khác, chưa biết tài nguyên thực | Cùng ngân sách tổng cho nhánh, ghi CPU/RAM và backlog |
| Độ phức tạp | Đã có Dockerfile, Compose, SQL và provisioning | Cần prototype mới và pin phiên bản | Ghi số bước, lỗi cấu hình và thời gian thao tác theo nhật ký |

Các khả năng tài liệu của B dựa trên [RisingWave overview](https://docs.risingwave.com/get-started/intro), [watermarks](https://docs.risingwave.com/processing/watermarks) và [window close](https://docs.risingwave.com/processing/emit-on-window-close). Ngữ nghĩa upsert của A tham chiếu [Flink Upsert Kafka](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/connectors/table/upsert-kafka/). Ô chưa kiểm chứng không được chuyển thành điểm xếp hạng.

## 3. Câu hỏi và giả thuyết

**RQ1:** Với cùng dữ liệu UCI, phép tổng hợp, chính sách thời gian và ngân sách tài nguyên, hai kiến trúc khác nhau thế nào về độ đúng, độ trễ, thông lượng và phục hồi?

Giả thuyết làm việc H1: giảm chặng trung gian có thể giảm độ trễ hoặc công vận hành; khả năng xử lý và tài nguyên thực có thể tạo kết quả ngược lại. Chỉ nhận định ưu/nhược ở các cấu hình đạt kiểm tra độ đúng. Không chọn “nhanh hơn” khi nhánh đó bỏ dữ liệu nhiều hơn.

**RQ2:** Ngưỡng theo công tơ và khung giờ có giảm cảnh báo không mong muốn trên bộ kịch bản được gán nhãn so với ngưỡng cố định, mà không làm giảm quá mức khả năng phát hiện không?

Giả thuyết làm việc H2: Median/MAD phản ánh khác biệt nền tiêu thụ tốt hơn ngưỡng chung. Giả thuyết bị bác bỏ hoặc chưa đủ bằng chứng nếu mất recall, chậm phát hiện hoặc không cải thiện trên tập test. Không cam kết trước mức cải thiện phần trăm.

## 4. Điều kiện để phép so sánh công bằng

1. Cùng manifest dữ liệu, schema, danh sách công tơ, lịch phát, seed và nhãn. Replay không thay đổi giá trị giữa A/B ngoài kịch bản đã định nghĩa.
2. Cùng biên cửa sổ, đơn vị đo, quy ước thời gian và quy tắc tie-break dedup. Những điểm chưa chốt, nhất là DST và ý nghĩa timestamp đầu/cuối khoảng, phải giải quyết trước khi báo cáo điện năng theo ngày.
3. Kết quả chính dùng cửa sổ đã chốt. Kết quả tạm thời nếu đo sẽ được báo cáo riêng, không gộp với kết quả chính.
4. Thiết kế dữ liệu đuôi vượt mốc watermark hoặc cơ chế kết thúc tương đương để kiểm tra các cửa sổ cuối; loại dữ liệu đuôi khỏi miền đánh giá theo manifest. Không tự cho cửa sổ chưa chốt là bản ghi bị mất.
5. Lần chạy độc lập có namespace/topic/volume hoặc quy trình làm sạch được cho phép. Không tự xóa dữ liệu các lần chạy cũ. Ghi offset đầu/cuối và phiên bản phần mềm.
6. Giới hạn tài nguyên tổng nhánh như nhau, gồm các dịch vụ lưu trạng thái mà phiên bản RisingWave yêu cầu. Máy không đủ thì hạ tải cho cả hai; không chạy hai nhánh cạnh tranh tài nguyên.
7. Pin image tag và digest sau thử khả thi. Hiện mã nền khai báo Flink 1.20.5, connector 3.4.0-1.20, ClickHouse 26.7, Redpanda v26.2.1; đây là cấu hình đọc từ file, chưa xác minh image đang chạy. RisingWave chưa được chọn phiên bản.

## 5. Bộ chỉ số và phép đo dự kiến

| Nhóm | Chỉ số | Quy tắc đo và bằng chứng cần lưu |
|---|---|---|
| Độ đúng | Khóa thiếu/thừa; sai lệch count, min/max/avg và kWh | Đối chiếu offline theo khóa `(meter_id, window_start)`; kiểm count chính xác, công bố dung sai số thực trước test |
| Độ trễ | p50/p95/p99 kết quả truy vấn được | Gắn run_id và thời điểm phát bằng đồng hồ đo; probe cùng chu kỳ, đề xuất 100 ms; lưu cả lần chưa thấy kết quả, timeout và khoảng sai số do polling |
| Thông lượng | Số bản ghi logic xử lý mỗi giây và backlog | Tách số nguồn, số message gồm bản sao và số bản ghi hợp lệ; báo tải thực, không chỉ tốc độ đặt producer |
| Tài nguyên | CPU trung bình/đỉnh, RAM đỉnh mỗi nhánh | Đề xuất lấy mẫu 1 giây; lưu máy, giới hạn container và cấu hình Docker/WSL |
| Phục hồi | Thời gian sẵn sàng và thời gian bắt kịp | Đo từ lúc gây lỗi tới khi truy vấn hoạt động và backlog trở về mức nền; kiểm thiếu/trùng sau đó |
| Cảnh báo | Precision/Recall/F1 theo điểm và sự kiện | Tập có nhãn kiểm soát, cùng mask warmup và cùng luật ghép; công bố TP/FP/FN, không chỉ F1 |
| Tác động nghiệp vụ | Cảnh báo dư trên công tơ/ngày; thời gian phát hiện | Gọi là cảnh báo ngoài vùng chèn trên dữ liệu chưa xác minh, không tự nhận là false positive thực tế |

Đối với tổng hợp, đo riêng thời gian từ lúc phát bản ghi đầu cửa sổ đến lúc kết quả cuối truy vấn được và thời gian sau mốc gửi đuôi đủ đóng cửa sổ. Mốc đóng cửa sổ thực cần xác nhận bằng watermark quan sát; mốc gửi đuôi không thay thế hoàn toàn mốc đó. Không dùng `processed_at` hoặc `stored_at` như bằng chứng độc lập rằng client đã truy vấn được.

Tải đề xuất: 100/500/1.000 sự kiện mỗi giây, ít nhất 3 lần mỗi cấu hình khả thi. Khởi động ổn định và thời lượng đo phải công bố trước; bộ dữ liệu phải đủ dài cho thời lượng đó. Đảo thứ tự A/B giữa các lượt, báo kết quả từng lượt và trung vị; 3 lượt chưa đủ để tuyên bố ý nghĩa thống kê rộng.

## 6. Kịch bản kiểm thử cần chuẩn bị

| Mã | Tình huống | Kết quả cần kiểm tra |
|---|---|---|
| C0 | UCI đúng thứ tự, không injection | Tổng hợp khớp tham chiếu; miền cửa sổ được chốt đầy đủ |
| C1 | Gửi bản sao cùng ID, có trường hợp dữ liệu xung đột | Tie-break xác định; không cộng điện năng hai lần |
| C2 | Giữ nguyên event_time nhưng trì hoãn lúc phát | Quan sát trước/sau watermark và ảnh hưởng partition; không chỉ sửa timestamp |
| C3 | Partition im lặng, hết file và có dữ liệu đuôi | Không nhầm kết quả còn mở với mất dữ liệu |
| C4 | Null, schema sai, công suất không hợp lệ | Đối chiếu DLQ và bản ghi hợp lệ; ghi riêng lỗi parse |
| C5 | Khởi động lại dịch vụ tại mốc đã xác định | Phục hồi, offset, kết quả thiếu/trùng sau bắt kịp |
| A1 | Spike tại vị trí có nhãn | Phát hiện điểm và độ trễ |
| A2 | Tải cao kéo dài | Recall sự kiện, cảnh báo dư, thời gian phát hiện |
| A3 | Tải cao trong khung giờ nền thấp | Khả năng ngưỡng theo ngữ cảnh phân biệt bất thường |

Mỗi biến thể chỉ thay đổi một yếu tố ở giai đoạn phân tích ban đầu. Tỷ lệ, độ dài, cường độ và vị trí injection phải có trong manifest; không lựa chọn chỉ những kịch bản làm phương pháp mới thắng.

## 7. Baseline cảnh báo và nhãn

Ngưỡng cố định giữ nguyên quy tắc mã nền `max_kw >= 50 hoặc min_kw = 0` để có mốc đối chiếu. Median/MAD dự kiến lấy lịch sử công tơ trong cùng nhóm thời gian để tính trung vị và mức phân tán, rồi so độ lệch với ngưỡng được chọn trên validation. Định nghĩa MAD tham chiếu [NIST](https://itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm); hệ số phát hiện và quy tắc nhóm là thiết kế của dự án, không phải ngưỡng do nguồn này chứng minh.

Chia 60/20/20 theo thời gian. Bản đánh giá đầu dùng thống kê học từ train và cố định khi test; “thích nghi” ở đây là theo công tơ/ngữ cảnh, chưa đồng nghĩa học trực tuyến. Nếu bổ sung cập nhật cửa sổ lịch sử, phải là biến thể riêng, chấm điểm trước cập nhật và không dùng nhãn test để chọn mẫu học.

Với nhóm ít mẫu hoặc MAD bằng 0, ghi `insufficient_history` hoặc dùng fallback được khóa trên train/validation; công bố tỷ lệ bao phủ, không loại điểm khó khỏi một phương pháp mà vẫn tính cho phương pháp kia.

Đề xuất sự kiện: gộp các điểm cảnh báo liên tiếp của cùng công tơ, không nối qua khoảng mất dữ liệu. Ghép một-một với vùng nhãn bằng độ giao trên hợp (IoU), chọn ngưỡng và luật xử lý hòa trước test. Báo điểm riêng để tránh một cảnh báo kéo dài bao trùm nhiều sự cố đạt điểm giả tạo. Đây là protocol đơn giản của dự án, lấy động cơ từ [Tatbul và cộng sự](https://arxiv.org/html/1803.03639v3), không tái hiện toàn bộ công thức của bài.

Vùng ngoài injection trên UCI không chắc chắn “bình thường”. Vì vậy chỉ số theo nhãn chèn phải mang nhãn **đánh giá kịch bản mô phỏng**; đồng thời ghi số cảnh báo ngoài vùng chèn, không gọi đó là số cảnh báo sai thực địa.

## 8. Quyết định và điểm mở

**Giữ nguyên:** hai kiến trúc, hai baseline, UCI thật, triển khai single-node; khảo sát framework thay vì tự xây framework mới.

**Chưa chốt:** phiên bản RisingWave, quy ước DST/biên số đo, tie-break hoàn chỉnh, dung sai, timeout, độ dài warmup, tham số MAD, luật ghép nhãn và bộ tải chính thức. Mỗi mục phải có quyết định trước tập test, sau thử khả thi và tự rà soát theo tiêu chí đã định. Tuần 2 hoàn thành việc xác định các mục này; chưa hoàn thành việc cài đặt hoặc đo lường chúng.
