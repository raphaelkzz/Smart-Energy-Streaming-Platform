# Báo cáo tuần 3 — Kiểm kê và chuẩn bị bộ dữ liệu UCI

Sinh viên: **Trần Võ Anh Khoa — MSSV 22133031**, thực hiện cá nhân. Ngày thực hiện: **20/09/2026**.

Đề tài: **Xây dựng và đánh giá nền tảng xử lý dữ liệu điện năng gần thời gian thực phục vụ giám sát và phát hiện tiêu thụ bất thường**.

## 1. Mục tiêu và kết quả

Hoàn thành sản phẩm dữ liệu tuần 3: kiểm kê nguồn, kiểm tra tính toàn vẹn, lập từ điển, khảo sát chất lượng và tạo tập con sáu tháng cho 20 công tơ có thể tái lập. Không khởi động Docker, không benchmark, không triển khai RisingWave hoặc UI.

| Hạng mục | Kết quả thực đo |
|---|---|
| File nguồn | 710.998.915 byte, 140.256 nhãn thời gian × 370 công tơ |
| Số giá trị đã kiểm tra | 51.894.720 |
| Nhãn đầu/cuối nguồn | 01/01/2011 00:15:00 → 01/01/2015 00:00:00 |
| Cấu trúc/thời gian | Không dòng trống, sai số cột, nhãn sai định dạng, nhãn trùng, đảo thứ tự hoặc bước khác 15 phút |
| Giá trị | Không ô trống, lỗi parse, NaN/Inf hay số âm |
| Số 0 trong nguồn | 10.457.342; không tự coi là lỗi |
| Khoảng tập con | `[01/01/2014 00:00:00, 01/07/2014 00:00:00)` theo nhãn gốc |
| Kích thước tập con | 17.376 mốc × 20 công tơ = **347.520 số đo**, 20.396.393 byte |
| Ngày DST trong tập con | 30/03/2014; **1.920 số đo được gắn cờ**, vẫn giữ nguyên |

Nguồn đã tồn tại tại máy nên không tải lại. Kiểm tra ZIP và đọc member tới hết để xác thực CRC; SHA-256 của TXT khớp member ZIP. Đây là đối chiếu **hai bản cục bộ**, không phải chứng nhận checksum chính thức từ máy chủ UCI.

## 2. Phương án chọn mẫu, không dùng tập test để chọn công tơ

Quy tắc được viết trong [selection_plan.json](selection_plan.json) trước lượt chạy tạo tập con:

1. Chọn cố định sáu tháng đầu năm 2014; không tìm khoảng thời gian cho kết quả cảnh báo đẹp nhất.
2. Chia số mốc theo thời gian: `floor(60% N)` train, `floor(20% N)` validation, phần còn lại test. Toàn bộ công tơ dùng cùng biên.
3. Chỉ trên train và ngoài ngày DST, yêu cầu đủ dữ liệu hữu hạn, không âm và ít nhất 95% mẫu dương.
4. Xếp ID tăng dần, lấy 20 ID đầu đủ điều kiện. Không dùng cực đại, trung bình của validation/test hoặc nhãn bất thường để chọn mẫu.
5. Giữ toàn bộ giá trị validation/test sau khi đã chọn; không loại điểm 0 hoặc cao bất thường để cải thiện chỉ số.

Có **342 công tơ đủ điều kiện**. Chọn **MT_002 đến MT_021** (20 ID liên tiếp). MT_001 có 9.705/10.329 mẫu train ngoài DST dương, không đạt 95%. Đây là mẫu thuận tiện của các khách hàng đang hoạt động; không đại diện cho 370 khách hàng hoặc nhà trọ thực, và không được tự đổi danh sách sau khi xem kết quả test.

| Phần | Nhãn đầu | Nhãn cuối, bao gồm | Mốc thời gian | Số đo |
|---|---|---|---:|---:|
| Train | 01/01/2014 00:00 | 19/04/2014 14:00 | 10.425 | 208.500 |
| Validation | 19/04/2014 14:15 | 25/05/2014 18:45 | 3.475 | 69.500 |
| Test | 25/05/2014 19:00 | 30/06/2014 23:45 | 3.476 | 69.520 |

Đây là phân vùng dữ liệu đầu vào để tránh rò rỉ khi chọn mẫu; protocol cảnh báo và benchmark vẫn phải khóa trước thực nghiệm theo kế hoạch tuần 4–8. Việc kiểm tra chất lượng test không được dùng để hiệu chỉnh ngưỡng hoặc chọn lại mẫu.

## 3. Phát hiện chất lượng và giới hạn

