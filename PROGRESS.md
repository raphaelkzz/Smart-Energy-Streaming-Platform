# Tiến độ và điểm tiếp tục

**14/12/2026 · Hồ sơ bảo vệ.** Bản Word 8 trang và slide PDF 11 trang bổ sung xác nhận email, độ đầy đủ của số đo và so sánh theo tuần. Đã thử lại trên Edge với Mailpit và ClickHouse. Ảnh thiếu bốn kỳ minh họa ca kiểm thử có chủ đích. Gói mã nguồn kèm tập con UCI và dự đoán tuần 10 nằm cùng bộ tài liệu tại `outputs/bao-ve-20261214/` trên máy dự án. Trên máy mới, xem [cách dựng hệ thống](research/week15/README.md) và [cấu hình hộp thư thử](README.md#chạy-ứng-dụng-với-hộp-thư-thử-trên-máy).

**13/12/2026 · So với tuần trước.** Đã đối chiếu 20 công tơ × 24 cặp tuần trên API đọc ClickHouse với CSV UCI. Cả 440 cặp đủ điều kiện khớp tổng điện năng từng tuần và từng khung 4 giờ. 40 cặp có ngày đổi giờ được loại đúng. Kiểm tra trên Edge ở chiều rộng 1.366 và 390 px. Bộ kiểm thử gồm 65 bài phía dự án, 28 bài producer và 22 bài giao diện. [Cách trình diễn](README.md#thử-trên-dữ-liệu-có-sẵn).

**Bổ sung sau tuần 16.** Đã thêm số kỳ đo nhận được theo công tơ/ngày và đăng ký có xác nhận email. ClickHouse trả đủ 96/96 kỳ của MT_003 ngày 01/06/2014. Ca kiểm thử bỏ bốn kỳ trả 92/96. Đã dùng Edge đăng ký, nhận thư qua SMTP cục bộ trong Mailpit, mở liên kết, đặt mật khẩu và đăng nhập. Đạt 59 kiểm thử dự án, 28 kiểm thử producer và 21 kiểm thử giao diện. Để gửi đến hộp thư bên ngoài cần cấu hình SMTP thật. [Cách chạy](README.md#chạy-ứng-dụng-với-hộp-thư-thử-trên-máy).

Cập nhật ngày **06/12/2026**. Đã hoàn thành công việc đến hết tuần 16. Sinh viên tự triển khai và kiểm tra. Tuần là mốc tương đối, chưa gán lịch học phần.

## Sản phẩm tuần 15 và tuần 16

Tuần 15 hoàn thành phân tích, kết luận, báo cáo tổng hợp và [hướng dẫn tái lập](research/week15/README.md). Tuần 16 đã đóng gói mã nguồn, chuẩn bị slide, ghi video demo và cập nhật bảng tiến độ. Kiểm thử cuối đạt 104/104, 120/120 nhóm công tơ/tháng và 192/192 khoảng trong lượt phát mới. Đã diễn tập xác nhận, lưu ghi chú, đăng nhập lại và thu hồi quyền. [Bằng chứng và kịch bản bảo vệ](research/week16/README.md).

## Sản phẩm tuần 14

Đã chạy 6 lượt làm nóng và 12 lượt chính trên các kho dữ liệu riêng theo vòng và nhánh. Hai mức tải 100/500 bản tin/giây, mỗi mức lặp ba lần cho từng nhánh. Tất cả lượt chính khớp 7.680 khoảng đo/lượt. Đã lưu số liệu từng lượt, biểu đồ, môi trường và nhật ký gốc. [Báo cáo và kết quả tuần 14](research/week14/README.md).

## Sản phẩm tuần 13

Đã hiển thị cảnh báo theo công tơ và ngày, lưu xác nhận và ghi chú riêng cho từng tài khoản. Lượt phát lại có 192 số đo từ hai công tơ. MT_003 có tám khoảng công suất bằng 0 và MT_002 không có cảnh báo. Đã kiểm tra trên trình duyệt việc lưu ghi chú, đăng nhập lại và thu hồi quyền. 104 kiểm thử cục bộ đạt. [Báo cáo tuần 13 và bằng chứng](research/week13/README.md).

## Sản phẩm tuần 12

- [Báo cáo và hướng dẫn chạy UI](research/week12/README.md), [tiêu chí nghiệm thu](research/week12/ACCEPTANCE.md), [kết quả 5/5 mục](research/week12/completion.json).
- React/Vite: đăng nhập, tổng quan, chi tiết công tơ; lọc tối đa 31 ngày, biểu đồ công suất/điện năng ngày và bảng số đo phân trang. Build tĩnh được FastAPI phục vụ tại `/ui/`, cùng origin với API. Không sinh dữ liệu mẫu hoặc lưu token vào browser storage.
- Ngày 11/11 đã kiểm tra trình duyệt với API/ClickHouse thật: khách hàng đúng phạm vi, quản trị 20 công tơ; toàn tháng 1 tải đủ 2.976 số đo; DST, thu hồi quyền, hết phiên, lỗi/thử lại, bàn phím Enter và bố cục 1.366/390 px đạt. [Ảnh giao diện](research/week12/screenshots/detail-desktop.jpg).
- Kiểm tra HTTP ngày 11/11 đạt 12 nhóm, 120/120 nhóm công tơ/tháng khớp UCI, sai khác bằng 0. Ngày 15/11 bổ sung regression cho ô ngày native, chạy lại 21 test frontend + 52 test gốc + 28 producer = **101/101 đạt**; build và pip check đạt, lock tuần 10 không đổi. Không ghi bằng chứng ngày 11/11 thành lần chạy mới.
- Hoàn thành 100% phạm vi tuần 12. Ngày 15/11 không có listener cổng 8000, Docker engine tắt. Còn thư mục QA tạm trong `artifacts/week12/` do bước dọn bị chặn, 0 phiên chưa hết hạn; không nằm trong Git hoặc dữ liệu tài khoản thường xuyên. Chưa push/deploy. Tuần 13 là bước tiếp theo.

## Sản phẩm tuần 11

- [Báo cáo, lệnh chạy và đặc tả API](research/week11/README.md), [nghiệm thu 5/5 mục](research/week11/completion.json), [bằng chứng HTTP/ClickHouse](research/week11/run-20261107/verification.json).
- FastAPI: đăng nhập/đăng xuất, phiên lưu SQLite, mật khẩu Argon2id. Quyền công tơ áp dụng tại máy chủ cho danh sách, chi tiết, số đo và tổng hợp. Quản trị được cấp/thu hồi quyền; khách hàng bị chặn khi sửa quyền hoặc đọc công tơ khác.
- View chỉ đọc `api_week11_windows` lấy kết quả `fl-full-v1` từ ClickHouse: 347.520 cửa sổ. Đối chiếu 120 nhóm công tơ/tháng khớp nguồn UCI, 345.600 cửa sổ khi loại ngày đổi giờ; sai khác tổng điện năng bằng 0. Đọc 192 số đo qua 6 trang không thiếu/trùng.
- 78/78 kiểm thử cục bộ đạt (22 bài mới); 12 nhóm kiểm tra HTTP thật đạt. `pip check` và kiểm tra khóa tuần 10 đạt. API không có quyền đọc bảng gốc/ghi ClickHouse. Bí mật ở `artifacts/api/`, đã giới hạn ACL của Windows, không đưa vào Git.
- Hoàn thành 100% phạm vi tuần 11. Đợt này chỉ bật ClickHouse để đọc kết quả đã có, không phát lại pipeline hoặc chạy benchmark. Đã dừng API kiểm thử và ClickHouse; tài khoản kiểm thử tạm được xóa. Chưa tạo tài khoản mặc định; có lệnh tạo tài khoản riêng trong hướng dẫn. Chưa push GitHub.

## Sản phẩm tuần 10

- [Báo cáo chi tiết](research/week10/README.md), [protocol](research/week10/PROTOCOL.md), [nghiệm thu 5/5 mục](research/week10/completion.json).
- Median/MAD theo công tơ/giờ, train cố định: 206.580 số đo, 480 nhóm. Sáu k được chấm trên validation; chọn k = 8 và khóa model/cấu hình trước test.
- Test 69.520 số đo: cảnh báo ngoài vùng chèn giảm 29.419 → 60 nhưng điểm bất thường phát hiện giảm 217 → 109 trên 260 điểm chèn. Sự kiện ghép đúng theo IoU 30 → 36 trên 60 nhãn. Không nhận là cải thiện mọi chỉ số hoặc cảnh báo sự cố thật.
- Tái tạo model, chấm lại validation/test và đếm TP/FP/FN độc lập đều khớp. Baseline trùng tuần 9. 56/56 bài kiểm thử đạt, gồm 14 bài mới. Không bật Docker hoặc đổi pipeline đang có.
- Đã hoàn thành công việc tuần 10 (100% phạm vi ngoại tuyến), chưa nối module cảnh báo vào streaming/API/UI. File dự đoán ở `artifacts/week10/run-20261107/`; model/lock/số liệu gọn ở `research/week10/run-20261107/`.

## Điểm tiếp tục hiện tại

Nghiệm thu đợt 06/11: **tuần 5, 6, 7, 8 và 9 đều đạt 5/5 mục bắt buộc (100% từng tuần)**. Toàn UCI 347.520/347.520 kết quả đúng; 12 lượt pilot đạt; có 120 sự kiện mô phỏng và 520 điểm chèn nhãn. Không coi 100% tiến độ là 100% độ chính xác cảnh báo.

Kết thúc đợt chạy đã dừng các container nghiên cứu, giữ nguyên volume và bằng chứng. Báo cáo Excel mới: `outputs/week05-09-progress-20261106/Bao_cao_tien_do_tuan_5_den_9_Tran_Vo_Anh_Khoa.xlsx`; các file Excel cũ được giữ để xem lịch sử.

1. Đọc [hướng dẫn bản nghiên cứu](research/README.md). Bản `research` tách với SQL `v2` cũ và demo `v1`; không dùng bảng/demo cũ để kết luận kết quả mới.
2. Các ca trùng/xung đột/trễ/lỗi có nhật ký, oracle độc lập và mốc chốt logic xác định. Phạm vi một partition và ID chuẩn hóa, chưa bao gồm mọi đầu vào tùy ý hay HA.
3. [Tuần 8](research/week08/README.md) đã có phép đo thử, [tuần 14](research/week14/README.md) đã có kết quả chính thức. [Tuần 9](research/week09/README.md) có nhãn mô phỏng và phương pháp cảnh báo ngưỡng cố định.
4. Báo cáo và hướng dẫn tuần 15 đã hoàn thành. Bộ hồ sơ bảo vệ nằm ở `outputs/bao-ve-20261206/`.
5. Chưa push thay đổi đợt này. Giữ dữ liệu lớn ở `artifacts/`, báo cáo Excel trong `outputs/`; không xóa các kết quả lịch sử.

## Lịch sử các đợt trước

Các mục tuần 2–7 sau đây mô tả trạng thái **tại thời điểm báo cáo cũ**. Điểm chưa hoàn thiện lúc đó không thay thế kết quả nghiệm thu mới ở đầu tài liệu.

## Sản phẩm tuần 6–7

- [Tuần 6](research/week06/README.md): nhánh Redpanda → Flink → ClickHouse nhận 1.960 bản tin UCI; cả baseline và lượt restart ClickHouse giữa lúc phát đều có 1.920/1.920 cửa sổ đúng. p95 độ trễ từ producer đến ClickHouse lần lượt 7.440 và 49.691 ms. Đã lấy mẫu RAM/CPU container, nhưng mới một lượt mỗi trường hợp và chưa thử phục hồi Flink/Redpanda.
- [Tuần 7](research/week07/README.md): RisingWave v2.8.2 đọc cùng topic, dùng watermark 5 phút và cửa sổ 15 phút; 1.920/1.920 cửa sổ khớp cùng tham chiếu ngoại tuyến, không thiếu/thừa/sai vượt ngưỡng. Đây là nhánh gộp thử nghiệm, chưa có DLQ/khử trùng/sink tương đương toàn bộ pipeline Flink.
- [Bằng chứng tuần 6](research/week06/verification.json), [phục hồi](research/week06/recovery.json), [tuần 7](research/week07/verification.json). Chi tiết từng lượt trong `artifacts/` bị gitignore. Tuần 8 cần khóa giao thức đo và lặp nhiều lượt trước khi so sánh tốc độ/tài nguyên.

## Sản phẩm tuần 5

- [Báo cáo và lệnh chạy lại](research/week05/README.md). Nhánh v2 riêng: lịch phát UCI có checksum, producer, Redpanda, hai job Flink, ClickHouse và script đối chiếu với kết quả tính độc lập.
- Mẫu 160 số đo/40 bản tin đuôi đã chạy: 160/160 cửa sổ khớp, thiếu/thừa 0, sai khác lớn nhất `1E-14`. 34/34 test cục bộ đạt, Compose config hợp lệ.
- Toàn bộ sáu tháng đã chạy: 347.520 số đo + 40 bản tin đuôi được xác nhận; 347.520/347.520 cửa sổ khớp tham chiếu, không thiếu/thừa/sai vượt ngưỡng; sai khác lớn nhất `1E-14`. [Bằng chứng tuần 5](research/week05/verification.json).
- Chưa áp dụng trên Flink thật các tình huống trùng, trễ, xung đột và lỗi của bộ thiết kế tuần 4. Phép đo tuần 6 và nhánh RisingWave tuần 7 là thử nghiệm sơ bộ, chưa phải benchmark hoàn chỉnh; UI khách hàng chưa có.

## Sản phẩm tuần 4 đã hoàn thành

- [Báo cáo và sơ đồ tuần 4](research/week04/README.md), [quy tắc dữ liệu/thời gian](research/week04/DATA_CONTRACT.md), [protocol](research/week04/REPLAY_PROTOCOL.md), [cấu hình cố định](research/week04/replay_plan.json).
- Kiểm đủ 347.520 số đo và ID riêng; giữ split, số đo và checksum nguồn. Đánh dấu 1.920 dòng ngày đổi giờ, còn 345.600 dòng đủ điều kiện theo quy tắc thời gian để đánh giá tiêu thụ.
- Bảy kịch bản ngoại tuyến từ 160 số đo đầu: đúng thứ tự, trùng, xung đột, trễ trước/sau đóng khoảng, không đuôi, lỗi dữ liệu. Có đuôi chốt 160 khoảng; không đuôi còn 40 khoảng mở trong mô hình.
- [Bằng chứng](research/week04/verification.json); hai lần chạy cùng checksum. 32 test cục bộ đạt (14 test mới), Compose config hợp lệ. Fixture/kết quả từng khóa và log ở `artifacts/week04/`.
- Chưa gửi bản tin mới qua Redpanda/Flink/ClickHouse, chưa chạy Docker/E2E/benchmark. Hợp đồng v2 cần tích hợp tuần 5; bản nền v1 không nhận trực tiếp dữ liệu mới.

## Sản phẩm tuần 3 đã hoàn thành

- [Báo cáo tuần 3](research/week03/README.md), [từ điển và DST](research/week03/DATA_DICTIONARY.md), [kế hoạch chọn mẫu](research/week03/selection_plan.json).
- Kiểm tra nguồn hiện có: 140.256 mốc, 370 công tơ, 51.894.720 giá trị; không tải lại, TXT khớp member ZIP bằng SHA-256.
- Tạo `artifacts/week03/uci_2014_h1_20meters.csv`: 347.520 số đo, MT_002…MT_021, tháng 1–6/2014; chọn trên train, giữ nguyên giá trị và gắn cờ 1.920 số đo ngày DST.
- [Thống kê kiểm tra](research/week03/data_audit.json), [đối chiếu độc lập toàn bộ subset](research/week03/verification.json); 14 unit test đạt, gồm 6 test mới.
- Chưa đổi timezone của producer, cấu hình UCI mặc định, `.env` hoặc Compose. Tập nghiên cứu dùng `source_local_time`, chưa cắm trực tiếp vào pipeline. Không chạy Docker/E2E, chưa có benchmark.

## Sản phẩm tuần 2 đã hoàn thành

- [Báo cáo tuần 2](research/week02/README.md) và đối chiếu mã nguồn tại commit `602d315`.
- [Khảo sát 10 nguồn sơ cấp](research/week02/LITERATURE_REVIEW.md), gồm hai bài nghiên cứu và tài liệu chính thức liên quan trực tiếp.
- [Ma trận hai kiến trúc và thiết kế đánh giá sơ bộ](research/week02/FRAMEWORK_AND_EVALUATION.md): RQ1/RQ2, giả thuyết, metric, kịch bản và điều kiện so sánh.
- Không tải dữ liệu mới, không chạy Docker, không thay code và không có benchmark mới. Chưa chốt phiên bản RisingWave hoặc thông số thí nghiệm cuối cùng.

## Bằng chứng bản nền ở thời điểm bàn giao 10/09/2026

- Mã nền tại commit `f1a97da` (`Initial commit: Smart Energy Streaming Platform`); đây là commit trước đợt sửa tài liệu này, không phải định danh vĩnh viễn của bản mới nhất.
- Đã đọc README, Compose, `.env.example`, producer, SQL Flink và các script để xác định chức năng hiện có. Working tree sạch trước khi sửa tài liệu.
- Có Python producer/replay, script tải và chọn subset UCI, Flink validation/dedup/window, ClickHouse serving và Grafana provisioning.
- Có unit/contract tests và `scripts/verify_stack.ps1`. Script verify kiểm tra endpoint, dữ liệu khác 0 và trạng thái job cơ bản; chưa chứng minh độ đúng end-to-end hoặc chất lượng cảnh báo.
- Chưa có RisingWave, Median/MAD, FastAPI, React hoặc bộ đánh giá khoa học hoàn chỉnh.
- Đợt bàn giao này **không tải dữ liệu, không chạy Docker, không chạy lại E2E**; trạng thái container đang chạy/dừng chưa được xác minh.
- Số liệu E2E 28/08/2026 trong README là kết quả lịch sử kế thừa, cần log/tham chiếu và chạy tái lập trước khi dùng làm kết luận nghiên cứu.

## Việc tiếp theo từng đề xuất ngày 18/10 (lưu lịch sử)

1. Tiếp tục theo đề cương và tự kiểm tra sản phẩm từng tuần; không chờ phản hồi giảng viên và không tự mở rộng sang River hoặc IoT thật.
2. Hoàn thiện các ca trùng/trễ/xung đột/lỗi trên nhánh v2 theo protocol tuần 4; hiện mới đối chiếu lịch chuẩn.
3. Giữ nhánh v1 và v2 tách biệt; quyết định sau liệu có chuyển mặc định `.env.example`/bootstrap sang UCI hay không. `run_id` đã tách lần chạy v2; không trộn kết quả các lần thử.
4. Tuần 8: khóa protocol benchmark (mốc độ trễ tương đương, warmup, số lượt lặp, giới hạn CPU/RAM, hành vi lỗi) trước thực nghiệm chính thức. Tuần 6 đã thử restart ClickHouse, tuần 7 đã kiểm nhánh RisingWave trên lịch chuẩn một partition; không suy rộng ra phục hồi Flink hoặc nhiều partition.
5. Giữ danh sách công tơ/split tuần 3, không dùng test để chọn lại mẫu hoặc ngưỡng. Cập nhật PROGRESS theo bằng chứng, không dùng đề xuất làm kết quả đo.

## Lộ trình 16 tuần

Tất cả công việc do **Trần Võ Anh Khoa — 22133031** phụ trách. Bảng dưới là kế hoạch; trạng thái tuần 2–4 được ghi riêng ở đầu tài liệu, các hàng khác không tự coi là đã hoàn thành.

| Tuần | Công việc | Sản phẩm bàn giao |
|---|---|---|
| 1 | Chốt bài toán, phạm vi và rà soát bản nền | Đề cương được tự rà soát, chức năng bắt buộc |
| 2 | Khảo sát ít nhất 5 tài liệu và framework | Bảng tài liệu, câu hỏi nghiên cứu, tiêu chí so sánh |
| 3 | Kiểm tra UCI, chọn khoảng 6 tháng và 20 công tơ | Checksum, từ điển và báo cáo chất lượng dữ liệu |
| 4 | Thiết kế schema, trùng/trễ, chia thời gian và replay | Sơ đồ, hợp đồng dữ liệu, cấu hình tái lập |
| 5 | Hoàn thiện pipeline nền với UCI | Đối chiếu tổng hợp với tham chiếu ngoại tuyến |
| 6 | Đo độ trễ/tài nguyên, kiểm thử phục hồi | Bộ test tích hợp và số đo baseline |
| 7 | Dựng nhánh RisingWave tương đương | Kết quả đối chiếu và khác biệt ngữ nghĩa |
| 8 | Chạy thử benchmark và chốt protocol | Cấu hình cố định, báo cáo giữa kỳ |
| 9 | Chèn bất thường có nhãn, ngưỡng cố định | Seed, nhãn và baseline tái lập |
| 10 | Median/MAD và hiệu chỉnh validation | Hai phương pháp, khóa ngưỡng trước test |
| 11 | API, đăng nhập và quyền công tơ | Đặc tả và kiểm thử quyền truy cập |
| 12 | UI tổng quan và chi tiết công tơ | Biểu đồ đọc dữ liệu thật từ API |
| 13 | Xác nhận cảnh báo, ghi chú và demo | Luồng từ replay đến UI được kiểm thử |
| 14 | Thực nghiệm chính thức, lặp ≥ 3 lần | Log, chỉ số gốc và biểu đồ đánh giá |
| 15 | Phân tích, báo cáo và README tái lập | Kết luận, giới hạn và hướng dẫn chạy |
| 16 | Tự rà soát, kiểm thử cuối và chuẩn bị bảo vệ | Phiên bản chốt, báo cáo, slide, video dự phòng |

## Giới hạn được ghi nhận ở giai đoạn đầu (lịch sử)

- UCI chưa là mặc định xuyên suốt mã nguồn; bootstrap vẫn tạo dữ liệu mẫu.
- Đã tích hợp chính sách trục mô phỏng/DST trong nhánh v2; chưa dùng cờ DST vào đánh giá cảnh báo hoặc UI.
- Đã có đối chiếu đúng cho lịch chuẩn của mẫu tuần 5; chưa có bằng chứng cho ca trùng/trễ/xung đột hoặc benchmark đầy đủ.
- Ngưỡng ≥ 50 kW hoặc = 0 chỉ là baseline, chưa có bằng chứng chất lượng trên nhãn thực.
- Chưa có số đo so sánh framework hoặc đánh giá người dùng UI.

## Nhật ký bàn giao

### 18/10/2026 — Đo tuần 6 và dựng nhánh tuần 7

- Thêm script đo tài nguyên/độ trễ, kiểm thử đơn vị; đo baseline và restart ClickHouse khi producer đang phát. Hai lần đều khớp 1.920/1.920 cửa sổ; lưu p50/p95/p99 và giới hạn vào `research/week06/`.
- Thêm Compose profile RisingWave và SQL nguồn Kafka/materialized view, script đối chiếu với oracle ngoại tuyến. Lần chạy 1.960 bản tin đạt 1.920/1.920 cửa sổ; ghi khác biệt ngữ nghĩa ở `research/week07/`.
- Chạy hai nhánh lần lượt để tiết kiệm RAM; không push GitHub. Không gọi một lượt thử là kết luận hiệu năng. Bước kế tiếp: tuần 8 và các ca trùng/trễ end-to-end.


### 30/09/2026 — Thiết kế và bộ thử tuần 4

- Đọc lộ trình, bối cảnh, kiểm tra mã producer/SQL và manifest tuần 3; xác minh lại mô tả UCI và tài liệu watermark Flink chính thức. Quyết định kỹ thuật đã ghi trong hợp đồng, không chờ góp ý giữa kỳ.
- Thêm `scripts/plan_replay_week04.py`, 14 test mới và thư mục `research/week04/` (hợp đồng, protocol, cấu hình, báo cáo, verification). Giữ các thay đổi tuần trước trong working tree.
- Chạy `python scripts/plan_replay_week04.py` hai lần: kiểm đủ 347.520 dòng; checksum verification giống nhau `e388d4288d2d17100a92feadaa5dbac7023304681a73b480f1a9ef9359bab089`. Bảy lịch phát nhỏ và kết quả tham chiếu nằm trong artifacts bị gitignore.
- Chạy test riêng tuần 4 (14 đạt), sau đó `powershell -ExecutionPolicy Bypass -File scripts/run_tests.ps1`: 28 test dữ liệu/producer + 4 contract test đạt; Docker Compose config hợp lệ. Log: `artifacts/week04/local-tests.log`. Python 3.10.0.
- Kết quả chỉ thuộc mô hình ngoại tuyến; không có phép đo streaming mới. Mã v1 sửa timestamp khi tạo trễ, đường valid thứ hai, TTL, parse lỗi, xung đột và cách đi qua đuôi là các điểm phải rà soát khi tích hợp tuần 5.
- Cập nhật README/PROJECT_CONTEXT/PROGRESS. Không sửa `.env`, Compose, producer v1 hoặc UCI gốc; không khởi động Docker, không push GitHub. Bước tiếp theo: tuần 5.

### 20/09/2026 — Dữ liệu tuần 3

- Đọc lại đề cương/tài liệu tuần 2, kiểm kê ZIP/TXT/subset và xác minh thông tin nguồn UCI chính thức. Không tải lại do có đủ bản gốc.
- Viết `scripts/audit_uci_week03.py`, `scripts/verify_uci_week03.py`, 6 unit test mới và kế hoạch chọn mẫu trước khi chạy. Không thay producer cũ.
- Chạy audit hai lần với cùng kế hoạch; subset có cùng SHA-256 `8e9004632cadbb16e68de18eb2e357cd65e81e491ea1a210c5d1674c3dbadbe2`. Đối chiếu độc lập 347.520 khóa/giá trị nguồn: không sai lệch, thiếu/thừa hoặc trùng.
- Lệnh: `python scripts/audit_uci_week03.py`; `python scripts/verify_uci_week03.py`; `python -m unittest discover -s producer/tests -v`; `git diff --check`. Python thực dùng runtime có sẵn 3.12.14, chi tiết đường dẫn trong báo cáo tuần 3.
- Ghi sự khác biệt DST giữa mô tả và dữ liệu, không nhận công tơ UCI là nhà trọ thật; chưa chốt ánh xạ timestamp UTC/đầu-cuối khoảng.
- Cập nhật README, PROJECT_CONTEXT, PROGRESS, báo cáo và JSON bằng chứng. Giữ nguyên dữ liệu gốc và tập bảy ngày; CSV lớn ở thư mục `artifacts/` bị gitignore.
- Hoàn thành sản phẩm tuần 3; bước tiếp theo là hợp đồng dữ liệu tuần 4. Không chạy Docker, không sửa `.env`/Compose, không commit/push, không mở rộng sang UI/RisingWave.

### 13/09/2026 — Khảo sát tuần 2

- Đọc tài liệu dự án, SQL Flink/ClickHouse, Dockerfile, Compose và mã producer để đối chiếu bản nền.
- Khảo sát 10 nguồn chính thức/bài nghiên cứu qua web, ghi URL, phần đọc, giới hạn và suy luận áp dụng; không sao chép kết quả thực nghiệm của nguồn thành kết quả dự án.
- Thêm 3 tài liệu tại `research/week02/`; cập nhật README, PROJECT_CONTEXT và PROGRESS.
- Kiểm tra đường dẫn tài liệu, số nguồn, liên kết nội bộ, bảng Markdown và whitespace. Không chạy unit test/E2E vì không sửa mã; không commit/push trong đợt này.
- Kết quả: sản phẩm khảo sát tuần 2 hoàn thành. Bước kế tiếp là chuẩn bị dữ liệu tuần 3.

### 13/09/2026 — Xác nhận quy trình tự thực hiện

- Sinh viên xác nhận không có góp ý của giảng viên trong giai đoạn tự triển khai.
- Bỏ các bước chờ giảng viên duyệt khỏi tài liệu làm việc; tiếp tục theo đề cương, tự kiểm tra bằng tiêu chí và bằng chứng.
- Giữ nguyên các định hướng ban đầu và phạm vi đã chốt. Chỉ cập nhật tài liệu, chưa bắt đầu tuần 3 hoặc push GitHub.

### 10/09/2026 — Chốt bối cảnh và tài liệu

- Cập nhật README để ưu tiên hướng dẫn UCI, phân biệt dữ liệu gốc với fault injection và gắn nhãn kết quả lịch sử.
- Thêm PROJECT_CONTEXT và PROGRESS để lưu quyết định và lộ trình ngoài lịch sử chat.
- Không thay đổi code, `.env`, Compose hoặc dữ liệu. Không commit/push trong yêu cầu này.
- Kiểm tra bàn giao: xem diff và whitespace bằng `git diff --check`, kiểm tra các file được liên kết tồn tại. Không chạy unit test/E2E vì chỉ chỉnh tài liệu.

### Mẫu ghi cho lần làm tiếp

Ghi ngày; yêu cầu/phạm vi; file thay đổi; lệnh và dữ liệu đã dùng; kết quả thực đo và vị trí bằng chứng; lỗi/phần chưa kiểm chứng; quyết định mới; bước tiếp theo. Chỉ đánh dấu hoàn thành khi có bằng chứng tương ứng.
