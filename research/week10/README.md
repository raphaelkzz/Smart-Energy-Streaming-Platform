# Báo cáo tuần 10 — Ngưỡng theo công tơ và khung giờ

Thực hiện ngày **07/11/2026**, Trần Võ Anh Khoa — 22133031. Đã triển khai, hiệu chỉnh trên validation, khóa tham số và chấm test. Công việc tuần 10 hoàn tất; **chất lượng phát hiện có đánh đổi, không đạt 100% và chưa phù hợp để thay hoàn toàn baseline**.

## Đã làm gì?

1. Viết chương trình Median/MAD theo công tơ và giờ trong ngày, dùng giờ nguồn UCI. Học mức nền từ **206.580 số đo train hợp lệ**, tạo 480 nhóm (20 công tơ × 24 giờ). Không học từ nhãn chèn, validation hoặc test; 1.920 số đo ngày đổi giờ không tham gia học.
2. Bổ sung cách xử lý khi nhóm ít dữ liệu, MAD bằng 0 và công tơ chưa có lịch sử. Có kiểm thử ngưỡng đúng bằng biên, số đo bằng 0, dữ liệu lỗi, ngắt quãng thời gian và nhãn không ảnh hưởng dự đoán.
3. Thử sáu hệ số k trên **69.500 số đo validation**. Theo luật chốt trước, chọn **k = 8**, lưu model/cấu hình/kết quả validation cùng checksum trong `lock.json` trước lệnh chấm test.
4. Chấm **69.520 số đo test** với k đã khóa, không chọn lại sau khi thấy điểm. So sánh hai phương pháp trên cùng nhãn và cùng luật ghép sự kiện tuần 9.
5. Tái tạo model từ train, chấm lại cả sáu ứng viên validation và test, kiểm checksum, đếm TP/FP/FN độc lập từ file dự đoán. Kết quả tái lập trùng khớp; baseline khớp báo cáo tuần 9. **56/56 bài kiểm thử cục bộ đạt**, gồm 14 bài mới của tuần 10.

Mã chính: `scripts/median_mad_week10.py`. [Thiết kế khóa trước khi thử](PROTOCOL.md), [cấu hình](protocol.json), [lock](run-20261107/lock.json), [kiểm tra tái lập](run-20261107/verification.json).

## Phương pháp hoạt động thế nào?

Với mỗi công tơ và giờ, tính mức tiêu thụ điển hình bằng trung vị, và độ dao động thông thường bằng MAD. Cảnh báo khi công suất lớn hơn `trung vị + k × scale`, hoặc bằng 0. Scale dựa trên 1,4826 × MAD, có ngưỡng sàn để không phát cảnh báo chỉ vì nhóm có MAD bằng 0. Định nghĩa MAD tham khảo [NIST](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm); số mẫu tối thiểu và ngưỡng sàn là lựa chọn của dự án, không phải ngưỡng đã được xác nhận ngoài thực tế.

Nhóm giờ cần ít nhất 32 số đo train. Nếu thiếu thì dùng mức nền toàn công tơ; nếu vẫn không đủ thì ghi `insufficient_history`. Những điểm này không bị loại khỏi mẫu số đánh giá. Trên tập validation và test hiện tại, **100% điểm đủ lịch sử để chấm**, không có điểm bị loại vì thiếu model. Đây là độ bao phủ, không phải độ chính xác.

Bản này phát hiện tải tăng cao và giá trị bằng 0, chưa phát hiện mọi kiểu sụt giảm công suất. Mức nền cố định sau train; “theo ngữ cảnh” không có nghĩa tự học trực tuyến.

## Kết quả trên tập test

### Theo từng điểm đo

Có 260 điểm được chèn bất thường trong test. Ngoài vùng chèn không có nhãn xác minh là bình thường, nên **không gọi các cảnh báo ở đó là báo sai thực địa**.

| Chỉ số | Ngưỡng cố định | Median/MAD, k = 8 |
|---|---:|---:|
| Điểm bất thường phát hiện được | 217 / 260 | 109 / 260 |
| Điểm bất thường bị bỏ lỡ | 43 | 151 |
| Điểm cảnh báo ngoài vùng chèn | 29.419 | 60 |
| Precision theo nhãn chèn | 0,73% | 64,50% |
| Recall theo nhãn chèn | 83,46% | 41,92% |
| F1 theo điểm | 1,45% | 50,82% |
| Cảnh báo ngoài vùng chèn / công tơ-ngày | 40,78 | 0,083 |

### Theo sự kiện

Ghép một-một với vùng nhãn bằng IoU ≥0,1. Cảnh báo quá dài bao trùm vùng nhãn chưa chắc được tính là một sự kiện ghép đúng.

| Chỉ số | Ngưỡng cố định | Median/MAD, k = 8 |
|---|---:|---:|
| Sự kiện ghép đúng / 60 nhãn | 30 / 60 | 36 / 60 |
| Sự kiện cảnh báo không ghép được | 1.271 | 21 |
| Precision sự kiện | 2,31% | 63,16% |
| Recall sự kiện | 50,00% | 60,00% |
| F1 sự kiện | 4,41% | 61,54% |
| Vùng nhãn không có điểm cảnh báo nào | 9 | 24 |

Hai dòng “ghép đúng” và “không có cảnh báo nào” đo hai điều khác nhau: baseline có cảnh báo giao với 51 vùng nhãn nhưng chỉ 30 vùng đạt luật ghép IoU; Median/MAD giao với 36 và cả 36 đạt luật ghép. Vì vậy không được diễn giải 36 so với 30 là phát hiện mọi kiểu sự cố tốt hơn.

