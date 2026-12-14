# Cách phát lại và kiểm tra — tuần 4

Ngày: **30/09/2026**. Cấu hình cố định tại [replay_plan.json](replay_plan.json); xem [quy tắc dữ liệu](DATA_CONTRACT.md).

## 1. Phép thử đang có

Công cụ đọc và kiểm tra toàn bộ 347.520 số đo. Sau đó lấy đúng **8 mốc đầu × 20 công tơ = 160 số đo** để tạo bảy kịch bản nhỏ, cùng mô hình tính kết quả mong đợi. Phần lấy mẫu đầu nhằm kiểm tra quy tắc, không đại diện cho hiệu năng hoặc chất lượng cảnh báo của sáu tháng. Bộ test tổng hợp riêng kiểm tra DST, biên cửa sổ và giá trị sai.

Lịch phát lưu từng bản tin theo thứ tự; không ngủ hoặc gửi lên mạng. Trùng được chọn bằng `random.Random(22133031)` trong Python 3.10.0, gồm 5 vị trí trên 160 số đo. JSONL và kết quả tham chiếu có SHA-256 để phát hiện thay đổi thuật toán hoặc phiên bản. Dùng lại lịch đã kiểm tra cho cả hai kiến trúc khi triển khai, không gọi lại ngẫu nhiên riêng cho mỗi nhánh.

Khi gửi thật: bổ sung thời điểm gửi thực tế và log xác nhận từ broker; giữ nguyên `event`, `delivery_seq`, `run_id`. Tốc độ thử khả thi dự kiến 100 **message/giây**, có tính bản sao và đuôi. Đây là tham số dự kiến, tuần 4 không đo thông lượng. Mỗi lần thí nghiệm cần một run_id mới; lưu ánh xạ các ID thực tế về kịch bản, không trộn kết quả các lần chạy.

## 2. Dữ liệu đến muộn

Giữ nguyên thời gian đo và giá trị; chỉ dời vị trí gửi. Ví dụ giữ lại số đo công tơ đầu ở mốc 00:00, gửi sau nhóm 00:15 hoặc sau nhóm 00:30. Đây là độ trễ theo **tiến độ thời gian sự kiện mô phỏng**, không có nghĩa chờ 15/30 phút ngoài đời.

Mô hình tham chiếu một partition cập nhật mốc chốt `W = max(event_time đã nhận hợp lệ) − 5 phút` sau mỗi bản tin. Khoảng đóng khi `W >= interval_end`; bản đến trước lúc đóng được nhận, bản đến sau đưa vào danh sách trễ và không thay kết quả đã chốt. Bản trùng/xung đột/lỗi không đẩy mốc chốt. Quy tắc bằng nhau được kiểm thử rõ; cần kiểm tra thêm ranh giới millisecond của engine ở tuần 5.

| Tình huống | Diễn giải | Kết quả mô hình trên 160 số đo |
|---|---|---|
| `C0_ordered` | Gửi đúng thứ tự rồi gửi đuôi | 160 khoảng đóng; không còn khoảng mở |
| `C1_duplicate` | Gửi thêm 5 bản sao giống hệt | Bỏ 5 bản sao; điện năng bằng C0 |
| `C1_conflict` | Một bản sao cùng ID nhưng công suất khác | Ghi 1 xung đột; giữ số đo đầu; điện năng bằng C0 |
| `C2_open_window` | Một số đo gửi sau nhóm thời gian kế tiếp | Khoảng chưa đóng; giữ đủ 160 số đo |
| `C2_closed_window` | Một số đo gửi sau hai nhóm thời gian | Ghi 1 bản trễ; chốt 159 khoảng, không bù số đo bị loại |
| `C3_no_tail` | Dừng ngay khi hết file | 120 khoảng đóng, 40 khoảng còn mở |
| `C4_invalid` | Gửi trước 4 bản lỗi: thiếu ID, sai phiên bản, âm, NaN | Ghi 4 lỗi; các bản hợp lệ sau vẫn được nhận |

Mô hình trên là quy tắc thiết kế, **không giả lập đầy đủ lịch thực thi Flink**. Flink có phát watermark định kỳ hoặc theo sự kiện; với nhiều partition, watermark đầu ra phụ thuộc partition chậm nhất, và partition im lặng cần được xử lý riêng. [Tài liệu Flink 1.20 về thời gian, watermark và nguồn im lặng](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/table/concepts/time_attributes/), đọc 30/09/2026.

