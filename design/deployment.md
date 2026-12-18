# Triển khai Smart Energy

[Mở bản dùng thử](https://smart-energy-raphaelkzz.onrender.com/ui/) · [Kiểm tra phiên bản đang chạy](https://smart-energy-raphaelkzz.onrender.com/health) · [GitHub Actions](https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform/actions)

Dịch vụ hiện có tên **smart-energy-raphaelkzz**. Để kiểm tra dịch vụ này, chạy lệnh sau và nhập mật khẩu của hai tài khoản Render khi được hỏi. Chỉ nhập mật khẩu cho tên miền dịch vụ đã xác minh. Phần khởi tạo chỉ dùng khi cần tạo môi trường mới.

```powershell
python scripts/smoke_render.py https://smart-energy-raphaelkzz.onrender.com
```

## Hai cấu hình chạy

```mermaid
flowchart TD
    G[GitHub main] --> CI[GitHub Actions]
    CI --> P[Python và kiểm tra Compose]
    CI --> F[React và Vite]
    CI --> D[Docker và kiểm tra HTTP]
    CI --> L[Great Expectations, Iceberg và dbt]
    L --> OK
    P --> OK{Tất cả đạt}
    F --> OK
    D --> OK
    OK -->|checksPass| R[Render Web Service]
    R --> UI[React tại /ui/]
    UI --> API[FastAPI]
    API --> U[(UCI chỉ đọc)]
    API --> Report[Bản Gold và kết quả vận hành đã xuất]
    API --> S[(SQLite tạm cho tài khoản và quyền)]
```

Bản đầy đủ chạy theo [README](../README.md). Bản web công khai dùng cùng giao diện, phép tính và mô hình cảnh báo. Khi build, [api.snapshot](../api/snapshot.py) kiểm tra SHA-256 và lập chỉ mục 347.520 số đo từ CSV gốc. Tên lượt dữ liệu là **uci-snapshot-v1**. Bản này không chạy cụm xử lý luồng và không dùng để đo độ trễ Flink hay RisingWave.

## Khởi tạo Render một lần

1. Dùng [Deploy to Render](https://render.com/deploy?repo=https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform) và kết nối tài khoản GitHub có quyền truy cập kho. Nếu đã có dịch vụ, mở cấu hình hiện có để tránh tạo trùng.
2. Kiểm tra [render.yaml](../render.yaml). Chọn nhánh main, Docker, Singapore và gói Free. Dừng nếu giao diện báo phí.
3. Trong môi trường Python đã cài api/requirements.txt, chạy `python scripts/render_hashes.py`. Nhập hai mật khẩu mạnh, khác nhau, dành riêng cho Render. Đặt nguyên chuỗi JSON được in ra vào biến riêng `ENERGY_RENDER_HASHES` trong Render Environment. Không lưu chuỗi này trong Git hay tệp giao diện. Nếu thiếu cấu hình, dịch vụ sẽ dừng trước khi nhận yêu cầu.
4. Chờ trạng thái Live, sao chép URL của dịch vụ và chạy kiểm tra bên dưới. /health xác nhận tiến trình API và mã commit. Cần kiểm tra cả giao diện và dữ liệu.

```powershell
$base = Read-Host 'Nhập URL HTTPS do Render cấp'
python scripts/smoke_render.py $base
```

Lệnh kiểm tra đăng nhập hai vai trò, 20 công tơ của quản trị viên, 8 số đo bằng 0 của MT_003, mức tăng 7,76% của MT_002, từ chối truy cập trái quyền và đăng xuất. Trên trình duyệt, đăng nhập bằng `admin_dien` để quản lý khách hàng. Tài khoản `demo_dien` có quyền ban đầu trên MT_002 và MT_003. Khi sửa quyền trong giao diện, kiểm tra lại bằng một phiên khách hàng khác.

Để thay mật khẩu ban đầu, tạo lại hai mã băm bằng công cụ trên và thay giá trị biến trong Render. Triển khai lại dịch vụ để áp dụng. Thao tác này cũng làm mất dữ liệu tạm.

## Kiểm tra trên máy

```powershell
docker build -t smart-energy-demo .
$env:ENERGY_RENDER_HASHES = python scripts/render_hashes.py
docker run --rm --name smart-energy-demo --memory=512m -e ENERGY_RENDER_HASHES -p 127.0.0.1:10000:10000 smart-energy-demo
```

Trong cửa sổ thứ hai, chạy `python scripts/smoke_render.py http://127.0.0.1:10000`. Nhấn Ctrl+C trong cửa sổ đầu để dừng. Thư mục frontend/dist cục bộ không ảnh hưởng đến bản đóng gói.

## Cập nhật và khôi phục

[Workflow](../.github/workflows/ci.yml) chạy cho pull request, push lên main và khi bấm Run workflow. Khi dịch vụ đã liên kết GitHub, [checksPass](https://render.com/docs/blueprint-spec#autodeploytrigger) yêu cầu CI đạt trước khi tự triển khai thay đổi trên main. Đây là cấu hình CD của Render, không cần lưu deploy hook trong Git. Kiểm tra mã commit trong Events và chạy thử URL sau mỗi lần phát hành.

Nếu CI lỗi, đọc log của công việc thất bại trước khi sửa mã. Nếu bản mới chạy sai, chọn bản thành công trước đó trong Events để rollback, kiểm tra lại URL và tạo commit hoàn tác trên Git. Kiểm tra lại cài đặt tự triển khai trước khi phát hành tiếp.

## Giới hạn vận hành

[Render Free](https://render.com/docs/free) có thể ngủ khi ít truy cập, không giữ tệp ghi mới qua lần khởi động lại và hạn chế các cổng thư phổ biến. Ứng dụng chạy một tiến trình. Mỗi lần khởi động, [api.hosted](../api/hosted.py) tạo lại hai tài khoản từ mã băm Argon2id và đặt lại quyền mặc định. Tài khoản tạo thêm, quyền đã thay đổi, trạng thái khóa, ghi chú và phiên đăng nhập đều là dữ liệu tạm. Không dùng cho dữ liệu khách hàng thực. Không sao chép dữ liệu tài khoản cục bộ lên Render. Bản web chỉ cho quản trị viên tạo khách hàng và không gửi thư.
