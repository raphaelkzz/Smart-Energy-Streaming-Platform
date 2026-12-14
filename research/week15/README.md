# Tuần 15 — Kết luận và hướng dẫn tái lập

**Hoàn tất ngày 06/12/2026.** Tại 500 bản tin/giây, trung vị p95 của ba lượt là 7,531 giây với Flink + ClickHouse và 1,422 giây với RisingWave. Tốc độ nhìn thấy kết quả tương ứng là 364,36 và 480 khoảng/giây. Mỗi lượt đều xử lý đủ 7.680 khoảng. Trên cùng máy, nhánh RisingWave cho người đọc thấy kết quả sớm hơn. Kết luận giới hạn ở cấu hình một partition và hai mức tải trong [quy trình đo](../week14/PROTOCOL.md). Số liệu không đo trực tiếp độ trễ trình duyệt hay thời gian từ một công tơ vật lý.

Trong phép đánh giá cảnh báo, ngưỡng Median/MAD giảm số điểm cảnh báo ngoài vùng chèn từ 29.419 xuống 60 và nhận diện đúng 36/60 đợt. Tuy nhiên, chỉ 109/260 điểm chèn được phát hiện, so với 217/260 điểm của ngưỡng chung. Vì vậy màn hình cho phép người dùng xem lại từng khoảng và ghi nhận xét. [Kết quả theo điểm và theo sự kiện](../week10/README.md).

## Trình bày trên máy hiện tại

Mở Docker Desktop. Trong PowerShell tại thư mục gốc, chạy các lệnh sau. Dữ liệu sáu tháng đã có trong volume nghiên cứu. Phần trình bày chỉ cần ClickHouse, API và giao diện đã build.

```powershell
$py = '.\artifacts\research_runtime\Scripts\python.exe'
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml up -d --wait --no-deps clickhouse
& $py -m api.manage setup
pnpm --dir frontend build
& $py -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Mở [ứng dụng](http://127.0.0.1:8000/ui/). Nếu chưa có tài khoản xem MT_003, mở một PowerShell khác trong thư mục dự án và chạy `& .\artifacts\research_runtime\Scripts\python.exe -m api.manage create-user demo16 --meters MT_003`. Lệnh hỏi mật khẩu riêng của người sử dụng. Chọn **01/06/2014** cho cả hai ô ngày, bấm **Xem dữ liệu**, mở **MT_003** rồi **Xem cảnh báo**. Có 96 số đo, tám khoảng ghi 0 kW từ 01:00 đến 02:45. Khi xong, nhấn Ctrl+C ở cửa sổ API và chạy `docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop clickhouse`.

## Dựng từ bản chốt trên máy Windows mới

Giải nén gói mã nguồn vào thư mục có quyền ghi. Cần Docker Desktop dùng Linux containers, Python 3.10+, Node.js tương thích Vite và pnpm. Lần cài đầu cần mạng để lấy thư viện và image. Gói có sẵn tập con UCI và tệp dự đoán tuần 10. Nguồn ElectricityLoadDiagrams20112014 do UCI phân phối theo CC BY 4.0, DOI 10.24432/C58C86. Tập con đã chọn 20 công tơ, đổi bố cục thành từng số đo và thêm nhãn thời gian, tập dữ liệu và cờ ngày đổi giờ. [Quy tắc và cách tạo lại từ nguồn](../week03/README.md).

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -m venv artifacts/research_runtime
$py = '.\artifacts\research_runtime\Scripts\python.exe'
& $py -m pip install -r scripts/research_requirements.txt -r api/requirements.txt
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend build
docker compose build jobmanager
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml build jobmanager
& $py scripts/research_services.py flink
& $py scripts/research_full.py --run-id fl-full-v1 --rate 2000 --timeout 600
& $py -m api.manage setup
& $py -m api.manage create-user demo16 --meters MT_002 MT_003
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop jobmanager taskmanager redpanda
& $py -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Mã `fl-full-v1` là nguồn sáu tháng của API mặc định. Bước nạp này dành cho kho dữ liệu mới và dùng một lần. Trên máy đã có volume với kết quả đó, dùng mục trình bày ở trên. Đợt cuối đã kiểm tra trực tiếp máy dự án có sẵn dữ liệu; quy trình cài từ đầu chưa được diễn tập trên một máy Windows trắng.

## Tái lập phép so sánh

Trên máy dự án, chạy `python scripts/report_week14.py w14-20261127a --out artifacts/reports/kiem-tra` bằng Python có Matplotlib. Lệnh tính lại các chỉ số từ lịch phát và các mốc quan sát đã lưu. Ngày 06/12, tệp trung vị tái tạo có SHA-256 `5b85c1a313f11ecae4b1f31bca658a98ed9839c8087dd0f427a02133408db0cb`, trùng tệp công bố. Trong gói mã nguồn, có thể xem ngay [nhật ký đã nén](../week14/observations.zip) và [bảng từng lượt](../week14/runs.csv). Muốn tạo bộ nhật ký đầy đủ của một đợt mới, chạy theo [hướng dẫn benchmark](../week14/README.md) với mã mới và dừng dịch vụ trình diễn trước khi đo.
