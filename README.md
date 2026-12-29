# Smart Energy Streaming Platform

Smart Energy giúp khách hàng theo dõi điện năng từng công tơ, xem cảnh báo và tìm khung giờ làm thay đổi mức tiêu thụ. Hệ thống đối chiếu kết quả xử lý luồng với dữ liệu lịch sử qua hai cách tính độc lập trước khi công bố báo cáo.

**[Mở Smart Energy trên Render](https://smart-energy-raphaelkzz.onrender.com/ui/)** · Đăng nhập bằng tài khoản do người vận hành cấp. Chọn MT_003 để xem 8 kỳ có công suất bằng 0 ngày 01/06/2014 hoặc MT_002 để so sánh tuần 09–15/06. Sau thời gian không sử dụng, lần mở đầu tiên có thể mất khoảng một phút.

[Kiến trúc](#kiến-trúc-hệ-thống) · [Công nghệ](#công-nghệ-sử-dụng) · [Cài đặt lần đầu](#cài-đặt-lần-đầu) · [Mở ứng dụng](#chạy-ứng-dụng-với-hộp-thư-thử-trên-máy) · [SRS](design/SRS.md) · [ERD, sơ đồ lớp và tuần tự](design/diagrams.md)

## CI/CD và bản dùng thử trên Render

[![Smart Energy CI](https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform/actions/workflows/ci.yml)

GitHub Actions kiểm tra Python, React, cấu hình Docker Compose và chạy thử container qua HTTP. Sau khi liên kết dịch vụ, Render tự triển khai nhánh `main` khi các kiểm tra đạt. [Hướng dẫn triển khai và khôi phục](design/deployment.md) · [Tạo dịch vụ trên Render](https://render.com/deploy?repo=https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform)

Bản Render đọc 347.520 số đo UCI từ bản sao chỉ đọc. Quản trị viên tạo, khóa tài khoản và cấp hoặc thu hồi quyền xem công tơ. Khách hàng chỉ xem được công tơ đã cấp. Bản web không nhận đăng ký công khai.

**Tài khoản trên Render.** Neon PostgreSQL lưu tài khoản, quyền công tơ, ghi chú cảnh báo và phiên đăng nhập. Khi Render ngủ hoặc triển khai lại, các dữ liệu này vẫn được giữ. Phiên mặc định kéo dài 30 phút. Chọn **Ghi nhớ đăng nhập 7 ngày** trên thiết bị riêng để mở lại trang mà không cần nhập mật khẩu trong thời gian đó. Hết phiên chỉ cần đăng nhập lại. [Cấu hình Render và Neon](design/deployment.md).

## Vì sao xây dựng hệ thống này?

Khi tổng điện năng giảm, người dùng cần biết công tơ có gửi đủ số đo hay chưa. Một kỳ ghi nhận 0 kW vẫn là một phép đo hợp lệ. Nếu thiếu cả kỳ đó, tổng điện năng chỉ phản ánh phần dữ liệu đã nhận. Hai trường hợp có thể cho cùng một con số trên màn hình nhưng cần cách xử lý khác nhau.

Khi điện năng tăng, người dùng lại cần biết mức tăng tập trung vào khung giờ nào. Hệ thống kiểm tra độ đầy đủ của dữ liệu trước khi so sánh, sau đó hiển thị mức thay đổi theo từng khung giờ để người dùng biết nên xem lại thời điểm nào.

Về kỹ thuật, đồ án nghiên cứu cách xử lý bản tin trùng hoặc đến trễ, cách kiểm chứng kết quả với dữ liệu gốc và thời gian chờ từ lúc gửi số đo đến khi có thể truy vấn kết quả.

## Chức năng chính

| Chức năng | Người dùng có thể làm gì? |
|---|---|
| Tài khoản và phân quyền | Đăng ký bằng email, đặt mật khẩu qua liên kết xác nhận dùng một lần trong 30 phút và xem các công tơ do quản trị viên cấp quyền. |
| Quản lý khách hàng | Quản trị viên tìm tài khoản theo tên, email hoặc công tơ, tạo khách hàng, khóa hoặc mở khóa tài khoản và cập nhật nhiều quyền xem cùng lúc. |
| Cảnh báo điện năng | Nút chuông đếm các kỳ chưa xác nhận trong sáu tháng UCI. Quản trị viên nhận cảnh báo của toàn bộ công tơ, khách hàng chỉ nhận cảnh báo của công tơ được cấp. Lọc theo công tơ, nguyên nhân hoặc trạng thái, chọn **Xem ngày** để kiểm tra số đo. |
| Theo dõi điện năng | Chọn công tơ và khoảng thời gian, xem tổng điện năng (kWh), công suất cao nhất (kW), biểu đồ và bảng số đo từng 15 phút. |
| Kiểm tra dữ liệu | Xem số kỳ đã nhận, các kỳ đang chờ và thời điểm còn thiếu sau khi hệ thống chốt kỳ đo. |
| So sánh hai tuần | Xem chênh lệch kWh, tỷ lệ tăng giảm và mức thay đổi trong sáu khung giờ, mỗi khung dài bốn tiếng. |
| So sánh theo tháng | Mở một công tơ, chọn tháng 1–6/2014 để xem mức tăng giảm, giờ dùng nhiều điện nhất và số kỳ có cảnh báo. |
| Quản trị Lakehouse | Xem kết quả đối chiếu với Flink, số dòng, dung lượng Parquet, mã phiên bản Iceberg và các lần xuất dữ liệu thành công. |
| Vận hành và truy xuất nguồn gốc | Quản trị viên xem từng bước Airflow, phân biệt dữ liệu thật với bài thử cách ly và kiểm tra các bảng dbt tạo nên tổng tháng. |
| Phản hồi cảnh báo | Quản trị viên xem các kỳ bình thường, bất thường, chưa xác định hoặc chưa phản hồi. Chỉ báo cáo bất thường tạo thông báo cần tiếp nhận. |
| Tiếp nhận báo cáo | Quản trị viên xem báo cáo đang chờ, mở ngày đo và tiếp nhận yêu cầu. Ghi chú cá nhân chỉ hiển thị cho người viết. |

## Kiến trúc hệ thống

```mermaid
flowchart TB
    UCI["UCI · 20 công tơ · 347.520 số đo"]
    subgraph Streams["Xử lý luồng"]
        RP[Python → Redpanda] --> F[Apache Flink]
        RP --> R[RisingWave đối chứng]
        F -->|Redpanda| C[(ClickHouse từng kỳ)]
    end
    subgraph Batch["Airflow · Xử lý theo lô"]
        Q[Kiểm tra CSV và Great Expectations] -->|Lỗi| Bad[Cách ly và dừng xuất]
        Q -->|Đạt| B[Bronze · MinIO và Iceberg]
        B --> S[Silver · Parquet theo tháng]
        S --> G[Gold · DuckDB]
        S --> D[dbt · Mô hình sao]
        D --> V{Khớp 120 tổng tháng}
        G --> V
        V --> P{Khớp từng số đo Flink}
    end
    UCI --> RP
    UCI --> Q
    C --> P
    P -->|Đạt| M[(ClickHouse theo tháng)]
    P -->|Xuất bản sao| W[Render · FastAPI và React]
    C --> A[FastAPI trên máy]
    M --> A
    A --> UI[React]
    A <--> DB[(SQLite và quyền công tơ)]
    A --> Mail[Mailpit]
    Batch -.-> E[Chỉ số từng bước]
    E --> Prom[Prometheus] --> Grafana[Grafana]
```

[Xem ERD, sơ đồ lớp và tuần tự](design/diagrams.md) · [Cách chạy Airflow, dbt và Grafana](design/operations.md)

**Kiểm tra trước khi xuất.** Airflow chạy lần lượt năm tác vụ. dbt xây dựng ba bảng chiều, hai bảng sự kiện và tổng hợp theo tháng. Hệ thống chỉ cập nhật ClickHouse sau khi 120 dòng tổng hợp khớp Gold và từng kỳ Silver khớp kết quả Flink. Bản Render chỉ đọc dữ liệu đã xuất.

**Nguồn dữ liệu.** Python phát lại 347.520 số đo lịch sử của 20 công tơ trong sáu tháng đầu năm 2014. Mỗi số đo là công suất trung bình trong 15 phút. Ví dụ, công suất 4 kW trong 0,25 giờ tương ứng với 1 kWh điện năng. Tập con trong kho mã nguồn giữ nhãn giờ gốc và bổ sung thông tin chia tập, chất lượng dữ liệu. [Bộ dữ liệu UCI ElectricityLoadDiagrams20112014](https://doi.org/10.24432/C58C86) · [Giấy phép CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

**Luồng phục vụ khách hàng.** Flink kiểm tra từng bản tin, giữ bản hợp lệ đầu tiên và ghi lại các trường hợp trùng, xung đột hoặc đến trễ. Khi một kỳ đo kết thúc và qua mốc chốt của luồng, Flink gửi kết quả qua Redpanda để ClickHouse lưu trữ. FastAPI kiểm tra quyền truy cập trước khi trả số liệu cho React.

**Luồng thực nghiệm.** RisingWave xử lý cùng nguồn bản tin bằng SQL. Chương trình đo truy vấn riêng từng nhánh để so sánh thời gian chờ và đối chiếu kết quả với CSV gốc. Giao diện khách hàng đọc dữ liệu từ ClickHouse.

## Công nghệ sử dụng

| Công nghệ | Vai trò trong hệ thống |
|---|---|
| Python và confluent-kafka | Đọc CSV, phát bản tin theo tốc độ cấu hình và tính kết quả tham chiếu độc lập. |
| Redpanda | Lưu và chuyển bản tin giữa các thành phần qua giao thức Kafka. |
| Apache Flink và Java | Xử lý luồng theo thời điểm đo, loại bản tin trùng và lưu trạng thái để phục hồi sau gián đoạn. |
| ClickHouse | Lưu kết quả từng kỳ, truy vấn và tổng hợp điện năng theo công tơ, thời gian. |
| MinIO, Apache Iceberg, PyIceberg | Lưu tệp và phiên bản bảng Bronze, Silver và Gold. Danh mục SQLite dùng cho một máy. |
| DuckDB, Apache Parquet | Chuẩn hóa, tổng hợp và so sánh các tập dữ liệu dạng cột. |
| Apache Airflow | Điều phối kiểm tra, xây dựng bảng, đối chiếu và xuất bản tuần tự. |
| dbt Core, dbt-duckdb | Dựng mô hình sao, kiểm tra các khóa và ghi quan hệ phụ thuộc trong manifest. |
| Great Expectations | Xác thực thống kê sau bước kiểm tra từng dòng. Tệp cách ly chỉ lưu trên máy. |
| Prometheus, Grafana | Thu thập và hiển thị chỉ số vận hành theo lô khi bật giám sát. |
| RisingWave | Duy trì kết quả xử lý luồng bằng SQL để so sánh với Flink và ClickHouse. |
| FastAPI và Uvicorn | Cung cấp API đăng nhập, phân quyền, truy vấn dữ liệu và xử lý cảnh báo. |
| SQLite và Neon PostgreSQL | SQLite lưu tài khoản cục bộ. Neon lưu tài khoản, quyền, phiên và ghi chú của bản Render. Số đo UCI trên Render nằm trong bản sao SQLite chỉ đọc. |
| React, Vite và pnpm | Xây dựng giao diện, quản lý thư viện và đóng gói ứng dụng web. |
| SMTP và Mailpit | Gửi thư xác nhận và kiểm tra luồng đăng ký trong hộp thư cục bộ. |
| Docker Compose | Khởi động và quản lý các dịch vụ xử lý, lưu trữ dữ liệu và hộp thư thử. |

Khi khách hàng mở danh sách cảnh báo, API dùng **Median/MAD** để so sánh công suất với mức tiêu thụ điển hình và độ dao động của chính công tơ đó theo giờ. Hệ thống cũng đánh dấu các số đo bằng 0 để người dùng xem lại. Muốn xác định nguyên nhân thực tế, chẳng hạn mất điện, cần đối chiếu thêm nhật ký vận hành.

## Cách chạy trên Windows

Cần **Docker Desktop** ở chế độ Linux containers, **Python 3.10 trở lên**, **Node.js 22.12 trở lên** và **pnpm**. Mở Docker Desktop trước khi chạy lệnh. Các ví dụ dưới đây dùng PowerShell tại thư mục gốc chứa `compose.yaml`.

Nếu máy đã nạp dữ liệu và tạo tài khoản, chuyển đến [mở ứng dụng](#chạy-ứng-dụng-với-hộp-thư-thử-trên-máy).

### Cài đặt lần đầu

**1. Tải mã nguồn và cài thư viện.** Nếu đã có thư mục dự án, mở PowerShell trong thư mục đó và bỏ qua hai lệnh đầu.

```powershell
git clone https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform.git
Set-Location Smart-Energy-Streaming-Platform

if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -m venv artifacts/research_runtime
$py = '.\artifacts\research_runtime\Scripts\python.exe'
& $py -m pip install -r scripts/research_requirements.txt -r api/requirements.txt
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend build
```

**2. Nạp dữ liệu UCI vào ClickHouse.** Kho mã nguồn đã có [tập dữ liệu dùng cho ứng dụng](artifacts/week03/uci_2014_h1_20meters.csv). Chạy bước này một lần trên kho dữ liệu mới. Lệnh build đầu tạo image Flink cơ sở, lệnh sau biên dịch chương trình xử lý luồng của dự án.

```powershell
docker compose build jobmanager
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml build jobmanager
& $py scripts/research_services.py flink
& $py scripts/research_full.py --run-id fl-full-v1 --rate 2000 --timeout 600
```

Chờ kết quả hiển thị `"pass": true` và `"observed_windows": 347520`. API mặc định đọc lượt phát `fl-full-v1`. Sau khi nạp xong, có thể dừng các dịch vụ xử lý luồng để tiết kiệm RAM.

```powershell
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop jobmanager taskmanager redpanda
```

**3. Tạo tài khoản xem thử.** Khởi tạo quyền đọc ClickHouse và tạo tài khoản `demo_dien` có quyền xem hai công tơ. Nhập mật khẩu từ 12 đến 128 ký tự khi PowerShell yêu cầu.

```powershell
& $py -m api.manage setup
& $py -m api.manage create-user demo_dien --meters MT_002 MT_003
& $py -m api.manage create-user admin_dien --role admin
```

### Chạy đủ năm bước trên máy

Sau khi nạp Flink và tạo tài khoản API theo hướng dẫn bên trên, chạy từ thư mục gốc. Lần đầu cần khởi tạo MinIO theo mục tiếp theo nếu máy chưa có `artifacts/api/lake.env`.

```powershell
python -m ops.run batch --drill
python -m ops.run backfill --month 2014-06
python -m ops.run monitor
# Mở http://127.0.0.1:13000/d/smart-batch/energy
python -m ops.run stop
```

Dòng đầu chạy toàn bộ quy trình. Ba dòng sau lần lượt tính lại riêng tháng 6 trong dbt, mở và dừng giám sát. Trên ứng dụng, đăng nhập bằng tài khoản quản trị, chọn **Lakehouse** rồi **Vận hành**, **Chất lượng** hoặc **Nguồn gốc dữ liệu**. [Hướng dẫn chi tiết và giới hạn](design/operations.md).

### Chạy Lakehouse trên máy

Sau khi nạp Flink và tạo tài khoản đọc ClickHouse, khởi động ClickHouse rồi chạy các lệnh sau. Bộ dữ liệu vẫn gồm 20 công tơ trong sáu tháng. Không cần tải lại UCI. Lệnh build tự khởi động MinIO ở `127.0.0.1:19000`, tạo hoặc mở các bảng Iceberg rồi so sánh từng kỳ với Flink trước khi xuất bảng tổng hợp.

```powershell
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml up -d --wait --no-deps clickhouse
py -3.10 -m venv artifacts/lake_env
$lake = '.\artifacts\lake_env\Scripts\python.exe'
& $lake -m pip install -r lakehouse/requirements.txt
& $lake -m lakehouse.build
& $lake -m lakehouse.verify
docker compose -p smart-energy-lake --env-file artifacts/api/lake.env -f compose.lake.yaml stop
```

Nếu dùng Python 3.12, thay `-3.10` bằng `-3.12`. Chỉ cần tạo môi trường và cài thư viện một lần. MinIO có thể dừng sau khi xuất để giảm RAM. Bảng tháng được đọc từ ClickHouse. Khi chưa chạy Lakehouse trên máy, giao diện dùng bản Gold đã kiểm chứng đi kèm mã nguồn. [Thiết kế và cách kiểm chứng Lakehouse](design/lakehouse.md).

### Chạy ứng dụng với hộp thư thử trên máy

Chạy khối lệnh dưới đây trong cùng một cửa sổ PowerShell. Nếu vừa cập nhật mã giao diện, chạy `pnpm --dir frontend build` trước khi mở API.

```powershell
$py = '.\artifacts\research_runtime\Scripts\python.exe'
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml up -d --wait --no-deps clickhouse mailpit
& $py -m api.manage setup

$env:ENERGY_SMTP_HOST = '127.0.0.1'
$env:ENERGY_SMTP_PORT = '1025'
$env:ENERGY_SMTP_MODE = 'local'
$env:ENERGY_MAIL_FROM = 'smart-energy@example.test'
$env:ENERGY_PUBLIC_ORIGIN = 'http://127.0.0.1:8000'
& $py -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Giữ cửa sổ PowerShell mở trong lúc sử dụng.

| Địa chỉ | Cách dùng |
|---|---|
| [Ứng dụng Smart Energy](http://127.0.0.1:8000/ui/) | Đăng nhập bằng tài khoản đã được cấp công tơ hoặc chọn **Đăng ký**. |
| [Hộp thư Mailpit](http://127.0.0.1:8025/) | Mở thư xác nhận và nhấn liên kết để đặt mật khẩu. Với cấu hình trên, thư đến hộp thư thử trên máy. |
| [Tài liệu API](http://127.0.0.1:8000/docs) | Xem và thử các API, bao gồm chức năng cấp và thu hồi quyền công tơ của quản trị viên. |

Tài khoản tự đăng ký có danh sách công tơ trống cho đến khi quản trị viên cấp quyền. Để gửi thư ra ngoài, cấu hình máy chủ và địa chỉ gửi của nhà cung cấp SMTP, chọn `starttls` hoặc `ssl`, đặt `ENERGY_SMTP_USER` và `ENERGY_SMTP_PASSWORD` trong môi trường chạy API. Đặt `ENERGY_PUBLIC_ORIGIN` thành địa chỉ HTTPS mà người nhận có thể mở.

### Quản lý khách hàng

Vào [Smart Energy trên máy](http://127.0.0.1:8000/ui/) hoặc [Smart Energy trên Render](https://smart-energy-raphaelkzz.onrender.com/ui/) và đăng nhập bằng tài khoản quản trị tương ứng. Hai môi trường có tài khoản và mật khẩu riêng. Nếu đã có tài khoản, bỏ qua lệnh tạo tài khoản ở bước cài đặt.

1. Trang **Quản lý khách hàng** mở sau khi đăng nhập. Tìm theo tên, email hoặc mã công tơ. Nhấn **Chưa có công tơ** để tìm khách mới đăng ký. Nhấn biểu tượng tải lại để cập nhật danh sách.
2. Chọn **Thêm khách hàng** nếu muốn tạo trực tiếp bằng tên và mật khẩu từ 12 đến 128 ký tự. Tài khoản này có thể đăng nhập ngay và chưa liên kết email. Trên bản cục bộ, khách có thể tự đăng ký và đặt mật khẩu qua email.
3. Chọn khách hàng, đánh dấu các công tơ được phép xem và bỏ dấu ở các công tơ cần thu hồi. Nhấn **Lưu thay đổi** và xác nhận nếu thu hồi quyền. Khách bấm **Xem dữ liệu** để cập nhật mà không cần đăng nhập lại.
4. **Khóa tài khoản** hủy mọi phiên đang mở và giữ lại các quyền cùng ghi chú. Sau khi mở khóa, khách cần đăng nhập lại.
5. Chọn **Theo dõi điện năng** để xem dữ liệu. Chọn **Quản lý khách hàng** ở thanh điều hướng để quay lại.

### Phản hồi và tiếp nhận cảnh báo

1. Khách hàng vào **Cảnh báo → Phản hồi** hoặc mở **Xem cảnh báo** trong trang công tơ. Chọn **Bình thường** nếu biết nguyên nhân hoặc **Chưa xác định** nếu cần kiểm tra thêm rồi bấm **Lưu phản hồi**.
2. Nếu cần hỗ trợ, chọn **Báo cáo bất thường** và bấm **Gửi báo cáo**. Quản trị viên nhận tên tài khoản, công tơ, kỳ đo, thông tin cảnh báo và lời nhắn gửi kèm. Ghi chú cá nhân được giữ riêng.
3. Quản trị viên mở **Cảnh báo → Phản hồi khách hàng**, lọc theo tài khoản, công tơ hoặc khoảng ngày đo. Chọn một trong bốn ô thống kê để lọc theo trạng thái. Chọn lại ô đó để bỏ lọc. Mỗi tài khoản được tính riêng cho từng kỳ đo. Chỉ tài khoản đang hoạt động và có quyền xem công tơ mới được tính vào **Chưa phản hồi**. Phản hồi đã lưu vẫn hiện khi quyền xem thay đổi.
4. Vào **Báo cáo khách hàng** để xem lời nhắn của các báo cáo bất thường, chọn **Xem ngày** để đối chiếu hoặc **Tiếp nhận** để nhận xử lý. Báo cáo đã tiếp nhận nằm trong **Tất cả báo cáo**. Dữ liệu phản hồi tự cập nhật mỗi 10 giây khi mục tương ứng đang hiển thị.
5. Khách hàng tải lại cảnh báo để xem trạng thái tiếp nhận. Chuyển sang Bình thường hoặc Chưa xác định sẽ rút báo cáo khỏi hộp thư quản trị và cập nhật lựa chọn trong **Phản hồi khách hàng**. Sửa lời nhắn và gửi lại sẽ yêu cầu tiếp nhận lại. Thao tác sửa ghi chú riêng giữ nguyên trạng thái tiếp nhận.

Phản hồi thuộc về từng tài khoản và kỳ đo. Việc tiếp nhận thể hiện quản trị viên đã nhận yêu cầu kiểm tra. Dữ liệu đo, ngưỡng và kết quả phát hiện vẫn giữ nguyên.

### Thử trên dữ liệu có sẵn

- **Lakehouse** trong phần quản trị hiển thị 8 bảng, 347.520 số đo và kết quả đối chiếu. Với khách hàng, chọn công tơ rồi mở **So sánh theo tháng**. MT_002 tháng 6 có 19.384,07 kWh, tăng 1,67% so với tháng 5. MT_003 tháng 6 có 1.228,28 kWh. Mỗi người chỉ xem được các công tơ đã cấp.

- **Kiểm tra số đo và cảnh báo.** Chọn **01/06/2014** ở cả hai ô ngày, bấm **Xem dữ liệu** rồi mở **MT_003**. Công tơ có đủ 96/96 kỳ đo, trong đó 8 kỳ liên tiếp ghi 0 kW từ 01:00 đến 02:45. Mở **Xem cảnh báo** để xác nhận và lưu ghi chú.
- **So sánh điện năng.** Mở **MT_002**, chọn **09/06 – 15/06** trong mục **So với tuần trước**. Mỗi tuần đủ 672 kỳ. Điện năng tăng từ 4.252,49 lên 4.582,68 kWh, tương đương 7,76%. Khung 16–20 giờ chiếm 29,56% mức tăng.

### Dừng ứng dụng

Nhấn **Ctrl+C** trong cửa sổ chạy API, sau đó dừng ClickHouse và Mailpit. Docker giữ dữ liệu trong volume để dùng cho lần mở tiếp theo.

```powershell
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop clickhouse mailpit
```

## Kết quả kiểm chứng

- **Độ đúng của dữ liệu.** Cả 347.520 kỳ đo và 120 tổng điện năng theo công tơ và tháng đều khớp với phép tính độc lập từ CSV.
- **So sánh điện năng.** Trong 480 cặp tuần của 20 công tơ, 440 cặp đủ điều kiện khớp CSV ở cả tổng tuần và từng khung giờ. Hệ thống loại 40 cặp có ngày đổi giờ để tránh so sánh hai tuần có số kỳ hợp lệ khác nhau.
- **Hiệu năng.** Ở tải 500 bản tin/giây trên một máy và một phân vùng, trung vị độ trễ p95 qua ba lượt là 7,53 giây với Flink và ClickHouse, 1,42 giây với RisingWave. Phép đo tính từ lúc gửi bản tin đến khi truy vấn thấy kết quả. [Bảng kết quả thực nghiệm](research/week14/medians.csv)

Để chạy các kiểm thử Python và React từ thư mục gốc, dùng các lệnh sau.

```powershell
$py = '.\artifacts\research_runtime\Scripts\python.exe'
& $py -m unittest discover -s tests
& $py -m unittest discover -s producer/tests
pnpm --dir frontend test
```
