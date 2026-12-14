# Tuần 13 — Xem và xác nhận cảnh báo điện năng

**Trần Võ Anh Khoa · 22133031 · Hoàn thành ngày 25/11/2026**

Khách hàng có thể chọn một công tơ và khoảng ngày, xem các số đo cần kiểm tra, đánh dấu đã xem và lưu ghi chú riêng. Khi đăng nhập lại, trạng thái và ghi chú vẫn còn. Tuần này đã chạy thử toàn bộ luồng trên máy cá nhân, từ lúc phát lại số đo UCI đến khi mở lại ghi chú trên trình duyệt.

## Kết quả chạy thử

| Hạng mục | Kết quả ngày 25/11 |
|---|---|
| Phát lại dữ liệu | Lấy đúng 96 số đo của mỗi công tơ MT_002 và MT_003 trong ngày 01/06/2014 từ bộ UCI. Redpanda xác nhận 192 số đo và 4 bản tin kết thúc. Flink xử lý và ClickHouse lưu đủ 192 khoảng. Sai khác lớn nhất so với dữ liệu nguồn bằng 0. |
| Phát hiện cảnh báo | API áp dụng mô hình Median/MAD tuần 10 với hệ số 8 cho từng khoảng 15 phút. MT_002 có 0 cảnh báo. MT_003 có 8 khoảng liên tiếp ghi 0 kW, từ 01:00 đến 02:45 theo giờ của bộ dữ liệu. Cả hai danh sách khớp kết quả tuần 10 theo thời điểm, công suất và ngưỡng. |
| Thao tác của khách hàng | Trên Microsoft Edge, chọn MT_003, xem đủ 96 số đo, xác nhận khoảng 01:00 và lưu ghi chú. Đăng xuất rồi đăng nhập lại vẫn đọc được nội dung vừa lưu. Đã xem ở chiều rộng 1.366 px và 390 px. |
| Quyền truy cập | Ghi chú thuộc tài khoản đã tạo. Sau khi quản trị viên thu hồi quyền, lần tải kế tiếp ẩn phần cảnh báo. API cũng chặn yêu cầu ghi bằng phiên đăng nhập đang mở. |
| Đối chiếu các chức năng cũ | 55 kiểm thử dự án, 28 kiểm thử producer và 21 kiểm thử giao diện đều đạt. Build giao diện thành công. Kiểm tra API với bộ dữ liệu sáu tháng khớp cả 120 nhóm công tơ/tháng. |

**Cách đọc kết quả.** Tám cảnh báo tương ứng với tám lần đo liên tiếp trong hai giờ. Bộ UCI ghi nhận công suất, còn nguyên nhân của chuỗi số 0 cần được kiểm tra riêng. Việc khách hàng xác nhận chỉ ghi nhận rằng họ đã xem cảnh báo. Ngày chạy thử dùng số đo gốc, các điểm được đối chiếu đều nằm ngoài vùng chèn bất thường của tuần 9.

## Cách trình bày trên ứng dụng

Mở Docker Desktop, chạy các lệnh dưới đây trong PowerShell tại thư mục dự án. Trên máy đã có bộ dữ liệu sáu tháng và môi trường Python của dự án, chỉ cần bật ClickHouse để trình bày lại.

```powershell
$py = '.\artifacts\research_runtime\Scripts\python.exe'
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml up -d --wait --no-deps clickhouse
& $py -m api.manage setup
pnpm --dir frontend build
& $py -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

1. Mở [giao diện khách hàng](http://127.0.0.1:8000/ui/). Dùng tài khoản được cấp MT_003. Nếu cần tạo tài khoản, mở PowerShell ở thư mục dự án và chạy `& .\artifacts\research_runtime\Scripts\python.exe -m api.manage create-user demo13 --meters MT_003`. Lệnh hỏi mật khẩu khi chạy.
2. Chọn **01/06/2014** cho cả hai ô ngày, bấm **Xem dữ liệu**, rồi mở **MT_003**.
3. Bấm **Xem cảnh báo**. Mở dòng 01:00, nhập ghi chú và chọn **Xác nhận cảnh báo**. Có thể sửa ghi chú sau đó.
4. Đăng xuất, đăng nhập lại và chọn đúng công tơ, ngày để kiểm tra ghi chú. Chọn MT_002 bằng tài khoản có quyền để minh họa trường hợp không có cảnh báo.
5. Dừng API bằng Ctrl+C rồi chạy `docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop clickhouse`.

## Cách chạy lại từ đầu

Lượt nghiệm thu dùng mã riêng và tài khoản tạm. Mọi truy vấn trong lượt này đọc chính kết quả vừa phát lại. Ứng dụng mở theo lệnh trình bày ở trên đọc bộ sáu tháng thường dùng. Cả hai dùng chung giao diện, API và mô hình. Trên máy mới cần chuẩn bị dữ liệu, các image và môi trường theo [hướng dẫn nghiên cứu](../README.md) và [hướng dẫn giao diện](../week12/README.md). Bước tự động kiểm tra trình duyệt dùng Microsoft Edge và thư viện Python Playwright.

```powershell
$py = '.\artifacts\research_runtime\Scripts\python.exe'
$run = 'w13-demo-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
& $py -m pip install playwright==1.65.2
pnpm --dir frontend build
& $py scripts/research_services.py flink
& $py -m api.manage setup
& $py scripts/research_runner.py --engine flink --scenario W13_demo --run-id $run --rate 100
& $py scripts/verify_week13.py --run-id $run --out "artifacts/week13/$run"
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop jobmanager taskmanager redpanda clickhouse
```

## Phạm vi kỹ thuật và bằng chứng

API đọc các khoảng 15 phút đã được Flink tổng hợp trong ClickHouse rồi tính cảnh báo khi khách hàng yêu cầu xem. Mô hình kiểm tra mã băm của khóa, cấu hình, bộ dự đoán và tệp mô hình trước khi dùng. Ngày đổi giờ được loại khỏi cảnh báo. SQLite lưu việc xác nhận và ghi chú theo tài khoản, lượt phát, mô hình, công tơ và mốc đo. Khi hai phiên cùng sửa một ghi chú, phiên dùng bản cũ được yêu cầu tải lại. Gửi lại cùng nội dung giữ nguyên lần xác nhận.

- [Kết quả từ lượt phát đến trình duyệt](demo-20261125/verification.json) và [kết quả đối chiếu pipeline](demo-20261125/replay.json).
- [Giao diện khi đã lưu ghi chú](demo-20261125/alert-review.png) và [chi tiết trên màn hình hẹp](demo-20261125/alert-mobile.png).
- [Đối chiếu API của bộ dữ liệu sáu tháng](demo-20261125/api-regression.json).

Tuần 14 sẽ đo và so sánh Flink với RisingWave theo cùng kịch bản tải, lặp ít nhất ba lần và tổng hợp kết quả. Thời gian chạy của bản demo tuần 13 chỉ phục vụ kiểm tra chức năng.
