# Quy tắc dữ liệu và thời gian — tuần 4

Ngày chốt: **30/09/2026**. Người thực hiện: **Trần Võ Anh Khoa — 22133031**.
Phiên bản: `week04-v1`, bản tin dự kiến `schema_version=2`. Đây là hợp đồng cho phần tích hợp tuần 5; producer và SQL đang vận hành vẫn dùng phiên bản 1.

## 1. Dữ liệu đầu vào được cố định

Dùng đúng CSV tuần 3, SHA-256 trong [replay_plan.json](replay_plan.json). Giữ MT_002…MT_021, nhãn từ `2014-01-01 00:00:00` đến trước `2014-07-01 00:00:00`, 17.376 mốc × 20 công tơ. Không chọn lại công tơ theo số đo tập kiểm tra. Công cụ dừng nếu checksum, thứ tự, số dòng, nhãn thời gian hoặc phần chia dữ liệu khác manifest tuần 3.

Nguồn UCI mô tả số đo kW mỗi 15 phút, đổi sang kWh bằng cách chia 4; nhãn giờ theo giờ Bồ Đào Nha và có quy ước riêng vào ngày đổi giờ. Nguồn chưa xác định rõ nhãn là đầu hay cuối khoảng trong phần mô tả đã đọc. Vì vậy dự án không tự xác nhận một phép đổi sang UTC lịch sử. [UCI — ElectricityLoadDiagrams20112014](https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014), đọc 30/09/2026.

## 2. Ba loại thời gian

| Trường/thời gian | Ý nghĩa | Cách dùng |
|---|---|---|
| `source_local_time` | Nhãn nguyên bản của UCI, chưa có múi giờ | Tra nguồn, chia train/validation/test và xác định ngày/giờ nguồn |
| `event_time_ms`, `interval_end_ms` | Đầu và cuối khoảng trên trục mô phỏng | Tổng hợp và tạo thứ tự sự kiện cho phép thử pipeline |
| Thời điểm gửi/nhận thực tế | Đồng hồ của lần chạy | Đo tốc độ và độ trễ khi tích hợp; chưa có trong phép thử ngoại tuyến |

Quy ước kỹ thuật đã chốt: mốc nguồn đầu tiên ánh xạ vào **2020-01-01 00:00:00 UTC mô phỏng**; mỗi nhãn tiếp theo cách 900.000 ms. Với chỉ số mốc `i` bắt đầu từ 0:

```text
event_time_ms = 1577836800000 + i × 900000
interval_end_ms = event_time_ms + 900000
khoảng mô phỏng = [event_time_ms, interval_end_ms)
```

`event_time_ms` là **đầu khoảng mô phỏng do dự án quy định**, không khẳng định là đầu khoảng của số đo nguồn. Nhãn gốc không bị trừ hoặc cộng 15 phút. Không gắn chữ Z vào nhãn nguồn để nhận là UTC thật. Không dùng ngày trong tuần/tháng của trục 2020 làm đặc trưng sinh hoạt nguồn; năm 2020 còn có ngày nhuận, nên chỉ dùng nhãn nguồn khi cần khung giờ/ngày.

Khoảng cuối mô phỏng kết thúc ở mốc neo cộng 17.376 × 15 phút. Tất cả cửa sổ là nửa kín `[đầu, cuối)`: giá trị đúng mốc cuối thuộc khoảng tiếp theo. Không dùng chênh lệch giữa giờ máy hiện tại và năm 2020/2014 để báo độ trễ hệ thống.

## 3. Ngày đổi giờ và cách chia dữ liệu

Giữ đủ 1.920 số đo ngày 30/03/2014. Các dòng này vẫn tham gia kiểm tra truyền, khử trùng và tính toán theo công thức kỹ thuật. Gắn `consumption_evaluation_eligible=false` để loại khỏi thống kê tiêu thụ thông thường, học ngưỡng, chèn nhãn và chấm cảnh báo ở các tuần tiếp theo. Không tự sửa thành 0, nội suy hay xóa khỏi nguồn. Không báo điện năng ngày này là điện năng thực đã khôi phục chính xác.

| Phần | Nhãn đầu nguồn, bao gồm | Nhãn cuối nguồn, bao gồm | Số đo giữ lại | Đủ điều kiện đánh giá tiêu thụ |
|---|---|---|---:|---:|
| Train | 01/01/2014 00:00 | 19/04/2014 14:00 | 208.500 | 206.580 |
| Validation | 19/04/2014 14:15 | 25/05/2014 18:45 | 69.500 | 69.500 |
| Test | 25/05/2014 19:00 | 30/06/2014 23:45 | 69.520 | 69.520 |

Biên và nhãn chia giữ nguyên tuần 3, tính trên 17.376 mốc trước khi áp dụng mặt nạ ngày đổi giờ. Không chia lại thành đúng 60/20/20 sau khi loại ngày đó. Mặt nạ là quy tắc chất lượng thời gian, không phải nhãn sự cố. Chính sách này chỉ được kiểm tra trên tập sáu tháng đã chọn; nếu mở rộng sang tháng 10 phải rà soát lại theo phiên bản hợp đồng mới.

## 4. Schema chuẩn hóa ngoại tuyến

