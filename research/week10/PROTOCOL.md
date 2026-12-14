# Thiết kế tuần 10 trước đánh giá test

Chốt ngày 07/11/2026. Giữ nguyên phạm vi đề cương: baseline cố định và Median/MAD theo công tơ/khung giờ. Không bổ sung học máy, không thay nhãn hoặc tập dữ liệu tuần 9.

## Quy tắc

Học trung vị và MAD từ số đo **train nguyên bản, ngoài ngày đổi giờ (DST)**, gồm cả ngày trong tuần và cuối tuần. Nhóm theo công tơ và giờ 0–23 trong `source_local_time`, không dùng giờ trên trục mô phỏng. Không nhóm theo thứ trong tuần ở bản này. Mức nền cố định sau train, không cập nhật trực tuyến khi chấm validation/test.

MAD = median(|x − median(x)|). Scale ban đầu là 1,4826 × MAD. Đây là phép đo độ phân tán bền vững, không giả định công suất UCI có phân phối chuẩn hay k là mức xác suất báo động. Định nghĩa tham khảo [NIST](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm); các quy tắc ứng dụng dưới đây là quyết định của dự án.

- Cảnh báo tải cao khi `power > median + k × scale`; giữ thêm quy tắc bằng 0 để cùng phạm vi cảnh báo ngừng ghi/tiêu thụ của baseline. Không đánh giá phát hiện mọi mức sụt giảm công suất.
- Nhóm giờ cần ≥32 số đo; thiếu thì dùng trung vị/MAD toàn công tơ trên train.
- MAD giờ bằng 0 thì dùng MAD toàn công tơ nhưng giữ trung vị giờ. Scale cuối không nhỏ hơn max(1 kW, 1% trị tuyệt đối trung vị đang dùng). Ngưỡng sàn này là giả định kỹ thuật, không phải chuẩn đo lường công tơ.
- Công tơ không đủ 32 số đo train: `insufficient_history`, không phát cảnh báo tự tin. Điểm đó vẫn nằm trong mẫu số chấm điểm (dương bị bỏ lỡ tính FN). Báo coverage riêng. Ngày DST bị loại giống nhau ở cả hai phương pháp.
- Giữ baseline `power >= 50 OR power == 0`. Giữ nhãn, IoU ≥0,1 và ghép sự kiện một-một tuần 9. Không gộp qua khoảng thiếu 15 phút, ngày bị loại hoặc hai ID sự kiện khác nhau.

## Hiệu chỉnh và khóa

Thử k = 2, 3, 4, 5, 6, 8 trên validation. Ưu tiên các k có recall **sự kiện** không thấp hơn baseline trên validation; trong số đó chọn F1 sự kiện lớn nhất. Hòa thì chọn F1 điểm lớn hơn, số cảnh báo ngoài vùng chèn nhỏ hơn, cuối cùng k lớn hơn. Nếu không k nào đạt điều kiện recall, chọn recall sự kiện cao nhất rồi cùng luật hòa và ghi rõ điều kiện không đạt. Không hứa điều kiện tiếp tục giữ trên test.

`select` chỉ fit train và chấm validation, lưu model, toàn bộ ứng viên, protocol và `lock.json`. `test` là lệnh riêng, chỉ chạy sau khi có lock hợp lệ. File lưu theo thư mục mới, không ghi đè lock/kết quả. Hash kiểm mã chấm, nguồn, model, cấu hình và kết quả validation. Không chạy lại tìm k sau khi đọc điểm test.

Nhãn test tuần 9 đã từng dùng báo cáo baseline nên không gọi đây là bộ test hoàn toàn chưa ai thấy. Tuần 10 không dùng điểm test của Median/MAD để chọn tham số; việc tái dùng cùng bộ kịch bản vẫn là giới hạn nghiên cứu.

## Nghiệm thu tuần 10

1. Có hai phương pháp và hàm chấm không cần nhãn khi dự đoán; thống kê mức nền chỉ từ train hợp lệ.
2. Có fallback, thiếu lịch sử, quy tắc bằng 0 và kiểm thử biên ngưỡng; báo độ bao phủ, không bỏ điểm khó.
3. Lưu cả sáu ứng viên validation, luật chọn và lock trước test; chống thay model/cấu hình sau lock.
4. Chấm test theo điểm/sự kiện, từng kiểu nhãn, cảnh báo ngoài vùng chèn và độ trễ theo thời gian nguồn. Baseline phải khớp tuần 9.
5. Tái tạo model, chấm lại với lock, đếm độc lập kết quả, chạy test hồi quy và lưu báo cáo/điểm tiếp tục.

Tuần này là **đánh giá thuật toán ngoại tuyến và hàm dự đoán tái sử dụng**. Không yêu cầu chạy Docker lại, không tự cài cảnh báo vào job Flink/RisingWave, API hay UI; luồng sản phẩm theo tuần 11–13. Hoàn thành không phụ thuộc thuật toán mới có thắng baseline hay không.
