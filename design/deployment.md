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
    API --> S[(Neon PostgreSQL · tài khoản, quyền, phiên và ghi chú)]
```

Bản đầy đủ chạy theo [README](../README.md). Bản web công khai dùng cùng giao diện, phép tính và mô hình cảnh báo. Khi build, [api.snapshot](../api/snapshot.py) kiểm tra SHA-256 và lập chỉ mục 347.520 số đo từ CSV gốc. Tên lượt dữ liệu là **uci-snapshot-v1**. Bản này không chạy cụm xử lý luồng và không dùng để đo độ trễ Flink hay RisingWave.

## Khởi tạo Render một lần

1. Dùng [Deploy to Render](https://render.com/deploy?repo=https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform) và kết nối tài khoản GitHub có quyền truy cập kho. Nếu đã có dịch vụ, mở cấu hình hiện có để tránh tạo trùng.
2. Kiểm tra [render.yaml](../render.yaml). Chọn nhánh main, Docker, Singapore và gói Free. Dừng nếu giao diện báo phí.
3. Trong môi trường Python đã cài api/requirements.txt, chạy `python scripts/render_hashes.py`. Nhập hai mật khẩu mạnh, khác nhau, dành riêng cho Render. Đặt nguyên chuỗi JSON được in ra vào biến riêng `ENERGY_RENDER_HASHES` trong Render Environment. Không lưu chuỗi này trong Git hay tệp giao diện. Nếu thiếu cấu hình, dịch vụ sẽ dừng trước khi nhận yêu cầu.
4. Tạo dự án [Neon Free](https://neon.com/pricing) tại Singapore. Trong Connect chọn PostgreSQL, tắt Connection pooling và sao chép URL trực tiếp có TLS. Đặt URL vào biến bí mật `ENERGY_DATABASE_URL` trên Render. Ứng dụng tự quản lý tối đa 4 kết nối và tạo schema `smart_energy_auth`. Thiếu cấu hình hoặc kết nối lỗi khi khởi động trên Render sẽ làm bản triển khai thất bại để tránh ghi vào kho tạm.
5. Chờ Live và kiểm tra `/health`. Trường `account_store` phải là `postgresql`. Kiểm tra đăng nhập để xác nhận kết nối thực tế.

```powershell
$base = Read-Host 'Nhập URL HTTPS do Render cấp'
python scripts/smoke_render.py $base
```

Lệnh kiểm tra đăng nhập hai vai trò, 20 công tơ của quản trị viên, 8 số đo bằng 0 của MT_003, mức tăng 7,76% của MT_002, từ chối truy cập trái quyền và đăng xuất. Trên trình duyệt, đăng nhập bằng `admin_dien` để quản lý khách hàng. Tài khoản `demo_dien` có quyền ban đầu trên MT_002 và MT_003. Khi sửa quyền trong giao diện, kiểm tra lại bằng một phiên khách hàng khác.

Hai mã băm chỉ dùng khi tạo tài khoản lần đầu. Khởi động lại không ghi đè mật khẩu, trạng thái khóa hay quyền đã chỉnh sửa. Thay biến khởi tạo sẽ không đổi mật khẩu đã lưu.

Để thử chế độ ngủ, đăng nhập và chọn ghi nhớ. Ghi lại `instance` và `commit` ở `/health`, đóng mọi tab ứng dụng để ngừng tải cảnh báo và chờ hơn 15 phút không có truy cập. Mở lại cùng trình duyệt. Kiểm tra mã phiên bản giữ nguyên, mã tiến trình thay đổi, phiên còn hiệu lực và danh sách công tơ giữ nguyên.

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

[Render Free](https://render.com/docs/free) có thể ngủ sau 15 phút không có truy cập. Tài khoản và phiên được lưu riêng trên Neon. Trình duyệt dùng cookie HttpOnly, Secure, SameSite=Strict và gửi mã đối chiếu phiên. Phiên có hạn cố định 30 phút hoặc 7 ngày nếu chọn ghi nhớ. Đăng xuất thu hồi phiên. Khóa tài khoản thu hồi mọi phiên của người dùng. Bản Docker thử nghiệm ngoài Render không có URL PostgreSQL dùng SQLite tạm. Chỉ dùng dữ liệu trình diễn. Bản web chỉ cho quản trị viên tạo khách hàng và không gửi thư.
