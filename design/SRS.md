# Đặc tả yêu cầu phần mềm Smart Energy

Phiên bản 1.0 · Phạm vi ứng dụng giám sát điện năng và cảnh báo · [Sơ đồ thiết kế](diagrams.md) · [Triển khai](deployment.md)

## 1. Mục đích và phạm vi

Người quản lý nhà trọ cần biết lượng điện thay đổi do mức sử dụng hay do thiếu số đo. Hệ thống cho phép kiểm tra từng công tơ, xác định khung giờ đóng góp nhiều nhất vào biến động và lưu nhận xét về các cảnh báo. Cảnh báo gợi ý thời điểm cần kiểm tra. Việc xác định mất điện hoặc hỏng thiết bị cần bằng chứng vận hành riêng.

Bộ dữ liệu [UCI ElectricityLoadDiagrams20112014](https://doi.org/10.24432/C58C86) được lấy mẫu cho 20 công tơ MT_002 đến MT_021 từ tháng 1 đến tháng 6/2014. Hệ thống sử dụng 347.520 số đo cách nhau 15 phút. Dữ liệu lịch sử được phát lại trong thí nghiệm. Kết nối công tơ đang vận hành, tính hóa đơn, thanh toán và điều khiển thiết bị nằm ngoài phạm vi.

## 2. Tác nhân và môi trường

| Tác nhân | Quyền và mục tiêu |
|---|---|
| Khách hàng | Xác nhận email, đăng nhập, đọc công tơ được cấp và ghi chú riêng. |
| Quản trị viên | Quản lý khách hàng, cấp hoặc thu hồi quyền xem công tơ trên trang quản trị và chuyển sang theo dõi toàn bộ danh mục. |
| Người vận hành | Nạp dữ liệu, cấu hình thư, chạy đối chiếu và kiểm tra triển khai. |

Bản đầy đủ dùng Redpanda, Flink, ClickHouse và SQLite. RisingWave phục vụ đối chiếu. Render Free chạy React và FastAPI, đọc bản sao UCI chỉ đọc tạo khi đóng gói. Cả hai môi trường có trang quản trị và trang khách hàng riêng. Đăng ký bằng email chỉ có ở bản cục bộ.

## 3. Yêu cầu chức năng và nghiệm thu

| Mã | Hành vi yêu cầu | Tiêu chí chấp nhận |
|---|---|---|
| FR01 | Đăng ký và xác nhận email | Liên kết dùng một lần trong 30 phút. Mật khẩu dài 12–128 ký tự. Tài khoản mới chưa có công tơ. |
| FR02 | Quản lý phiên | Đăng nhập hợp lệ cấp Bearer token trong 1.800 giây. Sau đăng xuất, dùng lại token nhận 401. |
| FR03 | Giới hạn quyền theo công tơ | Khách hàng không thể cấp quyền. Công tơ ngoài phạm vi trả 404. Thu hồi có hiệu lực ở lần gọi tiếp theo. |
| FR04 | Tra cứu số đo và tổng hợp | Chọn tối đa 31 ngày. Trả tổng kWh, đỉnh kW, số kỳ, biểu đồ và bảng. Đọc tiếp bằng con trỏ, tối đa 1.000 kỳ mỗi trang. |
| FR05 | Kiểm tra độ đầy đủ | Phân biệt kỳ bằng 0, kỳ đang chờ và kỳ bị thiếu sau mốc chốt. MT_003 ngày 01/06 có 96 kỳ dù 8 kỳ bằng 0. |
| FR06 | So sánh tuần | Chỉ so sánh hai tuần đủ 672 kỳ mỗi tuần. MT_002 tuần 09–15/06 tăng 7,76%. Trả chênh lệch theo 6 khung giờ. |
| FR07 | Xem cảnh báo | Dùng Median/MAD theo công tơ và giờ. Nêu rõ lý do bằng 0 hoặc vượt ngưỡng. Bỏ qua ngày đổi giờ. |
| FR08 | Xác nhận và ghi chú | Tối đa 500 ký tự. Hai người xem cùng kỳ không thấy ghi chú của nhau. Sửa bản cũ với nội dung khác trả 409. |
| FR09 | Phát lại và đối chiếu | Loại trùng, ghi nhận bản tin lỗi và đối chiếu kết quả từng kỳ với CSV. Kiểm tra 347.520 kỳ và 120 tổng theo tháng. |
| FR10 | Đăng nhập trên Render | Neon PostgreSQL giữ tài khoản, quyền, ghi chú và phiên qua lần khởi động lại. Cookie HttpOnly có phiên mặc định 30 phút, tùy chọn 7 ngày. Hết hạn yêu cầu đăng nhập lại và giữ nguyên tài khoản. |
| FR11 | Quản lý khách hàng | Chỉ quản trị viên được tra cứu theo tên, email hoặc mã công tơ, tạo khách hàng, khóa hay mở khóa. Khóa hủy các phiên hiện tại. Mở khóa giữ nguyên quyền và yêu cầu đăng nhập lại. |
| FR12 | Cập nhật nhiều quyền | Hiển thị công tơ đã cấp, cho phép hoàn tác trước khi lưu và xác nhận khi thu hồi. Trạng thái cùng quyền được lưu trong một giao dịch. Từ chối ghi đè khi quyền hoặc trạng thái đã đổi. |
| FR13 | So sánh theo tháng | Chỉ cho đọc sáu tháng của công tơ đã được cấp. Bỏ ngày đổi giờ khi tính tổng và không tính tỷ lệ khi mẫu số bằng 0. |
| FR14 | Kiểm soát Lakehouse | Chỉ quản trị viên được đọc thống kê và phiên bản bảng. Chỉ xuất Gold sau khi so sánh đủ 347.520 kỳ với Flink và đọc lại thành công từ ClickHouse. |
| FR15 | Kiểm tra trước khi xuất | Tách dòng lỗi kèm số dòng và nguyên nhân. Dừng khi sai hàm băm hoặc quy tắc chất lượng. Giữ bản công bố trước. |
| FR16 | Truy xuất và kiểm chứng | Cho phép quản trị viên chọn mô hình dbt, xem đầu vào và SHA-256. Đối chiếu 120 dòng tổng hợp trước khi ghi bảng tháng. |
| FR17 | Trung tâm cảnh báo trong ứng dụng | GET /alerts xác định phạm vi từ phiên đăng nhập. Quản trị viên xem toàn bộ, khách hàng chỉ xem công tơ được cấp. Đếm từng kỳ 15 phút chưa xác nhận theo tài khoản. Cập nhật khi mở, khi quay lại trang và mỗi phút khi trang hiển thị. Thu hồi quyền có hiệu lực từ lần truy vấn tiếp theo. |
| FR17 | Giám sát | Hiển thị kết quả năm tác vụ, số đo đạt, số dòng lỗi và RAM đỉnh. Giới hạn Grafana và Prometheus ở máy cục bộ. |

## 4. Quy tắc dữ liệu

- BR01. Giữ nhãn thời gian gốc. Truy vấn bắt đầu tại start và kết thúc ngay trước end. Hai mốc phải khớp lưới 15 phút và không gắn múi giờ.
- BR02. Điện năng từng kỳ bằng công suất trung bình chia 4. Ví dụ 4 kW trong 15 phút tương ứng 1 kWh. Cộng trước khi làm tròn để hiển thị.
- BR03. Ngày 30/03/2014 có thay đổi giờ. Mặc định loại ngày này khỏi tổng. Nếu một trong hai tuần chứa ngày đó, trả dst. Nếu thiếu kỳ, trả incomplete. Nếu tuần trước bằng 0, không tính tỷ lệ phần trăm.
- BR04. Một ghi chú thuộc về bộ khóa gồm người dùng, lượt dữ liệu, phiên bản mô hình, công tơ và thời điểm. Gửi lại cùng nội dung không tạo phiên bản mới.
- BR05. Mỗi công tơ có tối đa một số đo cho một kỳ trên bản công khai. Tệp CSV sai SHA-256, sai số dòng hoặc trùng khóa phải làm bước đóng gói thất bại.

## 5. Giao diện tích hợp

| Nhóm | Đường dẫn | Kết quả |
|---|---|---|
| Xác nhận | POST /auth/register và /auth/confirm | 202 khi tiếp nhận, 204 khi tạo xong, 400 khi mã hết hạn, 503 nếu gửi thư lỗi. |
| Phiên | POST /auth/login, POST /auth/browser, GET /auth/session, GET /auth/me, POST /auth/logout | Bearer cho API. Giao diện Render dùng cookie và mã đối chiếu phiên, kiểm tra lại quyền ở máy chủ. |
| Quyền | PUT hoặc DELETE /admin/users/{username}/meters/{meter_id} | 204 khi thay đổi thành công, 403 nếu thiếu quyền quản trị. |
| Khách hàng | GET hoặc POST /admin/users | Danh sách tài khoản khách hàng và công tơ hoặc tạo tài khoản khách hàng mới. Không cho phép tạo quản trị viên qua API. |
| Trạng thái và quyền | PUT /admin/users/{username}/access | 204 nếu lưu thành công, 409 khi dữ liệu đã thay đổi, 422 nếu danh sách công tơ sai. |
| Dữ liệu | GET /meters, /summary và /meters/{id}/readings | Danh mục, số liệu tổng hợp và trang số đo. |
| Phân tích | GET /meters/{id}/coverage, /weekly-comparison và /alerts dưới cùng tiền tố | Trạng thái kỳ, biến động và danh sách cảnh báo. |
| Ghi chú | PUT /meters/{id}/alerts/{stamp}/review | Gửi note và version. Trả thời điểm xác nhận và phiên bản hiện hành. |

Lược đồ JSON chi tiết có tại /docs và /openapi.json của ứng dụng. Khi yêu cầu không hợp lệ, API trả 422 và không lặp lại mật khẩu trong nội dung lỗi.

## 6. Yêu cầu phi chức năng

| Mã | Yêu cầu | Cách kiểm chứng |
|---|---|---|
| NFR01 | Bảo mật và riêng tư | Lưu mật khẩu dưới dạng băm, lưu mã băm token và đặt no-store. Kiểm tra truy cập chéo, thu hồi phiên và giới hạn 10 lần đăng nhập mỗi phút theo địa chỉ máy khách. |
| NFR02 | Tính chính xác | Đối chiếu số kỳ, tổng theo tháng và kết quả so sánh tuần bằng phép tính độc lập trên CSV. Không suy diễn kỳ bị thiếu thành 0 kW. |
| NFR03 | Khả năng tái lập | Kiểm tra SHA-256 của dữ liệu, mô hình, mã dự đoán và cấu hình. Ghi lại mức tải, số lần đo và độ trễ p95 cho từng nhánh thử nghiệm. |
| NFR04 | Khả năng triển khai | Trên mỗi thay đổi, kiểm tra Python, React và ảnh Docker. Chạy thử container trong giới hạn RAM 512 MB, dùng cổng do môi trường cấp. |
| NFR05 | Khả năng phục hồi | Với bản đầy đủ, khởi động lại dịch vụ lưu trữ và đối chiếu kỳ sau phục hồi. Bản dùng thử phải đọc lại được cùng dữ liệu gốc sau khi tạo lại container. |

## 7. Ma trận kiểm chứng

| Yêu cầu | Bằng chứng hoặc kịch bản |
|---|---|
| FR01–03, NFR01 | tests/test_registration_coverage.py và tests/test_week11.py |
| FR04–06, BR01–03 | tests/test_weekly_comparison.py, tests/test_registration_coverage.py và frontend/src/app.test.jsx |
| FR07–08, BR04 | tests/test_week10.py, tests/test_week13.py và tests/test_render_demo.py |
| FR09, NFR02–03, NFR05 | producer/tests, tests/test_research.py, scripts/research_full.py và đối chiếu sau gián đoạn trên Docker Compose |
| FR10, BR05, NFR04 | tests/test_render_demo.py, python -m api.snapshot khi build và scripts/smoke_render.py |
| FR11–12 | tests/test_admin.py và frontend/src/admin.test.jsx |
| FR13–14 | tests/test_lakehouse.py, frontend/src/lakehouse.test.jsx, lakehouse/verify.py và scripts/smoke_render.py |
| FR15–17 | tests/test_ops.py, ops/drill.py, ops/dbt/tests, frontend/src/operations.test.jsx và lệnh python -m ops.run monitor |

CI kiểm tra mã, giao diện và container dùng thử. Phép đo tải, chạy toàn bộ cụm xử lý và thử gián đoạn là thí nghiệm riêng. Trước khi công bố URL cần chạy lại kiểm tra trên chính tên miền HTTPS được Render cấp.
