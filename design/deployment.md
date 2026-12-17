# Triển khai Smart Energy

[Mở bản dùng thử](https://smart-energy-raphaelkzz.onrender.com/ui/) · [Kiểm tra phiên bản đang chạy](https://smart-energy-raphaelkzz.onrender.com/health) · [GitHub Actions](https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform/actions)

Dịch vụ hiện có tên **smart-energy-raphaelkzz**. Để kiểm tra dịch vụ này, chạy lệnh sau. Phần khởi tạo chỉ dùng khi cần tạo một môi trường mới.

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
    P --> OK{Tất cả đạt}
    F --> OK
    D --> OK
    OK -->|checksPass| R[Render Web Service]
    R --> UI[React tại /ui/]
    UI --> API[FastAPI]
    API --> U[(UCI chỉ đọc)]
    API --> S[(Phiên khách tạm)]
```

Bản đầy đủ chạy theo [README](../README.md). Bản web công khai dùng cùng giao diện, phép tính và mô hình cảnh báo. Khi build, [api.snapshot](../api/snapshot.py) kiểm tra SHA-256 và lập chỉ mục 347.520 số đo từ CSV gốc. Tên lượt dữ liệu là **uci-snapshot-v1**. Bản này không chạy cụm xử lý luồng và không dùng để đo độ trễ Flink hay RisingWave.

## Khởi tạo Render một lần

1. Dùng [Deploy to Render](https://render.com/deploy?repo=https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform) và kết nối tài khoản GitHub có quyền truy cập kho. Nếu đã có dịch vụ, mở cấu hình hiện có để tránh tạo trùng.
2. Kiểm tra [render.yaml](../render.yaml). Chọn nhánh main, Docker, Singapore và gói Free. Dừng nếu giao diện báo phí. Không cần khai báo mật khẩu hay tải tệp .env.
3. Chờ trạng thái Live, sao chép URL của dịch vụ và chạy kiểm tra bên dưới. /health chỉ xác nhận tiến trình API. Cần kiểm tra cả giao diện và dữ liệu.

```powershell
$base = Read-Host 'Nhập URL HTTPS do Render cấp'
python scripts/smoke_render.py $base
```

Lệnh phải xác nhận giao diện, phiên khách, 20 công tơ, 8 số đo bằng 0 của MT_003 ngày 01/06/2014, mức tăng 7,76% của MT_002 và đăng xuất. Trong trình duyệt, chọn **Mở bản dùng thử**, mở MT_003 và lưu ghi chú. Đăng xuất rồi mở phiên mới để kiểm tra ghi chú không xuất hiện ở phiên khác.

## Kiểm tra trên máy

```powershell
docker build -t smart-energy-demo .
docker run --rm --name smart-energy-demo --memory=512m -p 127.0.0.1:10000:10000 smart-energy-demo
```

Trong cửa sổ thứ hai, chạy `python scripts/smoke_render.py http://127.0.0.1:10000`. Nhấn Ctrl+C trong cửa sổ đầu để dừng. Thư mục frontend/dist cục bộ không ảnh hưởng đến bản đóng gói.

## Cập nhật và khôi phục

[Workflow](../.github/workflows/ci.yml) chạy cho pull request, push lên main và khi bấm Run workflow. Khi dịch vụ đã liên kết GitHub, [checksPass](https://render.com/docs/blueprint-spec#autodeploytrigger) yêu cầu CI đạt trước khi tự triển khai thay đổi trên main. Đây là cấu hình CD của Render, không cần lưu deploy hook trong Git. Kiểm tra mã commit trong Events và chạy thử URL sau mỗi lần phát hành.

Nếu CI lỗi, đọc log của công việc thất bại trước khi sửa mã. Nếu bản mới chạy sai, chọn bản thành công trước đó trong Events để rollback, kiểm tra lại URL và tạo commit hoàn tác trên Git. Kiểm tra lại cài đặt tự triển khai trước khi phát hành tiếp.

## Giới hạn vận hành

[Render Free](https://render.com/docs/free) có thể ngủ khi ít truy cập, không giữ tệp ghi mới qua lần khởi động lại và hạn chế các cổng thư phổ biến. Phiên dùng thử kéo dài tối đa 30 phút, tối đa 200 phiên còn hiệu lực. Ghi chú chỉ dùng trong phiên. Không nhập dữ liệu cá nhân. Bản web không nhận đăng ký, không gửi thư, không có tài khoản quản trị và không sao chép dữ liệu tài khoản từ máy cá nhân. Để phục vụ khách hàng lâu dài cần kho dữ liệu bền vững, dịch vụ gửi thư và quy trình sao lưu riêng.