`normalize()` trong [công cụ tuần 4](../../scripts/plan_replay_week04.py) tạo các trường dưới đây. Luồng chuẩn hóa toàn bộ được kiểm tra và tính checksum, không ghi thêm một bản lớn ra đĩa. Các bản tin mẫu được lưu trong bộ kịch bản nhỏ.

| Trường | Kiểu | Quy tắc |
|---|---|---|
| `schema_version` | Số nguyên | Bằng 2 |
| `dataset_id` | Chuỗi hex | SHA-256 của CSV tuần 3 |
| `event_id` | Chuỗi hex | SHA-256 UTF-8 của `dataset_id|meter_id|source_local_time|2` |
| `meter_id` | Chuỗi | Một ID trong danh sách đã khóa |
| `source_local_time` | Chuỗi | Nhãn gốc, định dạng `YYYY-MM-DD HH:MM:SS` |
| `time_basis` | Chuỗi | `simulated_regular_15m` |
| `event_time_ms` | Số nguyên 64 bit | Đầu khoảng mô phỏng, thẳng hàng 15 phút |
| `interval_end_ms` | Số nguyên 64 bit | Đầu khoảng cộng 900.000 ms |
| `power_kw` | Chuỗi thập phân | Giữ chữ số nguồn; phải hữu hạn và không âm; 0 vẫn hợp lệ |
| `split` | Chuỗi | `train`, `validation` hoặc `test`, theo biên đã khóa |
| `source_day_quality` | Chuỗi | `regular` hoặc `dst_transition_day` |
| `consumption_evaluation_eligible` | Boolean | True khi `source_day_quality=regular` |
| `record_kind` | Chuỗi | `measurement`; bản ghi đuôi dùng `tail` |

`power_kw` được lưu dưới dạng chuỗi để giữ chữ số thập phân khi tuần 4 chuẩn hóa. Khi tích hợp cần kiểm tra rồi chuyển kiểu số rõ ràng tại engine. Chưa làm tròn sáu chữ số như producer cũ. Hợp đồng v2 không tự loại số đo >1.000 kW theo ngưỡng thiết bị chưa biết; giới hạn v1 phải được rà soát khi tích hợp. Mẫu hiện tại vẫn dưới mức này.

Khóa không chứa giá trị công suất hoặc thời điểm gửi. Cùng số đo được gửi lại phải giữ ID; bản sao có giá trị khác mới có thể được phát hiện là xung đột. Bản tin bọc ngoài gồm `run_id`, `delivery_seq`, `partition`, `event`. Khóa lưu kết quả giữa các lần chạy cần có `run_id`, hoặc dùng topic/bảng riêng. Đổi `run_id` không đổi ID logic của số đo.

Bản ghi `tail` là dữ liệu điều khiển sinh ra, có mã `tail:<meter>:<timestamp>`, công suất 0, cùng công tơ, thời gian sau miền đánh giá. Nó không có nhãn nguồn/split/mặt nạ; không được giả là số đo UCI. Tầng đọc phải phân biệt hai loại bản ghi. Lỗi JSON hoặc thiếu trường phải được ghi nhận riêng; oracle tuần 4 chỉ nhận đối tượng Python đã đọc được, chưa thử lỗi parser JSON của engine.

## 5. Trùng, xung đột và tổng hợp

Trong cùng một lần chạy, nhận bản hợp lệ đầu tiên theo thứ tự giao nhận đã lưu. Bản giống hệt cùng ID bị bỏ qua; bản hợp lệ cùng ID nhưng payload khác bị đưa vào danh sách xung đột, giữ giá trị đầu. Bản sai định dạng xuất hiện trước không được giữ chỗ của bản hợp lệ sau. Thứ tự giao nhận của phép thử chuẩn một partition được xác định bởi `delivery_seq`, sau này đối chiếu bằng Kafka offset; không chọn theo thời điểm máy có thể bằng nhau.

Với tập hiện tại, mỗi công tơ có đúng một số đo logic trong một khoảng 15 phút. Sau khử trùng: `reading_count=1`, `min=max=avg=power_kw`, `energy_kwh=power_kw/4`. Không cộng bản sao và không nội suy bản bị loại. Nếu mở rộng nhiều số đo trong cùng khoảng phải tăng phiên bản quy tắc tích phân; oracle này không đại diện cho dữ liệu IoT lấy mẫu không đều.

Đối chiếu tuần 5: khóa cửa sổ và số lượng phải khớp chính xác. Với số thực, chấp nhận `|thực tế − tham chiếu| <= max(1e-6, 1e-9 × |tham chiếu|)` cho từng giá trị kW/kWh; báo sai lệch tối đa, không chỉ trạng thái đạt. Tham chiếu dùng Decimal; kết quả v2 và v1 không được trộn vào cùng bảng để kết luận nghiên cứu.

## 6. Điểm cần triển khai tuần 5

Producer v1 đang thay timestamp khi chèn trễ, làm tròn số đo và không mang `record_kind`, `split`, mặt nạ DST. SQL v1 chưa có đường xử lý xung đột/đến sau đóng cửa sổ, chưa tách đuôi khỏi báo cáo. Các điểm này đã được thiết kế ở tuần 4, chưa sửa luồng Docker. Không đổi `.env` sang CSV tuần 3 hoặc JSONL tuần 4 để chạy bằng producer v1.