Phép thử độ đúng ban đầu sẽ dùng một partition ở cả raw và valid, không chỉ đặt parallelism=1. Khi tích hợp C2, quan sát watermark tại toán tử tổng hợp: chỉ thả bản trễ sau khi xác nhận mốc chốt đã đạt điều kiện tương ứng; với trường hợp khoảng còn mở, dừng phát các mốc cao hơn cho đến khi bản giữ lại được nhận. Ghi watermark và offset thực tế, đặt timeout hữu hạn; nếu không quan sát được thì ghi “chưa chứng minh”, không ép kết quả engine khớp oracle bằng giả định về thời gian chờ.

## 3. Kết thúc file và dữ liệu đuôi

Đọc hết file không tự làm một Kafka source kết thúc. Thiết kế tạo **hai nhóm đuôi, mỗi nhóm có đủ 20 công tơ**, tất cả ở sau miền đánh giá. Mốc đuôi đầu là bội số 15 phút đầu tiên lớn hơn `kết thúc miền + 5 phút`; nhóm sau cách thêm 15 phút. Trong fixture: miền kết thúc 02:00, đuôi ở 02:15 và 02:30 trên trục mô phỏng.

Đuôi không được tính điện năng, sinh cảnh báo, tính số đo nguồn hoặc tham gia train/test. Nhưng nó phải đi tới **mọi chặng phát watermark**, gồm nguồn raw và nguồn valid ở kiến trúc hai chặng; lọc đuôi trước nguồn valid có thể khiến cửa sổ cuối vẫn không đóng. Khi tích hợp cần giữ loại bản ghi xuyên chặng, cho thời gian tiến lên, rồi loại khỏi miền kết quả và cảnh báo đúng vị trí.

Điều kiện hoàn thành live gồm: đã giao đủ bản tin có xác nhận, watermark tại chặng cuối vượt biên đánh giá, đủ khóa kết quả và không còn ghi cập nhật cho miền đó trong khoảng chờ đã khóa. Broker flush thành công hoặc producer thoát chưa đủ chứng minh hoàn thành. Tuần 5 phải có kiểm tra này; hai nhóm đuôi trong mô hình chưa là bằng chứng cả hệ thống đã đóng đủ cửa sổ.

Kịch bản partition im lặng đã thiết kế cho bước mở rộng: tăng lên hai partition; cho partition thứ hai dừng, ghi watermark có/không cấu hình idle timeout; sau đó gửi đuôi rõ partition cho cả hai. Không suy ra hành vi nhiều partition từ bảy fixture một partition hiện tại. Kiểm thử khởi động lại/phục hồi thuộc tuần 6.

## 4. Chạy lại và bằng chứng

Tại thư mục dự án, dùng Python 3.10 trở lên; không cần Docker hoặc cài thư viện mới:

```powershell
python scripts/plan_replay_week04.py
python -m unittest discover -s producer/tests -p test_replay_week04.py -v
powershell -ExecutionPolicy Bypass -File scripts/run_tests.ps1
```

Lệnh đầu kiểm tra checksum và cấu trúc toàn bộ tập tuần 3, tính checksum luồng chuẩn hóa, rồi tạo `artifacts/week04/*.jsonl`, các file `*.expected.json` và [verification.json](verification.json). Thư mục artifacts bị gitignore; chạy lại để tái tạo. Không ghi đè UCI gốc, tập bảy ngày hoặc cấu hình Docker. File expected chứa từng khóa và giá trị để dùng đối chiếu sau này, chưa phải kết quả lấy từ ClickHouse.

Tiêu chí nghiệm thu tuần 4: kiểm tra đủ 347.520 dòng, ID duy nhất, split/mặt nạ giữ đúng; bảy fixture đạt kết quả bảng trên; chạy lại cùng nguồn/cấu hình cho checksum giống nhau; unit test biên đạt; tài liệu nêu rõ việc còn phải làm khi tích hợp. Bộ oracle chỉ kiểm các trường phục vụ mô hình trên, không thay một bộ kiểm tra schema/JSON ở biên nhận thật.
