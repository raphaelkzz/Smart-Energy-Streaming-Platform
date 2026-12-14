# Bối cảnh và quyết định dự án

Cập nhật ngày 14/12/2026. Tài liệu này cùng README và PROGRESS là điểm bắt đầu khi tiếp tục dự án.

Bản bảo vệ mới nhất trên máy nằm trong `outputs/bao-ve-20261214/`. Trình diễn đăng ký qua Mailpit, kiểm tra 96/96 kỳ tại MT_003 ngày 01/06/2014 và so sánh tuần 09–15/06/2014 của MT_002. Xem video cũ về ghi chú cảnh báo trong thư mục ngày 06/12.

## Bản chốt sau tuần 16

Sau bản chốt, ứng dụng có thêm kiểm tra số kỳ đo theo ngày và đăng ký khách hàng bằng email xác nhận. [README](README.md#chạy-ứng-dụng-với-hộp-thư-thử-trên-máy) có hướng dẫn cấu hình SMTP và hộp thư trình diễn. Phần bổ sung được kiểm tra riêng với Mailpit và ClickHouse.

Đã hoàn tất các sản phẩm theo đề cương. Ứng dụng nghiệm thu local; demo MT_003 ngày 01/06/2014. Mã nguồn đóng gói từ trạng thái làm việc đã thử, gồm các thay đổi local. Hồ sơ bảo vệ giữ ở `outputs/bao-ve-20261206/`. Kết quả mới ngày 06/12 là lượt phát 192 số đo, kiểm tra API và UI, kiểm thử cục bộ và tái tính số liệu từ nhật ký tuần 14. Đợt benchmark gốc diễn ra ngày 27/11. [Hướng dẫn demo](research/week15/README.md) và [hồ sơ nghiệm thu](research/week16/README.md).

## Bàn giao cuối tuần 14

Đợt chính thức `w14-20261127a` có 12 lượt chính và 6 lượt làm nóng. Mỗi nhóm gồm ba lượt, tuần 8 vẫn là đợt thử. Dùng kết quả trong `research/week14/` để viết phần thực nghiệm ở tuần 15. Lưu ý thời gian chờ bao gồm cả chốt cửa sổ, truyền, lưu và truy vấn trên một máy. [Bảng số liệu, biểu đồ và giới hạn](research/week14/README.md).

## Tuần 13

Tuần 13 đã nối mô hình tuần 10 với số đo UCI trong ClickHouse. API tính cảnh báo khi mở danh sách theo công tơ và ngày. Trạng thái xác nhận và ghi chú cá nhân lưu trong SQLite. API thông thường dùng bộ sáu tháng. Lượt nghiệm thu dùng view chỉ đọc dành riêng cho lượt phát mới để theo dõi cùng số đo từ Redpanda đến giao diện. Máy chủ chọn lượt phát. [Báo cáo và hướng dẫn chạy](research/week13/README.md).

## Tuần 12 đã hoàn thành

Đã xây `frontend/` React/Vite, đăng nhập/đăng xuất, tổng quan và chi tiết công tơ, bộ lọc ngày, biểu đồ/bảng đọc API tuần 11. API giữ nguyên endpoint/quyền; thêm mount build tĩnh `frontend/dist` tại `/ui/` và redirect `/` khi có build. Build trước khi mở API. Bản phát triển Vite proxy `/auth`, `/meters`, `/summary`; không mở CORS rộng. `node_modules`/`dist` bị Git bỏ qua, có pnpm-lock. Token chỉ ở bộ nhớ trang, refresh phải đăng nhập lại.

Khoảng UI là từ ngày đến **hết** ngày, tối đa 31 ngày, đổi sang `end` không bao gồm của API. Đã sửa submit đọc giá trị hiện tại của ô ngày bằng FormData. Tải đủ tối đa 2.976 dòng/công tơ/tháng trước khi vẽ; <=192 dòng dùng đường kW, dài hơn dùng tổng kWh/ngày. Loại ngày DST khỏi tổng/biểu đồ nhưng giữ số đo có ghi chú. Không chuyển nhãn nguồn thành UTC lịch sử, không đổi dữ liệu UCI/model tuần 10.

Kiểm tra browser/HTTP thật thực hiện **11/11**, trước khi công việc bị ngắt; ảnh và evidence tại `research/week12/`. Khách hàng hai công tơ đúng quyền, quản trị 20; tháng 1 đủ 2.976 số đo, thu hồi quyền/hết phiên/lỗi/thử lại hoạt động, responsive 1.366/390 px. HTTP 12 nhóm đạt, 120 nhóm tổng hợp khớp CSV. **15/11** bổ sung test cho ô ngày native, chạy lại 21 frontend + 52 gốc + 28 producer = 101 test đạt, build và pip check đạt, khóa tuần 10 không đổi; hoàn thiện tài liệu. Phân biệt ngày bằng chứng, không tự gọi đây là một lần chạy E2E mới ngày 15/11.

Xem [báo cáo và lệnh chạy](research/week12/README.md), [nghiệm thu](research/week12/completion.json). Không có tài khoản thật mặc định. `scripts/preview_week12.py` tạo tài khoản QA riêng cho kiểm tra localhost; thư mục phiên bị ngắt `artifacts/week12/ui-check-u7934dt0/` còn giữ vì bước xóa bị chặn, không có phiên chưa hết hạn. API bình thường dùng `artifacts/api/accounts.sqlite3`, không dùng DB QA. Ngày 15/11 cổng 8000 không có listener và Docker engine tắt; chưa push.

Người dùng hỏi về deploy: đã giải thích sản phẩm là web app; **phạm vi nghiệm thu hiện tại local, chưa yêu cầu triển khai Internet ngay**, chưa chọn nhà cung cấp/tên miền/chi phí. Bước bổ sung cần HTTPS, cấu hình kết nối triển khai, bí mật, persistent storage/backup và kiểm tra bảo mật. Không tự xuất bản hoặc tạo dịch vụ trả phí chỉ từ câu hỏi này.

Tuần 12 hoàn tất phần số đo và tổng hợp. Phần cảnh báo được nghiệm thu ở tuần 13 với mô hình đã khóa ở tuần 10. Các mục dưới ghi lại các mốc trước đó.

## Tuần 11 đã thực hiện ngày 07/11/2026

Đã triển khai `api/` bằng FastAPI, tài khoản/phiên/quyền công tơ lưu SQLite tại `artifacts/api/accounts.sqlite3`. Không có mật khẩu mặc định hoặc tự đăng ký. Tạo tài khoản bằng `python -m api.manage create-user`, mật khẩu nhập ẩn và băm Argon2id. Token phiên ngẫu nhiên lưu bản băm, hết hạn 30 phút; đăng xuất/đổi mật khẩu hủy phiên. Quản trị thấy 20 công tơ; khách hàng chỉ thấy danh sách được cấp, mặc định không có quyền. API kiểm tra quyền mỗi lần gọi, kể cả tổng hợp; trả 404 cho công tơ không có quyền hoặc không tồn tại. Chỉ quản trị được cấp/thu hồi quyền.

API dùng tài khoản ClickHouse riêng chỉ được SELECT view `smart_energy.api_week11_windows`, có `SQL SECURITY DEFINER`, lấy `FINAL` của `fl-full-v1`, `kind=window`. Không cho khách hàng chọn run/table/SQL; không cấp quyền đọc bảng gốc hoặc ghi dữ liệu. Cấu hình riêng `artifacts/api/settings.json` và SQLite đã giới hạn ACL cho người dùng Windows hiện tại, SYSTEM, Administrators; bị Git bỏ qua. Không in hoặc đưa thông tin đăng nhập vào báo cáo.

Đã chạy HTTP thật qua Uvicorn → FastAPI → ClickHouse: 12 nhóm kiểm tra đạt; 120 nhóm công tơ/tháng so với UCI khớp hoàn toàn, 192 số đo/6 trang đúng; 78 test cục bộ đạt (22 mới). Nguồn/nhãn/model và khóa tuần 10 không đổi. [Báo cáo và lệnh chạy](research/week11/README.md), [bằng chứng](research/week11/run-20261107/verification.json). API đọc kết quả đã lưu, không chạy lại pipeline và chưa phục vụ cảnh báo Median/MAD.

Giữ giờ nguồn 2014 tách trục mô phỏng 2020; không tự chuyển thành UTC lịch sử. Truy vấn `start` bao gồm/`end` không bao gồm, tối đa 31 ngày, căn 15 phút. Số đo giữ ngày 30/03 và đánh dấu không đủ điều kiện; tổng hợp mặc định loại ngày đó. Giá trị số trả chuỗi thập phân. Dùng `after_ms` và tối đa 1.000 dòng để phân trang.

Đợt nghiệm thu đã dừng API tạm và ClickHouse, giữ volume. Các tài khoản kiểm thử đã xóa cùng thư mục tạm; người dùng tạo tài khoản riêng bằng lệnh trong hướng dẫn. API demo chạy localhost, một worker, giới hạn đăng nhập trong bộ nhớ; chưa triển khai Internet/TLS/SSO/audit quản trị đầy đủ. Không coi hoàn thành tuần 11 là đã bảo mật sản phẩm thương mại.

Giao diện tuần 12 và phần xác nhận cảnh báo tuần 13 dùng cùng origin/proxy đến API.

## Tuần 10 đã thực hiện ngày 07/11/2026

Đã xây Median/MAD ngoại tuyến theo công tơ và giờ nguồn, cố định sau train; không phải học trực tuyến. Fit 206.580 số đo train hợp lệ thành 480 nhóm. Minimum 32 mẫu, fallback về công tơ khi thiếu nhóm giờ, MAD bằng 0 dùng scale công tơ và ngưỡng sàn; thiếu lịch sử vẫn tính trong mẫu số. Trên validation/test hiện tại đủ lịch sử 100%.

Chọn k = 8 từ [2,3,4,5,6,8] bằng validation: ưu tiên recall sự kiện không thấp hơn baseline, sau đó F1 sự kiện và các luật hòa đã chốt. Model/cấu hình/mã và validation được khóa trước lệnh chấm test. **Không sửa mã `scripts/median_mad_week10.py`, model hoặc protocol snapshot rồi tiếp tục dùng lock cũ**, vì kiểm tra sẽ phát hiện hash thay đổi. Các thí nghiệm mới cần phiên bản và protocol riêng, không dò ngưỡng theo test đã xem.

Test có 109/260 điểm chèn được phát hiện (baseline 217/260), cảnh báo ngoài vùng chèn 60 (baseline 29.419), F1 sự kiện 61,54% (baseline 4,41%). Phân biệt giao với nhãn và ghép đúng IoU: baseline giao 51 vùng nhãn nhưng chỉ ghép đúng 30; Median/MAD giao và ghép đúng 36. Điểm recall tải kéo dài rất thấp 27/160, không tuyên bố giả thuyết nghiên cứu được xác nhận toàn diện.

Xem [báo cáo tuần 10](research/week10/README.md), model/lock/kết quả trong `research/week10/run-20261107/`. 56 test cục bộ đạt; tái lập model/validation/test và đối chiếu baseline tuần 9 thành công. Nguồn/nhãn tuần 9 không đổi. Chưa chạy alert trên Flink/RisingWave hay API/UI, không bật Docker trong đợt này. Chưa push GitHub.

Điểm tiếp tục khi kết thúc tuần 10 là API tuần 11; phần đó nay đã hoàn thành như mục đầu. Không dùng điểm tiếp tục cũ để lặp lại tuần 10 hoặc điều chỉnh ngưỡng theo test.

## Quyết định và điểm tiếp tục ngày 06/11/2026

Theo yêu cầu bổ sung tuần 5–7 và làm tuần 8–9, đã thêm nhánh `research` riêng, có kiểm thử trùng/trễ/lỗi, phục hồi, pilot lặp và bộ nhãn bất thường. Xem [nghiệm thu mới nhất](research/RECHECK_20261106.md), [bằng chứng](research/completion_20261106.json) và [lệnh chạy](research/README.md). Phần trăm được tính từ năm mục nghiệm thu từng tuần đã chốt trước lần chạy; 100% không có nghĩa toàn bộ đồ án xong hoặc cảnh báo chính xác 100%.

Giữ nguyên nguồn UCI, các split và dữ liệu demo/SQL cũ. Nhánh nghiên cứu mới dùng Flink DataStream `KeyedProcessFunction` và RisingWave SQL, cùng mốc chốt **logic theo offset**, không dùng timer watermark native. Lựa chọn này để kiểm ngữ nghĩa trên cùng lịch phát; không trình bày nó thành đánh giá watermark mặc định của framework. Một số đo logic/công tơ/15 phút, một partition, ID/thời gian do bộ chuẩn hóa UCI tạo. Không nghiệm thu ID thay tùy ý cho cùng khoảng, đổi thời gian dưới cùng ID hoặc bytes ngoài UTF-8.

Kafka sink Flink at-least-once; ClickHouse `FINAL` loại trùng kết quả logic. Checkpoint phục hồi TaskManager không tự chứng minh exactly-once vật lý toàn hệ thống. RisingWave gắn volume riêng và cấu hình compactor 1.024 MiB để chạy dưới trần 6 GiB. Hai nhánh chạy lần lượt để giảm RAM; không tự shutdown toàn bộ WSL khi có ứng dụng khác.

Tuần 8 là pilot, không phải benchmark chính thức tuần 14. Desktop có tác vụ nền và giữ state/cache giữa các lượt; ghi các hạn chế đó, không tuyên bố framework luôn tốt hơn. Tuần 9 chỉ chèn nhãn trên bản sao validation/test, giữ nguyên train/ngày DST. Baseline ≥50 kW hoặc 0 cho nhiều cảnh báo ngoài vùng chèn; không chỉnh ngưỡng sau khi xem test để làm đẹp kết quả.

Tại thời điểm kết thúc 06/11, bước tiếp theo là tuần 10; phần này nay đã thực hiện như mục 07/11 ở trên. API/UI/đăng nhập/phân quyền còn ở tuần 11–13. Chưa push thay đổi đợt 06/11. Các mục bên dưới là lịch sử quyết định/bàn giao; ưu tiên mục hiện tại khi có khác biệt trạng thái.

## Kết quả tuần 6–7 và điểm tiếp tục hiện tại

Tuần 6 đã đo nhánh Flink–ClickHouse trên 1.920 cửa sổ UCI: lượt bình thường và lượt khởi động lại ClickHouse giữa lúc phát đều khớp tham chiếu; độ trễ p95 lần lượt 7.440 và 49.691 ms. Tuần 7 đã chạy nhánh thử Redpanda → RisingWave v2.8.2 trên cùng 1.920 cửa sổ, cũng khớp tham chiếu. Xem [báo cáo tuần 6](research/week06/README.md), [báo cáo tuần 7](research/week07/README.md) và [tiến độ](PROGRESS.md). Hai phép đo chưa cùng điểm kết thúc độ trễ; chưa kết luận kiến trúc nào nhanh/nhẹ hơn.

Tiếp theo là tuần 8: chốt giao thức benchmark và chạy lặp; song song còn phải hoàn thiện ca trùng/trễ/xung đột end-to-end. Không dùng kết quả lịch chuẩn để khẳng định khả năng chịu lỗi toàn pipeline hay hành vi nhiều partition. UI và đánh giá cảnh báo chưa bắt đầu.

## Kết quả tuần 5 và điểm tiếp tục hiện tại

Nhánh `v2` riêng đã nối tập UCI tuần 3 vào Redpanda → Flink → ClickHouse. Lịch phát lấy 347.520 số đo thật, giữ nhãn giờ nguồn và trục thời gian mô phỏng tách biệt, thêm 40 bản tin đuôi để đóng cửa sổ. Mẫu 160 số đo và toàn tập đã chạy end-to-end, khớp lần lượt 160/160 và 347.520/347.520 cửa sổ với phép tính độc lập; xem [báo cáo tuần 5](research/week05/README.md). Bản demo `v1`, `.env` và dữ liệu gốc không đổi.

Điểm chưa hoàn thiện sau tuần 5: nhánh v2 mới chạy lịch chuẩn append-only, **chưa** loại trùng hoặc xử lý đầy đủ các ca trễ/xung đột/lỗi trên Flink thật. Không suy rộng bằng chứng lần chạy chuẩn thành các kịch bản tuần 4. Trạng thái mới hơn của tuần 6–7 được ghi ở mục đầu tài liệu.

## Kết quả tuần 4 và điểm tiếp tục hiện tại

Đã hoàn thành [báo cáo tuần 4](research/week04/README.md), [hợp đồng v2](research/week04/DATA_CONTRACT.md), [protocol phát lại](research/week04/REPLAY_PROTOCOL.md) và cấu hình `research/week04/replay_plan.json`. Công cụ `scripts/plan_replay_week04.py` kiểm đủ 347.520 dòng, tạo bảy fixture nhỏ từ 160 số đo đầu và tính kết quả tham chiếu. Chạy hai lần có cùng checksum; 32 test cục bộ đạt, gồm 14 test mới. Đây là kiểm tra ngoại tuyến, chưa tích hợp Docker.

Quyết định đã khóa: giữ nguyên nhãn giờ UCI; `event_time_ms` v2 là đầu khoảng **mô phỏng** từ mốc 2020-01-01 UTC, không khẳng định UTC lịch sử hoặc nhãn nguồn là đầu/cuối khoảng. Giữ toàn bộ số đo DST để kiểm tra pipeline, loại 1.920 dòng ngày 30/03/2014 khỏi đánh giá tiêu thụ/học ngưỡng/chèn nhãn, không chia lại train/validation/test. ID theo checksum dataset + công tơ + nhãn nguồn + schema; công suất chuẩn hóa giữ chuỗi thập phân. Không dùng ngày trong tuần của trục mô phỏng làm đặc trưng sinh hoạt.

Replay thiết kế giữ nguyên event_time khi trì hoãn gửi. Bản hợp lệ đầu giữ giá trị; bản sao giống nhau bị bỏ, xung đột được ghi riêng. Bản đến sau đóng cửa sổ được ghi riêng, không cập nhật kết quả đã chốt. Oracle một partition dùng watermark từng sự kiện, chưa đại diện lịch thực thi Flink. Thiết kế hai nhóm đuôi phải đi qua mọi nguồn phát watermark; chỉ loại khỏi miền đánh giá/cảnh báo ở vị trí phù hợp. Khi tích hợp cần quan sát watermark thật, không chỉ chờ một số giây.

Ghi chú lịch sử: tại cuối tuần 4, bước tiếp theo là tích hợp v2. Phần lịch phát chuẩn, `run_id` và đối chiếu mẫu đã được làm ở tuần 5 như mục đầu tài liệu; các ca trùng/trễ/xung đột vẫn chưa triển khai end-to-end. Không đưa CSV tuần 3 trực tiếp vào producer v1. Ở cuối tuần 4 chưa có benchmark, RisingWave, UI hoặc kiểm thử phục hồi; xem mục đầu cho trạng thái mới.

## Kết quả dữ liệu tuần 3 và điểm tiếp tục

Đã hoàn thành [báo cáo tuần 3](research/week03/README.md), từ điển, checksum và tập nghiên cứu ngoại tuyến. Dùng lại UCI gốc hiện có, kiểm tra 140.256 mốc × 370 công tơ; tạo 347.520 số đo cho MT_002…MT_021 trong `[2014-01-01, 2014-07-01)` theo nhãn địa phương. Chọn theo ID tăng dần trong các công tơ đủ điều kiện **chỉ trên train**, không dùng validation/test; kế hoạch và thống kê được lưu trong `research/week03/`.

CSV mới tại `artifacts/week03/uci_2014_h1_20meters.csv` giữ nguyên độ chính xác số đo, có `source_local_time`, `split` và `source_day_quality`. Không tương thích trực tiếp producer v1; tuần 5 đã thêm công cụ chuyển sang lịch phát v2. Ở thời điểm kết thúc tuần 3 chưa đổi `.env`/Compose và chưa chạy Docker/E2E/benchmark; xem mục tuần 5 cho trạng thái mới.

Ngày 30/03/2014 có 1.920 số đo được gắn cờ DST và giữ nguyên. Quan sát đoạn 01:00–01:45 không bằng 0 ở tất cả công tơ như mô tả nguồn; không tự sửa dữ liệu. Loại cả ngày DST khỏi thống kê **chọn mẫu**, chưa coi đó là chính sách benchmark cuối cùng. Không chuyển nhãn nguồn thành UTC trong tuần 3. Công suất tập mới tới khoảng 575,08 kW: không tự nhận đây là dữ liệu nhà trọ, không coi ngưỡng 50 kW đã phù hợp.

Các mục thời gian/schema, DST, chia thời gian và replay đã được chốt ở tuần 4; tích hợp lịch phát chuẩn thực hiện ở tuần 5. Không dùng chất lượng test hoặc kết quả cảnh báo tương lai để thay danh sách công tơ đã chọn.

## Kết quả khảo sát tuần 2

Đã có [báo cáo tuần 2](research/week02/README.md), [10 nguồn khảo sát](research/week02/LITERATURE_REVIEW.md) và [thiết kế đánh giá sơ bộ](research/week02/FRAMEWORK_AND_EVALUATION.md). Tại thời điểm cuối tuần 2 chưa cài RisingWave hoặc có số đo benchmark; xem mục đầu cho trạng thái mới.

Khảo sát giữ phạm vi hai kiến trúc và hai baseline đã chốt. Phép so sánh chính cần dùng cửa sổ đã chốt; checkpoint Flink không tự chứng minh exactly-once xuyên toàn pipeline. Khi thiết kế kịch bản gửi trễ, giữ nguyên timestamp gốc và trì hoãn lúc phát thay vì chỉ sửa event_time.

Bản thử Median/MAD đầu tiên dùng thống kê train cố định khi test; thích nghi theo công tơ/khung giờ, chưa gọi là học trực tuyến. Tham số, fallback và luật ghép nhãn là đề xuất chưa khóa, cần thử khả thi theo lịch và ghi quyết định trước khi dùng tập test; không tự thay phạm vi đề cương.

## Cách làm việc đã xác nhận ngày 13/09/2026

Sinh viên tự thực hiện tiểu luận trong suốt học kỳ; giảng viên không góp ý trong giai đoạn tự triển khai. Các yêu cầu định hướng ban đầu vẫn được giữ, nhưng không có bước chờ giảng viên duyệt để chuyển tuần hoặc chốt thiết kế kỹ thuật.

Tiếp tục theo đề cương và yêu cầu của sinh viên, tự rà soát tài liệu, kiểm thử và đánh giá bằng bằng chứng. Chỉ đánh dấu công việc hoàn thành khi đạt tiêu chí tương ứng. Quyết định kỹ thuật trong phạm vi được ghi vào tài liệu; thay đổi lớn về phạm vi, chi phí hoặc hành động ảnh hưởng dữ liệu cần thống nhất với sinh viên, không tự mở rộng. Không tự chạy các tuần tiếp theo khi người dùng chỉ yêu cầu cập nhật bối cảnh.

## Thông tin và mục tiêu đã chốt

- Sinh viên: Trần Võ Anh Khoa, MSSV 22133031, ngành Kỹ thuật dữ liệu; thực hiện cá nhân.
- Tên đề tài: **Xây dựng và đánh giá nền tảng xử lý dữ liệu điện năng gần thời gian thực phục vụ giám sát và phát hiện tiêu thụ bất thường**.
- Thời lượng đề cương: 16 tuần. Chưa chốt ngày bắt đầu và giảng viên hướng dẫn; chỉ điền khi có thông tin được xác nhận.
- Repository: https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform
- Yêu cầu giảng viên được ghi nhận: khảo sát framework mới, bài toán đời sống, nghiên cứu có đánh giá và UI trực quan cho khách hàng.

## Bài toán đời sống

Khách hàng mục tiêu là người quản lý nhà trọ hoặc tòa nhà nhỏ. Hệ thống hỗ trợ xem điện năng từng công tơ, tìm khoảng tiêu thụ tăng bất thường, theo dõi chất lượng dữ liệu và ghi nhận việc kiểm tra cảnh báo.

Dữ liệu UCI là dữ liệu lịch sử được phát lại thành luồng. Tên phòng/tòa nhà gán cho demo không phải thông tin cơ sở đã triển khai thực tế. Chỉ kết luận “tiêu thụ bất thường cần kiểm tra”, không kết luận rò điện, trộm điện hoặc hỏng thiết bị từ số đo tổng.

## Trạng thái kiến trúc

| Thành phần | Hiện tại | Phần dự kiến |
|---|---|---|
| Nguồn dữ liệu | Pipeline dùng UCI subset 7 ngày/CSV mẫu; có tập nghiên cứu 6 tháng × 20 công tơ, hợp đồng v2 và bộ thử ngoại tuyến | Tích hợp hợp đồng và tập nghiên cứu vào replay |
| Xử lý | Redpanda → Flink → ClickHouse; đã có nhánh thử Redpanda → RisingWave gộp 15 phút trên lịch chuẩn | Hoàn thiện đối chiếu ngữ nghĩa và benchmark có kiểm soát |
| Cảnh báo | Cực đại cửa sổ ≥ 50 kW hoặc cực tiểu = 0 | Median/MAD theo công tơ và khung giờ, đánh giá với baseline |
| Hiển thị | Grafana dashboard kỹ thuật | FastAPI + React cho người quản lý |
| Triển khai | Docker Compose single-node | Vẫn single-node trong phạm vi tiểu luận |

Không thay toàn bộ pipeline bằng RisingWave ngay. Tuần 7 đã kiểm đúng 1.920 cửa sổ trên cùng dữ liệu tham chiếu với tuần 6, nhưng nhánh RisingWave chưa tái hiện DLQ/khử trùng/sink và chưa có phép đo độ trễ cùng định nghĩa. So sánh hai kiến trúc trên cùng tác vụ, dữ liệu và ngân sách tài nguyên; ghi rõ khác biệt ngữ nghĩa. Không tuyên bố framework mới tốt hơn trước thực nghiệm lặp lại.

River/Half-Space Trees từng là phương án được đề xuất trong trao đổi. **Bản đề cương 16 tuần hiện tại chỉ bắt buộc ngưỡng cố định và Median/MAD**. Chỉ bổ sung phương pháp thứ ba khi thống nhất mở rộng phạm vi; không tự coi là phần đã làm hoặc yêu cầu nghiệm thu hiện tại.

## UI dự kiến

- Tổng quan: điện năng ngày, mức tăng giảm, tình trạng công tơ và cảnh báo chưa xử lý.
- Chi tiết công tơ: biểu đồ và bộ lọc thời gian, đơn vị đo, thời điểm cập nhật.
- Cảnh báo: thời điểm, lý do, xác nhận đã kiểm tra và ghi chú.
- Đăng nhập và kiểm tra quyền truy cập công tơ tại API bằng tài khoản minh họa.

Chưa có API/UI khách hàng trong repository. Không gọi Grafana là UI nghiệp vụ đã hoàn thiện.

## Thiết kế nghiên cứu đã thống nhất trong đề cương

1. So sánh RisingWave với kiến trúc Flink–ClickHouse về độ đúng, độ trễ, thông lượng, CPU/RAM và phục hồi. Đây là so sánh kiến trúc, không cô lập tác động của riêng framework.
2. So sánh ngưỡng cố định và Median/MAD về chất lượng cảnh báo. Chia thời gian 60% xây dựng thống kê, 20% hiệu chỉnh, 20% kiểm tra; không dùng dữ liệu tương lai hoặc tập test để chọn ngưỡng.
3. Chèn bất thường có kiểm soát trên nền UCI: tăng đột biến, tăng kéo dài, khung giờ khác thường. Giữ seed, nhãn, vị trí và cường độ; dữ liệu nguồn thật được giữ nguyên riêng biệt.
4. UCI không cung cấp nhãn sự cố đã xác minh. Kết quả trên bất thường mô phỏng không chứng minh hiệu quả tại nhà trọ thực; không gán mọi cảnh báo trên dữ liệu chưa có nhãn thành false positive.
5. Chốt quy tắc gộp cảnh báo thành sự kiện, ghép nhãn, warmup, số mẫu tối thiểu và MAD bằng 0 trước khi test. Đo Precision/Recall/F1, cảnh báo sai theo công tơ/ngày trong kịch bản được gán nhãn, và thời gian phát hiện.
6. Đối chiếu tổng hợp với tham chiếu ngoại tuyến cùng quy tắc trùng/trễ. Đo p50/p95/p99 từ thời điểm phát/nhận được định nghĩa rõ đến lúc truy vấn được; không lấy timestamp lịch sử UCI làm mốc tính độ trễ xử lý. Đo độ trễ UI riêng.
7. Dự kiến tải 100/500/1.000 sự kiện mỗi giây khi máy đáp ứng, ít nhất 3 lần mỗi cấu hình sau warmup. Chạy từng nhánh để hạn chế RAM; ghi tải thực đạt, cấu hình máy và thất bại. Đây là thiết kế thí nghiệm, không phải cam kết hiệu năng.

## Những điểm phải giữ đúng về dữ liệu

- Công suất gốc là kW theo khoảng 15 phút; điện năng tương ứng là kW chia 4. Không nhầm công suất với chỉ số công tơ tích lũy.
- Nguồn UCI có quy ước giờ Bồ Đào Nha và đổi giờ mùa hè. Producer v1 vẫn diễn giải timestamp không timezone theo UTC; đây là hạn chế của bản nền. Hợp đồng v2 đã tách giờ nguồn với giờ mô phỏng, phải tích hợp trước khi dùng tập nghiên cứu mới.
- Script subset cũ `producer/prepare_uci_subset.py` chọn phần cuối dữ liệu và lọc dựa trên cả khoảng được chọn. Nghiên cứu tuần 3 dùng công cụ riêng `scripts/audit_uci_week03.py`, chỉ lọc trên train; không thay script cũ hoặc tái sử dụng cách lọc cũ cho đánh giá nghiên cứu.
- Không xem giá trị 0 là lỗi một cách tự động; có thể liên quan thời gian công tơ chưa hoạt động hoặc quy ước nguồn.
- Dữ liệu đo mỗi 15 phút không thể cho biết biến động giữa hai lần đo. “Gần thời gian thực” nói về xử lý sau khi dữ liệu đến.
- `.env.example` và Compose vẫn mặc định CSV mẫu; đọc hướng dẫn UCI trong README và kiểm tra cấu hình trước chạy.

## Tài liệu ngoài mã nguồn

Các file hiện được giữ tại `E:\bao_cao_tieu_luan`, không đưa Word/PDF vào Git:

- `De_cuong_TLCN_Tran_Vo_Anh_Khoa_Smart_Energy.docx`: đề cương 16 tuần, bản 10/09/2026.
- `Bao_cao_tong_quan_du_an_Smart_Energy_Streaming.docx`.
- `Bao_cao_kiem_thu_end_to_end_Smart_Energy.docx`.
- `Khoi_phuc_trao_doi_Framework_va_bai_toan_doi_song.md`: trích nguyên văn trao đổi cũ; có phương án mở rộng chưa được chọn hết vào đề cương.

Đường dẫn trên chỉ có trên máy hiện tại. Không đổi kết quả dự kiến thành kết quả thực tế khi cập nhật báo cáo. Nếu yêu cầu mới khác đề cương, ghi quyết định thay đổi và ngày chốt vào tài liệu này.

## Nguyên tắc tiếp tục

Tài liệu, báo cáo và nội dung trình bày chỉ tập trung vào dự án Smart Energy của sinh viên. Không nhắc, dẫn liên kết hoặc so sánh với bài làm của nhóm sinh viên khác. Vẫn trích dẫn nguồn dữ liệu và tài liệu kỹ thuật chính thức khi cần.

Khi viết báo cáo tiến độ trong Excel, dùng tiếng Việt tự nhiên, câu ngắn và dễ đọc cho giảng viên. Nêu việc đã làm, kết quả và vướng mắc bằng lời thông thường; chỉ dùng thuật ngữ kỹ thuật khi cần và giải thích ngay trong ngữ cảnh. Không đưa các câu mơ hồ như “UCI không có nhãn sự cố điện thực đã xác minh” khi có thể viết rõ: “Dữ liệu UCI có số đo điện nhưng không cho biết thời điểm nào đã được xác nhận là bất thường hoặc là sự cố.” Phân biệt điều đã đo được, điều còn dự kiến và giới hạn của kết luận.

Giữ các thay đổi đang có của người làm; chỉ triển khai phần được yêu cầu. Không tự chạy tải lớn, xóa volume, tắt toàn bộ WSL hoặc push GitHub khi chỉ được yêu cầu cập nhật tài liệu. Không lưu mật khẩu thật trong tài liệu. Sau mỗi đợt làm việc, cập nhật PROGRESS với lệnh đã chạy, bằng chứng, phần chưa kiểm chứng và bước tiếp theo.
