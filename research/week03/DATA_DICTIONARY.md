# Từ điển dữ liệu và quy ước thời gian — tuần 3

Ngày: 20/09/2026. Sinh viên: **Trần Võ Anh Khoa — 22133031**.

## 1. Nguồn và đơn vị

Nguồn: Trindade, A. (2015), *ElectricityLoadDiagrams20112014*, UCI Machine Learning Repository, DOI [10.24432/C58C86](https://doi.org/10.24432/C58C86). [Trang dữ liệu chính thức](https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014), truy cập 20/09/2026; giấy phép CC BY 4.0, cần giữ ghi công khi phân phối lại.

File gốc `data/raw/uci-electricity/LD2011_2014.txt`: văn bản dạng rộng, phân cách `;`, dấu phẩy thập phân, trường có thể đặt trong dấu nháy kép. Đọc UTF-8 có hỗ trợ BOM. Không sử dụng file phụ `__MACOSX/._LD2011_2014.txt` làm dữ liệu.

| Trường gốc | Kiểu/ngữ nghĩa | Quy tắc |
|---|---|---|
| Cột đầu, tên rỗng | Nhãn giờ địa phương, `yyyy-mm-dd hh:mm:ss` | Giữ nguyên; nguồn mô tả giờ Bồ Đào Nha, không phải UTC |
| `MT_001`…`MT_370` | Công suất kW tại độ phân giải 15 phút | Mỗi cột là một khách hàng/điểm đo ẩn danh; không suy ra loại hình nhà ở |
| Số 0 | Giá trị đo/giá trị do quy ước của nguồn | Không tự coi là thiếu dữ liệu, mất điện hoặc bất thường; có thể liên quan khách hàng chưa hoạt động |

Theo nguồn, điện năng tương ứng được tính bằng `kW / 4` (kWh). Không phải chỉ số công tơ tích lũy. Chưa dùng công thức này để tuyên bố điện năng theo ngày thực vào ngày đổi giờ.

## 2. Tập con nghiên cứu đã tạo

Đường dẫn tương đối: `artifacts/week03/uci_2014_h1_20meters.csv`. UTF-8, dấu phẩy phân cách trường, dấu chấm thập phân, kết thúc dòng LF.

| Trường | Kiểu khi sử dụng | Ý nghĩa/kiểm tra |
|---|---|---|
| `meter_id` | Chuỗi | Một trong 20 ID trong manifest; giữ ID UCI, chưa gán phòng thật |
| `source_local_time` | Nhãn datetime không timezone | Nhãn gốc, thuộc `[2014-01-01 00:00:00, 2014-07-01 00:00:00)` |
| `power_kw` | Số thập phân hữu hạn | Giữ toàn bộ chữ số nguồn, chỉ đổi dấu phẩy thành dấu chấm; không làm tròn sáu chữ số, không nội suy, không chèn bất thường |
| `split` | `train`, `validation`, `test` | Chia theo thứ tự nhãn thời gian, cùng biên cho tất cả công tơ; không chia ngẫu nhiên từng dòng |
| `source_day_quality` | `regular`, `dst_transition_day` | Cờ cho cả ngày đổi giờ; `regular` chỉ nói không thuộc ngày chuyển giờ, không phải nhãn “bình thường” về nghiệp vụ |

Khóa duy nhất là `(meter_id, source_local_time)`. Thứ tự: thời gian tăng dần, sau đó ID tăng dần. Chưa có `event_id`, timestamp UTC hoặc nhãn sự cố đã xác minh.

## 3. DST: giữ dữ liệu gốc, không tự tạo sự chắc chắn

Nguồn mô tả một lưới 96 mẫu/ngày dù có đổi giờ: tháng 3 có đoạn đệm 0, tháng 10 có đoạn gộp. Do vậy không được đơn giản gắn hậu tố `Z`, thêm một giờ cho mọi nhãn, hoặc nhân đôi các dòng tháng 10 để giả lập giờ thực.

Công cụ dùng `zoneinfo.ZoneInfo('Europe/Lisbon')` để tìm ngày đổi offset, **chỉ gắn cờ ngày**, không chuyển từng mẫu sang UTC. Ngày 30/03/2014 được giữ đủ 96 nhãn nhưng loại khỏi thống kê chọn công tơ. Cả 1.920 số đo thuộc ngày này vẫn nằm trong CSV; chưa khóa chính sách loại/gộp/đánh giá của benchmark.

Kiểm tra trực tiếp bản dữ liệu hiện có cho thấy ở các nhãn 01:00, 01:15, 01:30, 01:45 ngày 30/03/2014, số công tơ bằng 0 lần lượt là **253, 252, 252, 252 trên 370**, không phải toàn bộ. Đây là chênh lệch giữa mô tả nguồn và quan sát; không tự xác định nguyên nhân hoặc sửa giá trị. Bằng chứng máy đọc được nằm trong `data_audit.json → dst_days`.

Tuần 4 cần quyết định rõ nhãn chỉ đầu hay cuối khoảng, thời gian kỹ thuật để replay và cách xử lý DST trước khi tổng hợp theo ngày. Nếu dùng trục thời gian mô phỏng đều 15 phút thì phải đặt tên là thời gian mô phỏng, không gọi đó là UTC lịch sử đã khôi phục chính xác.

## 4. Khả năng tích hợp

Tập này là **bản dữ liệu nghiên cứu ngoại tuyến, chưa đưa trực tiếp vào producer**. Cố ý dùng `source_local_time` thay vì `event_time` để tránh producer hiện tại tự diễn giải nhãn địa phương thành UTC. Không đổi `PRODUCER_SOURCE` sang file mới lúc này. Tập UCI bảy ngày và cấu hình Docker hiện có không bị thay đổi.

Phụ thuộc công cụ: Python 3.10 trở lên, thư viện chuẩn và dữ liệu múi giờ IANA. Trên Windows nếu thiếu `Europe/Lisbon`, cài `tzdata` trong môi trường Python dùng để chạy. Lần kiểm tra này dùng runtime Python 3.12.14 có sẵn dữ liệu múi giờ.
