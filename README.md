# Smart Energy Streaming Platform

Đồ án cá nhân ngành Kỹ thuật dữ liệu của **Trần Võ Anh Khoa — MSSV 22133031**.

Tên đề tài đã chốt trong đề cương: **Xây dựng và đánh giá nền tảng xử lý dữ liệu điện năng gần thời gian thực phục vụ giám sát và phát hiện tiêu thụ bất thường**.

## Đọc trước khi tiếp tục dự án

**Bản ngày 14/12/2026.** Trên máy mới, làm theo [hướng dẫn cài đặt và nạp dữ liệu](research/week15/README.md#dựng-từ-bản-chốt-trên-máy-windows-mới). Sau khi nạp xong, dùng [lệnh mở ứng dụng và Mailpit](#chạy-ứng-dụng-với-hộp-thư-thử-trên-máy) để trình diễn cả ba chức năng. Tài khoản demo cần quyền xem MT_002 và MT_003.

Tập con gồm 347.520 số đo từ 20 công tơ trong sáu tháng đầu năm 2014. Nguồn [UCI ElectricityLoadDiagrams20112014](https://doi.org/10.24432/C58C86), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dự án chuyển bảng gốc thành từng dòng số đo và bổ sung thông tin chia tập, chất lượng ngày. [Quy trình chọn mẫu](research/week03/README.md).

### Bổ sung sau tuần 16

**So với tuần trước.** Mở công tơ MT_002, chọn **09/06 – 15/06** trong mục **So với tuần trước**. Bộ chọn này hoạt động riêng với bộ lọc ngày. Mỗi tuần tính từ thứ Hai đến hết Chủ nhật theo giờ nguồn UCI. Hai tuần đều đủ 672 kỳ, tổng tăng từ 4.252,49 lên 4.582,68 kWh. Khung 16–20 giờ tăng 97,62 kWh, chiếm 29,56% mức tăng cả tuần.

API `GET /meters/MT_002/weekly-comparison?week=2014-06-09` yêu cầu quyền xem công tơ. Khi thiếu kỳ, có ngày đổi giờ hoặc chỉ phát lại một ngày, ứng dụng giải thích lý do chưa so sánh được. Khi tuần trước bằng 0 kWh, ứng dụng hiển thị chênh lệch kWh và bỏ tỷ lệ phần trăm so với tuần trước.

Trong trang chi tiết công tơ, mục **Mức độ đầy đủ của số đo** hiển thị số kỳ đã nhận theo ngày. Bấm vào dòng thiếu hoặc đang chờ để xem từng giờ. Mỗi kỳ có giá trị 0 vẫn được ghi nhận. API đếm các mốc duy nhất và dùng watermark của lượt phát để xác định kỳ đã đóng. Ngày đổi giờ 30/03 và các ngày ngoài phạm vi của lượt demo được ghi riêng.

Khách hàng có thể chọn **Đăng ký**, nhập tên đăng nhập và email, sau đó mở thư để đặt mật khẩu. Liên kết dùng một lần, có hiệu lực 30 phút. Có thể dùng lại biểu mẫu đăng ký để yêu cầu thư mới sau một phút. Tài khoản mới bắt đầu với danh sách công tơ trống. Quản trị viên cấp quyền qua API hiện có.

#### Chạy ứng dụng với hộp thư thử trên máy

Chạy trong PowerShell tại thư mục dự án, sau khi đã chuẩn bị môi trường và dữ liệu theo hướng dẫn tuần 15. Giữ các biến môi trường trong cùng cửa sổ chạy API.

```powershell
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml up -d --wait --no-deps clickhouse mailpit
$py = '.\artifacts\research_runtime\Scripts\python.exe'
& $py -m api.manage setup
pnpm --dir frontend build
$env:ENERGY_SMTP_HOST = '127.0.0.1'
$env:ENERGY_SMTP_PORT = '1025'
$env:ENERGY_SMTP_MODE = 'local'
$env:ENERGY_MAIL_FROM = 'smart-energy@example.test'
$env:ENERGY_PUBLIC_ORIGIN = 'http://127.0.0.1:8000'
& $py -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Mở [ứng dụng](http://127.0.0.1:8000/ui/) để đăng ký, rồi mở [hộp thư thử Mailpit](http://127.0.0.1:8025/) trên cùng máy để xem thư. Sau buổi trình bày, dừng API bằng Ctrl+C, sau đó chạy `docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop clickhouse mailpit`.

#### Gửi thư tới địa chỉ email thật

Dùng máy chủ SMTP của hộp thư gửi. Trong môi trường của tiến trình API, đặt `ENERGY_SMTP_HOST`, `ENERGY_SMTP_PORT`, `ENERGY_SMTP_MODE` (`starttls` hoặc `ssl`), `ENERGY_MAIL_FROM` (địa chỉ gửi đã được nhà cung cấp cho phép), cùng `ENERGY_SMTP_USER` và `ENERGY_SMTP_PASSWORD` nếu máy chủ yêu cầu đăng nhập. Nhập thông tin xác thực qua cấu hình riêng trên máy hoặc kho bí mật của máy chủ. Đặt `ENERGY_PUBLIC_ORIGIN` thành địa chỉ HTTPS của ứng dụng mà khách hàng có thể mở từ thiết bị của họ. Khởi động lại API sau khi đổi cấu hình.

**Bản chốt ngày 06/12/2026.** Đã hoàn tất kế hoạch 16 tuần và kiểm thử cuối trên máy dự án. Để mở ứng dụng hoặc dựng từ bản mã nguồn, xem [hướng dẫn tái lập](research/week15/README.md). Để chuẩn bị trình bày, xem [kịch bản bảo vệ, video và bằng chứng chạy cuối](research/week16/README.md).

Tuần 14 đã hoàn thành 12 lượt so sánh Flink + ClickHouse với RisingWave trên cùng dữ liệu UCI. Ở tải 500 bản tin/giây, p95 trung vị lần lượt là 7,53 và 1,42 giây. [Báo cáo, biểu đồ và lệnh chạy lại tuần 14](research/week14/README.md).

Để trình bày giao diện, mở MT_003 ngày 01/06/2014, xem tám khoảng có công suất bằng 0, xác nhận một cảnh báo và đăng nhập lại để xem ghi chú. [Lệnh chạy, ảnh giao diện và kết quả tuần 13](research/week13/README.md).

Các mốc trước gồm [giao diện tuần 12](research/week12/README.md), [API và quyền công tơ tuần 11](research/week11/README.md), [Median/MAD tuần 10](research/week10/README.md) và [nghiệm thu tuần 5–9](research/RECHECK_20261106.md). Sinh viên tự triển khai và kiểm tra theo đề cương. [Hướng dẫn pipeline nghiên cứu](research/README.md).

1. Đọc README này để hiểu mã nguồn và cách chạy hiện tại.
2. Đọc [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) để nắm phạm vi, quyết định đã chốt và giới hạn nghiên cứu.
3. Đọc [PROGRESS.md](PROGRESS.md) để biết trạng thái, lộ trình 16 tuần và bước tiếp theo.
4. Kiểm tra `git status`, mã nguồn và cấu hình thực tế trước khi sửa. Khi hoàn thành một đợt làm việc, cập nhật tiến độ và bằng chứng kiểm thử.

**Ưu tiên dữ liệu UCI thật.** Bản `research` đọc tập UCI tuần 3, không gọi `generate_sample_data.py`. Tuần 9 chèn tình huống có nhãn trên **bản sao**, không sửa dữ liệu gốc. Median/MAD đã có bản ngoại tuyến ở tuần 10; FastAPI đọc dữ liệu thật ở tuần 11 và UI React đã kết nối API ở tuần 12.

### Tuần 12: giao diện đã hoàn thành

- Có đăng nhập/đăng xuất, tổng quan điện năng, biểu đồ và bảng chi tiết theo công tơ/ngày. Khách hàng chỉ đọc công tơ được cấp; xử lý hết phiên, thu hồi quyền, lỗi kết nối và chưa có công tơ.
- [Hướng dẫn chạy và báo cáo tuần 12](research/week12/README.md). Build bằng `pnpm --dir frontend build` trước khi khởi động FastAPI; giao diện ở `http://127.0.0.1:8000/ui/`. Không có mật khẩu mặc định; tạo tài khoản bằng CLI tuần 11.
- Trình duyệt và HTTP thật đã kiểm tra ngày 11/11: 120 nhóm công tơ/tháng khớp UCI, UI tải đủ 2.976 số đo tháng 1. Ngày 15/11: 101/101 kiểm thử cục bộ đạt, build thành công, hoàn thiện báo cáo. [Bằng chứng nghiệm thu](research/week12/completion.json).
- Hiện nghiệm thu local, chưa deploy Internet. UI/API đã là web app; triển khai lên máy chủ là phần bổ sung cần cấu hình hạ tầng, HTTPS và dữ liệu bền vững. Xem phạm vi trong báo cáo tuần 12.
- Tuần 13 bổ sung cảnh báo và ghi chú. Tuần 14 thực nghiệm, tuần 15 tổng hợp kết quả và tuần 16 chốt bản bảo vệ.

### Kết quả tuần 11 và cách chạy API

- Đã có đăng nhập, đăng xuất, quyền xem công tơ; quản trị cấp/thu hồi quyền, khách hàng không tự đổi quyền. Mật khẩu băm Argon2id, phiên 30 phút, quyền kiểm tra tại máy chủ ở mọi API dữ liệu.
- API chỉ đọc view của `fl-full-v1` trong ClickHouse. 120/120 nhóm công tơ/tháng khớp UCI, 192 số đo qua 6 trang khớp nguồn; truy cập chéo công tơ bị chặn. 78 bài kiểm thử cục bộ và 12 nhóm kiểm tra HTTP/ClickHouse đạt.
- [Lệnh cài, tạo tài khoản, chạy API và demo từng bước](research/week11/README.md#cách-chạy-trên-máy-hiện-tại). Không có mật khẩu mặc định. Chạy `python -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log` trong môi trường đã cài `api/requirements.txt`, sau khi setup theo hướng dẫn; trang thử tại `http://127.0.0.1:8000/docs`.
- Đợt kiểm tra tuần 11 dùng kết quả streaming đã lưu; không phát lại toàn pipeline hoặc đưa Median/MAD lên API. Giao diện tuần 12 nay đã hoàn thành như mục trên.

### Kết quả tuần 10

- Model học từ 206.580 số đo train hợp lệ, 480 nhóm công tơ/giờ. Chọn k = 8 trên validation, khóa trước test; baseline giữ nguyên tuần 9.
- Test: cảnh báo ngoài vùng chèn 29.419 → 60; điểm bất thường phát hiện 217/260 → 109/260. F1 sự kiện tăng 4,41% → 61,54%, nhưng recall điểm giảm mạnh. Không kết luận phương pháp mới thắng mọi mặt.
- 56 bài kiểm thử đạt; model và kết quả chấm tái lập được, có checksum. [Báo cáo, giới hạn và lệnh chạy](research/week10/README.md).
- Bản này chưa xuất cảnh báo từ Flink/RisingWave và chưa nối cảnh báo vào API/UI. API số đo đã thực hiện ở tuần 11 như mục trên; không tự điều chỉnh k sau khi thấy test.

### Bản nghiên cứu hiện tại

- [Nghiệm thu tuần 5–9](research/RECHECK_20261106.md), [bằng chứng từng lượt](research/completion_20261106.json).
- [Tuần 8: protocol và pilot](research/week08/README.md); [tuần 9: nhãn thử nghiệm và baseline](research/week09/README.md).
- Dùng `compose.research.yaml` với project `smart-energy-research`. `scripts/research_services.py` bật một nhánh và dừng nhánh còn lại để giảm RAM. Lệnh cụ thể ở [hướng dẫn](research/README.md).
- Flink DataStream và RisingWave SQL dùng cùng mốc chốt logic theo thứ tự Kafka. Đây không phải benchmark watermark native. Một partition, ID từ bộ chuẩn hóa; các giới hạn được ghi rõ trong báo cáo.
- Demo mặc định và dashboard Grafana cũ vẫn giữ nguyên, không tự đọc bảng `research`. Không dùng lệnh demo sinh dữ liệu mẫu cho phần thực nghiệm UCI.
- Tuần 10 có module Median/MAD ngoại tuyến, tuần 11 có API và tuần 12 có UI đọc dữ liệu. Chưa nối cảnh báo vào UI hoặc chạy thực nghiệm chính thức tuần 14.

Các mục tuần 2–7 dưới đây là **lịch sử các lần bàn giao trước**. Những điểm khi đó còn thiếu đã được kiểm tra bổ sung ở báo cáo 06/11; không dùng phần lịch sử để suy ra trạng thái hiện tại.

### Sản phẩm tuần 6–7

- [Báo cáo tuần 6](research/week06/README.md): đo độ trễ và tài nguyên của nhánh Flink–ClickHouse, thử khởi động lại ClickHouse giữa lúc phát dữ liệu. Cả hai lượt đều cho 1.920/1.920 cửa sổ đúng; p95 lần bình thường 7.440 ms, lần restart 49.691 ms. Chỉ là một lượt mỗi cấu hình, chưa phải benchmark chính thức.
- [Báo cáo tuần 7](research/week07/README.md): dựng RisingWave v2.8.2 đọc cùng topic Redpanda và gộp cửa sổ 15 phút. Đã phát 1.960 bản tin và đối chiếu 1.920/1.920 cửa sổ đúng với cùng tham chiếu ngoại tuyến. Chưa so sánh độ trễ trực tiếp vì hai nhánh chưa có mốc quan sát tương đương.
- Chạy riêng từng profile để tránh quá tải RAM; các lệnh tái lập và giới hạn nằm trong báo cáo mỗi tuần. Kịch bản trùng/trễ/xung đột vẫn chưa được chứng minh end-to-end.

### Sản phẩm tuần 5

- [Báo cáo, lệnh chạy lại và giới hạn tuần 5](research/week05/README.md). Nhánh `v2` dùng trực tiếp tập UCI sáu tháng đã chuẩn bị ở tuần 3, không sinh số đo giả và không đổi pipeline demo `v1`.
- Mẫu 160 số đo và toàn bộ 347.520 số đo đã qua Redpanda → Flink → ClickHouse; lần lượt khớp 160/160 và 347.520/347.520 kết quả tính độc lập. Xem bằng chứng và giới hạn trong báo cáo tuần 5.
- Đã thêm script chuẩn bị lịch phát, producer v2, hai job SQL, bảng ClickHouse và công cụ đối chiếu. Chưa thử trùng/trễ/xung đột trên hệ thống thật; xem giới hạn trong báo cáo.

### Sản phẩm tuần 4

- [Báo cáo tuần 4 và sơ đồ](research/week04/README.md), [quy tắc dữ liệu/thời gian](research/week04/DATA_CONTRACT.md), [cách phát lại](research/week04/REPLAY_PROTOCOL.md).
- [Cấu hình cố định](research/week04/replay_plan.json), [bằng chứng kiểm tra](research/week04/verification.json): kiểm đủ 347.520 dòng và ID; bảy kịch bản nhỏ dùng 160 số đo; 32 bài kiểm thử cục bộ đạt.
- Giữ giờ nguồn, dùng trục mô phỏng riêng, giữ 1.920 số đo ngày đổi giờ để thử pipeline nhưng loại khỏi đánh giá tiêu thụ thông thường. Giữ nguyên các phần train/validation/test.
- Chạy `python scripts/plan_replay_week04.py` để tái tạo bộ thử tại `artifacts/week04/`; không cần Docker. Đã chạy hai lần với checksum giống nhau.
- Hợp đồng v2 đã được nối vào nhánh Docker riêng ở tuần 5; bản demo v1 và `.env` vẫn giữ nguyên. Các kịch bản trùng/trễ của tuần 4 chưa được chứng minh end-to-end.

### Sản phẩm tuần 3

- [Báo cáo dữ liệu tuần 3](research/week03/README.md): kiểm kê UCI, checksum, chất lượng và phương án chọn mẫu.
- [Từ điển dữ liệu và DST](research/week03/DATA_DICTIONARY.md), [kế hoạch chọn mẫu](research/week03/selection_plan.json).
- [Thống kê nguồn](research/week03/data_audit.json) và [đối chiếu độc lập](research/week03/verification.json).
- Đã tạo `artifacts/week03/uci_2014_h1_20meters.csv`: sáu tháng đầu 2014, 20 công tơ, 347.520 số đo. Giữ nhãn giờ gốc, chia 60/20/20 và gắn cờ DST; **chưa đưa vào producer** để tránh diễn giải sai timezone.

Tái lập ngoại tuyến: `python scripts/audit_uci_week03.py`, sau đó `python scripts/verify_uci_week03.py`. Cần Python có dữ liệu múi giờ `Europe/Lisbon`; không cần Docker. File lớn thuộc `artifacts/` không đưa vào Git. Nhánh v2 tuần 5 đọc tập này qua lịch phát riêng; không cần đổi `.env` của bản demo.

### Sản phẩm tuần 2

- [Báo cáo khảo sát tuần 2](research/week02/README.md): kết quả, đối chiếu mã nguồn và checklist bàn giao.
- [Bảng khảo sát 10 nguồn](research/week02/LITERATURE_REVIEW.md): tài liệu kỹ thuật, thống kê và hai bài nghiên cứu.
- [Ma trận framework và thiết kế đánh giá](research/week02/FRAMEWORK_AND_EVALUATION.md): câu hỏi nghiên cứu, chỉ số, kịch bản và các quyết định cần chốt trước thực nghiệm.

Tuần 2 chỉ khảo sát và viết tài liệu, chưa cài RisingWave hoặc chạy benchmark. Sản phẩm dữ liệu tiếp nối đã được thực hiện ở tuần 3, xem phía trên.

## Bản nền hiện tại

Hệ thống phát lại dữ liệu công tơ 15 phút vào Redpanda, xử lý event time bằng Apache Flink, lưu lớp phục vụ phân tích trong ClickHouse và hiển thị dashboard gần thời gian thực bằng Grafana.

## Kiến trúc

```text
CSV/UCI -> Python replay + fault injection -> Redpanda
                                             |
                                             v
                                       Apache Flink
                                validation / dedup / window
                                  |          |          |
                                valid      15m agg      DLQ
                                  \          |          /
                                   ClickHouse Kafka Engine
                                             |
                                             v
                                          Grafana
```

Dự án tập trung vào dữ liệu chuỗi thời gian và xử lý luồng phục vụ giám sát điện năng.

## Chức năng đã triển khai

- Producer Python đọc CSV dạng dài hoặc file UCI dạng rộng.
- Fault injection có seed: duplicate, late, invalid và anomaly.
- Redpanda single-node cùng Console và Schema Registry.
- Flink SQL kiểm tra schema/business rule, dedup theo `event_id`, xử lý watermark 5 phút và tổng hợp cửa sổ 15 phút.
- DLQ cho bản ghi không hợp lệ.
- ClickHouse Kafka Engine và materialized view để nạp dữ liệu liên tục.
- `ReplacingMergeTree` cho bản ghi upsert/dedup ở serving layer.
- Dashboard Grafana được provision tự động.
- Unit test, contract test, Docker Compose validation và script smoke test.

## Yêu cầu

- Docker Desktop và Docker Compose v2.
- Tối thiểu 4 GB RAM trống; khuyến nghị 8 GB RAM trống.
- Python 3.10 trở lên để chạy test/generate data bên ngoài container.
- Các cổng trống: `3000`, `8080`, `8081`, `8123`, `9000`, `18081`, `18082`, `19092`, `19644`.

## Chạy nhanh

Clone repository và mở PowerShell trong thư mục dự án:

```powershell
git clone https://github.com/raphaelkzz/Smart-Energy-Streaming-Platform.git
Set-Location Smart-Energy-Streaming-Platform
```

Khởi tạo cấu hình nếu chưa có, giữ nguyên `.env` đang dùng:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Trong `.env`, đặt nguồn UCI đã chuẩn bị:

```dotenv
PRODUCER_SOURCE=/data/uci_meter_readings.csv
```

File `data/uci_meter_readings.csv` hiện có trong repository là tập con 7 ngày, 20 công tơ. Để tạo lại từ nguồn tải, xem phần dữ liệu UCI bên dưới. Kiểm tra file rồi chạy:

```powershell
Test-Path data/uci_meter_readings.csv
docker compose build producer jobmanager
docker compose up -d --no-build
```

**Lưu ý cấu hình:** `.env.example` và giá trị dự phòng trong `compose.yaml` vẫn trỏ tới `/data/sample_meter_readings.csv`. Phải đặt `PRODUCER_SOURCE` như trên; việc cập nhật tài liệu chưa thay đổi các giá trị mặc định đó. Các tỷ lệ fault injection mặc định khác 0, vì vậy lần chạy này có chèn lỗi và bất thường lên dữ liệu thật.

Để khảo sát dữ liệu nguyên bản không chèn tình huống, đặt cả bốn biến `PRODUCER_DUPLICATE_RATE`, `PRODUCER_LATE_RATE`, `PRODUCER_INVALID_RATE`, `PRODUCER_ANOMALY_RATE` bằng `0` trước khi khởi động. Dữ liệu đã có trong volume không tự bị xóa khi đổi cấu hình; không trộn các lần chạy để báo cáo một thí nghiệm sạch.

Chỉ khi muốn thử bằng **dữ liệu tự sinh**, dùng script sau và chọn nguồn mẫu trong `.env`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
```

Script này luôn tạo file mẫu nhưng không ghi đè `.env` đã tồn tại; nguồn producer vẫn phụ thuộc `.env`. Không dùng việc chạy script này làm bằng chứng đã chạy UCI.

Lần đầu Docker cần tải image và plugin Grafana nên có thể mất vài phút. Kiểm tra trạng thái:

```powershell
docker compose ps
docker compose logs -f --tail=200
powershell -ExecutionPolicy Bypass -File scripts/verify_stack.ps1
```

## Giao diện

| Dịch vụ | URL | Tài khoản |
|---|---|---|
| Grafana | http://localhost:3000 | `admin / admin` |
| Redpanda Console | http://localhost:8080 | Không yêu cầu |
| Flink Dashboard | http://localhost:8081 | Không yêu cầu |
| ClickHouse HTTP | http://localhost:8123 | `energy / energy_dev_password` |

Dashboard nằm trong thư mục **Smart Energy / Smart Energy Streaming Overview**.

## Luồng dữ liệu

### Raw event

```json
{
  "event_id": "sha256...",
  "meter_id": "MT_001",
  "event_time_ms": 1787529600000,
  "produced_at_ms": 1787738400000,
  "power_kw": 2.41,
  "source": "replay",
  "schema_version": 1,
  "injection_flags": []
}
```

- `event_time_ms`: thời điểm số đo xảy ra, dùng cho window và watermark.
- `produced_at_ms`: thời điểm phát lại, dùng để đánh giá độ trễ.
- `event_id`: SHA-256 từ `meter_id`, event time và schema version.
- Kafka key là `meter_id`, giữ thứ tự tương đối của một công tơ trong cùng partition.

### Topic

| Topic | Vai trò |
|---|---|
| `energy.meter.raw.v1` | Dữ liệu producer chưa kiểm tra |
| `energy.meter.valid.v1` | Dữ liệu hợp lệ và upsert theo event ID |
| `energy.meter.15m.v1` | Kết quả tổng hợp 15 phút |
| `energy.dlq.v1` | Dữ liệu không đạt quy tắc chất lượng |

### Quy tắc chất lượng

- Bắt buộc có event ID, meter ID, event time và produced time.
- `power_kw` phải nằm trong `[0, 1000]`.
- Chỉ chấp nhận `schema_version = 1`.
- Trùng `event_id` được giữ theo sự kiện có `produced_at_ms` sớm nhất.
- Watermark được tính bằng thời gian sự kiện trừ 5 phút; không phải cam kết mọi bản ghi trễ dưới 5 phút đều được giữ. Cần kiểm chứng theo tiến độ watermark và thời điểm đóng cửa sổ.

Năng lượng 15 phút được tính bằng `average_power_kw * 0.25`. Bản demo gắn cờ bất thường khi công suất cực đại của cửa sổ từ 50 kW trở lên hoặc giá trị nhỏ nhất bằng 0. Đây là baseline kỹ thuật, chưa được xác nhận phù hợp với công tơ thực tế. Không mặc định giá trị 0 là sự cố. Median/MAD là phần sẽ triển khai và đánh giá.

## Chuẩn bị dữ liệu UCI từ nguồn gốc

Dữ liệu mẫu tự sinh gồm 1.536 bản ghi từ 8 công tơ trong 2 ngày, chỉ dành cho kiểm thử nhanh. Nguồn chính của đề tài là `ElectricityLoadDiagrams20112014`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/download_uci.ps1
```

Sau khi giải nén, chạy producer với file TXT được tìm thấy:

```powershell
python producer/prepare_uci_subset.py `
  --source data/raw/uci-electricity/LD2011_2014.txt `
  --output data/uci_meter_readings.csv `
  --days 7 --meters 20 --max-power-kw 50 --min-nonzero-ratio 0.95

# Trong .env: PRODUCER_SOURCE=/data/uci_meter_readings.csv
docker compose build producer jobmanager
docker compose up -d --no-build
```

Nguồn: [UCI ElectricityLoadDiagrams20112014](https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014).

Script chọn phần cuối dữ liệu, lọc công tơ theo công suất tối đa và tỷ lệ khác 0. Tập con 7 ngày phục vụ kiểm tra pipeline, không đại diện toàn bộ dữ liệu. Khi mở rộng nghiên cứu lên 6 tháng, cần thiết kế lại cách chọn mẫu và chia thời gian để tránh dùng tập kiểm tra lựa chọn công tơ hoặc hiệu chỉnh ngưỡng.

## Kết quả kiểm chứng end-to-end

Theo kết quả đã ghi nhận trong README trước đợt cập nhật tài liệu, lần chạy sạch ngày 28/08/2026 dùng 20 công tơ trong 7 ngày cuối của UCI, tốc độ 500 sự kiện/giây và fault injection có seed cố định. **Đây là kết quả lịch sử, chưa chạy xác minh lại ngày 10/09/2026**, không phải bằng chứng hệ thống hiện đang chạy.

| Chỉ số | Kết quả |
|---|---:|
| Bản ghi nguồn | 13.440 |
| Message producer gửi, gồm bản sao | 13.738 |
| Bản ghi hợp lệ trong ClickHouse | 13.311 |
| Bản ghi bị loại vào DLQ | 130 |
| Cửa sổ tổng hợp 15 phút | 12.468 |
| Cửa sổ bất thường | 291 |
| Tổng năng lượng cửa sổ | 48.822,29 kWh |
| Độ trễ nạp trung bình / p95 | 4,16 giây / 7,38 giây |
| Flink jobs | 2 RUNNING |
| Checkpoint quan sát | 19 thành công, 0 lỗi |

Dashboard `Smart Energy Streaming Overview` và datasource ClickHouse đều đã được kiểm tra qua Grafana API.

Các chỉ số trên chưa thay thế đánh giá độ đúng hoặc chất lượng phát hiện bất thường. Chênh lệch số bản ghi/cửa sổ, quy tắc dedup, dữ liệu trễ và cửa sổ cuối cần đối chiếu bằng kết quả ngoại tuyến ở lần thực nghiệm tiếp theo.

## Kiểm thử

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_tests.ps1
```

Kiểm thử gồm:

- Đọc CSV dài và UCI wide-format có dấu phẩy thập phân.
- Event ID ổn định và công thức kWh.
- Quy tắc dữ liệu âm.
- Fault injection xác định bằng seed.
- Topic contract nhất quán giữa Compose, Flink và ClickHouse.
- Dashboard JSON hợp lệ.
- Docker image được pin version.

## Truy vấn mẫu

```sql
SELECT * FROM smart_energy.v_daily_energy
ORDER BY energy_date DESC, total_energy_kwh DESC;

SELECT * FROM smart_energy.v_anomaly_events
ORDER BY window_start DESC;

SELECT rejection_reason, count()
FROM smart_energy.data_quality_rejects
GROUP BY rejection_reason;
```

## Dừng và làm sạch

Giữ lại dữ liệu:

```powershell
docker compose down
```

Xóa toàn bộ volume demo và chạy lại từ đầu:

```powershell
docker compose down --volumes
```

Lệnh thứ hai xóa dữ liệu Redpanda, ClickHouse, checkpoint Flink và cấu hình Grafana trong volume Docker.

Không chạy lệnh xóa volume nếu chưa chấp nhận mất dữ liệu của các lần chạy cũ. Thực hiện lệnh Compose trong thư mục chứa `compose.yaml`. Không tự tắt toàn bộ WSL để dừng riêng dự án vì có thể ảnh hưởng công việc khác.

## Giới hạn của bản MVP

- Chưa dùng vị trí địa lý hoặc thời tiết vì dữ liệu UCI không cung cấp tọa độ từng khách hàng.
- Thời gian UCI không kèm timezone; prototype diễn giải timestamp nguồn theo UTC để kết quả tái lập. Bản nghiên cứu đầy đủ cần xử lý `Europe/Lisbon` và DST riêng.
- Anomaly rule hiện là threshold dễ kiểm chứng; Median/MAD theo meter, weekday và 15-minute slot là bước tiếp theo.
- Môi trường single-node chỉ dùng cho học tập và demo, không phải cấu hình production.

## Tài liệu tham khảo kỹ thuật

- [Apache Flink: event time và watermarks](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/table/concepts/time_attributes/)
- [Redpanda Self-Managed quickstart](https://docs.redpanda.com/streaming/current/get-started/quick-start/)
- [ClickHouse Kafka table engine](https://clickhouse.com/docs/reference/engines/table-engines/integrations/kafka)
- [Grafana ClickHouse data source](https://grafana.com/docs/plugins/grafana-clickhouse-datasource/latest/configure/)