Ở các vùng có điểm cảnh báo trên test, cảnh báo đầu tiên trùng mốc điểm chèn đầu tiên, độ trễ theo dữ liệu là 0 phút. Kết quả này có điều kiện trên các vùng được phát hiện, không bao gồm 24 vùng Median/MAD bỏ lỡ. Dữ liệu có độ phân giải 15 phút; đây **không phải độ trễ xử lý luồng, phản ứng tức thời hay kết quả đo trên Docker**.

### Phân theo kiểu bất thường

| Kiểu nhãn | Ngưỡng cố định: điểm phát hiện | Median/MAD: điểm phát hiện |
|---|---:|---:|
| Tăng vọt | 17 / 20 | 15 / 20 |
| Tải cao kéo dài | 132 / 160 | 27 / 160 |
| Tải cao ở giờ nền thấp | 68 / 80 | 67 / 80 |

## Nhận xét và giới hạn

Ngưỡng theo công tơ giảm mạnh cảnh báo ngoài vùng chèn và tăng F1 theo cả điểm lẫn sự kiện trên bộ kịch bản này. Tuy nhiên, recall theo điểm giảm 41,54 điểm phần trăm, đặc biệt yếu ở tải cao kéo dài. **Chưa đủ cơ sở xác nhận giả thuyết “giảm cảnh báo mà không giảm đáng kể khả năng phát hiện” theo mọi chỉ số.** Điều kiện recall khi chọn k chỉ áp dụng cho sự kiện trên validation, không ràng buộc recall điểm.

Không tăng/giảm k sau khi đọc test để làm đẹp kết quả. k = 8 là đầu trên của lưới thử hiện tại, không phải tối ưu trên mọi ngưỡng. Bộ nhãn chỉ có một seed, ba kiểu tăng tải, trên 20 công tơ; dữ liệu không đại diện đã được xác nhận cho nhà trọ. Chưa có nhãn sự cố thật, nên kết quả chưa chứng minh khả năng phát hiện rò điện, trộm điện hoặc hỏng thiết bị.

Baseline test đã được báo cáo ở tuần 9; không gọi đây là một tập test hoàn toàn chưa từng được xem. Việc chọn k tuần 10 chỉ dùng validation. Thực nghiệm chính thức cần ghi rõ giới hạn tái dùng tập kịch bản và quy trình đánh giá bổ sung được chốt trước.

## Kết quả lưu ở đâu và chạy lại ra sao?

- [Model](run-20261107/model.json): thống kê train từng công tơ/giờ.
- [Validation](run-20261107/validation.json): toàn bộ sáu ứng viên, không chỉ phương án tốt nhất.
- [Test](run-20261107/test.json): kết quả hai phương pháp, từng loại nhãn, trạng thái fallback, checksum file dự đoán.
- `artifacts/week10/run-20261107/test_predictions.csv`: 69.520 dòng, giữ ID công tơ, giờ nguồn, nhãn, hai quyết định cảnh báo, ngưỡng và trạng thái.
- [Nghiệm thu](completion.json): các mục và bằng chứng tuần 10. Dữ liệu nguồn và kết quả tuần 9 không bị ghi đè.

Từ thư mục gốc, dùng Python venv đã chuẩn bị, không cần Docker:

```powershell
# Dùng tên thư mục mới. Mỗi lệnh tạo bằng chứng một lần, không ghi đè file cũ.
.\artifacts\research_runtime\Scripts\python.exe scripts/median_mad_week10.py select --run-dir research/week10/run-moi
.\artifacts\research_runtime\Scripts\python.exe scripts/median_mad_week10.py test --run-dir research/week10/run-moi
.\artifacts\research_runtime\Scripts\python.exe scripts/median_mad_week10.py verify --run-dir research/week10/run-moi
.\artifacts\research_runtime\Scripts\python.exe -m unittest discover -s tests
.\artifacts\research_runtime\Scripts\python.exe -m unittest discover -s producer/tests
```

Không sửa model, cấu hình hoặc mã đã khóa rồi dùng lại lock cũ. Dữ liệu đầu vào phải khớp checksum tuần 9. Chạy lại để xác nhận tái lập, không dùng kết quả test để mở vòng tìm tham số mới.

## Nội dung tiến độ ngắn để đưa vào báo cáo

**Công việc đã thực hiện:** Xây dựng ngưỡng cảnh báo theo từng công tơ và giờ trong ngày. Dùng dữ liệu train để học mức tiêu thụ thông thường, thử sáu hệ số trên validation rồi khóa lựa chọn trước khi chấm test. Bổ sung kiểm thử và chương trình lưu kết quả từng số đo.

**Kết quả đạt được:** Hoàn thành hai cách cảnh báo để đối chiếu, tạo 480 nhóm mức nền. Chạy chấm 69.520 số đo test và xác nhận tái lập. Cảnh báo ngoài vùng chèn giảm từ 29.419 xuống 60, nhưng số điểm bất thường phát hiện được giảm từ 217 xuống 109 trên tổng 260 điểm có nhãn. Cả 56 bài kiểm thử đều đạt.

**Khó khăn / giới hạn:** Ngưỡng được chọn còn bỏ lỡ nhiều điểm trong các đợt tải cao kéo dài. Nhãn là tình huống mô phỏng, chưa thể dùng kết quả để kết luận khả năng phát hiện sự cố điện thực tế. Thuật toán mới chạy ngoại tuyến, chưa nối cảnh báo vào luồng hoặc giao diện khách hàng.

**Kế hoạch tuần tới:** Tuần 11 xây dựng API, đăng nhập và giới hạn quyền xem theo công tơ. Giữ model/ngưỡng đã khóa để bảo toàn kết quả nghiên cứu; chưa tự triển khai tuần 11 trong đợt này.