- Nguồn có 95 nhãn trong ngày đầu và 1 nhãn trong ngày cuối do biên file 00:15→00:00. Không có bước thời gian bị khuyết giữa hai biên; không tự thêm một dòng để ép mọi ngày có 96 mẫu.
- Ngày DST có 96 nhãn trong nguồn. Tại 01:00–01:45 ngày 30/03/2014, chỉ 253/252/252/252 trên 370 công tơ bằng 0, khác mô tả “mọi điểm” của nguồn. Chưa biết nguyên nhân; giữ dữ liệu và báo cáo khác biệt thay vì tự sửa.
- Trong tập con, số 0 theo train/validation/test là **238/72/40**. Không dùng số 0 làm nhãn sự cố thật.
- Công suất lớn nhất của tập con là khoảng **575,08 kW**. ID UCI không có thông tin để khẳng định đây là công tơ nhà trọ. Ngưỡng cố định 50 kW của bản nền không mặc nhiên phù hợp với nhóm công tơ mới; chưa đánh giá chất lượng cảnh báo trong tuần 3.
- Không có nhãn sự cố thực đã xác minh; `source_day_quality` là cờ chất lượng thời gian, không phải nhãn anomaly.
- Chưa quy đổi nhãn gốc sang UTC; chưa chốt ý nghĩa đầu/cuối khoảng. Tập con chưa tương thích trực tiếp với producer hiện tại. Xem [từ điển và chính sách thời gian](DATA_DICTIONARY.md).

## 4. Tính toàn vẹn và bằng chứng

| Đối tượng | SHA-256 |
|---|---|
| ZIP nguồn | `f6c4d0e0df12ecdb9ea008dd6eef3518adb52c559d04a9bac2e1b81dcfc8d4e1` |
| TXT nguồn/member ZIP | `d51565f2cb5a6b768d06ba1bbd3c084c6e2f3aab07f00c6f2dcb80e90175124b` |
| CSV sáu tháng | `8e9004632cadbb16e68de18eb2e357cd65e81e491ea1a210c5d1674c3dbadbe2` |

- [data_audit.json](data_audit.json): thống kê đầy đủ 370 công tơ, thống kê train dùng chọn mẫu, danh sách ID, biên chia và checksum.
- [verification.json](verification.json): kiểm tra ngoại tuyến độc lập, đối chiếu từng giá trị CSV với nguồn, khóa duy nhất, biên split và số dòng. Không coi đây là bằng chứng E2E streaming.
- Bộ unit test: **14 test đạt**, gồm 6 test mới về parse, lựa chọn, biên chia, DST, bảo toàn số đo và không thay đổi danh sách công tơ khi thay các giá trị tương lai trong dữ liệu kiểm thử.

## 5. Chạy tái lập

Từ thư mục gốc dự án, dùng Python 3.10+ có múi giờ `Europe/Lisbon`:

```powershell
python scripts/audit_uci_week03.py
python scripts/verify_uci_week03.py
python -m unittest discover -s producer/tests -v
git diff --check
```

Lần thực hiện này dùng Python 3.12.14. Hai lệnh kiểm tra và tạo tập con chỉ cần thư viện chuẩn của Python.

Nếu chưa có nguồn, xem `scripts/download_uci.ps1` để tải từ UCI, sau đó chạy kiểm tra. Script tải cũ chỉ kiểm tra file/thư mục tồn tại, không đủ để chứng minh tải hoàn chỉnh; công cụ tuần 3 kiểm tra archive và TXT trước khi tạo subset.

Chạy lại công cụ sẽ cập nhật CSV và các JSON đầu ra do chính công cụ tạo; không sửa TXT, ZIP, `.env`, Compose hoặc `data/uci_meter_readings.csv`. CSV 20 MB nằm trong `artifacts/` đã được gitignore, không đẩy dữ liệu lớn vào Git; giữ script, kế hoạch, báo cáo và checksum để tái tạo.

## 6. Bước tiếp theo — tuần 4

1. Chốt hợp đồng dữ liệu: thời gian nguồn, thời gian mô phỏng/UTC, đầu-cuối khoảng, xử lý ngày DST và khóa sự kiện.
2. Thiết kế replay giữ nguyên nhãn gốc, gửi trễ bằng trì hoãn phát, không sửa timestamp đo; chuẩn bị kịch bản trùng/trễ/cửa sổ cuối.
3. Thống nhất schema giữa nhánh Flink–ClickHouse và RisingWave; giữ manifest chia thời gian và danh sách công tơ.
4. Chỉ sau khi hợp đồng rõ mới nối tập mới vào pipeline và chuẩn hóa mặc định UCI, kèm test tương ứng. Không đổi cấu hình chạy trong tuần 3.

Tự rà soát và thực hiện theo đề cương; không có bước chờ giảng viên góp ý giữa tuần.

## Nguồn tham khảo

Trindade, A. (2015). [ElectricityLoadDiagrams20112014 — UCI](https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014), DOI 10.24432/C58C86. Dùng thông tin định dạng, đơn vị, giờ địa phương và hạn chế DST; toàn bộ số đo chất lượng ở trên được tính từ file thực tế, không lấy thống kê mô tả làm kết quả kiểm thử.
