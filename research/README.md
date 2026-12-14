# Chạy bản nghiên cứu bổ sung tuần 5–9

Bản `research` giữ riêng với demo `v1` và thử nghiệm SQL `v2` cũ. Không đổi `.env`, dữ liệu UCI nguồn hoặc kết quả lịch sử. Hai kiến trúc dùng chung hợp đồng tuần 4 và cùng bộ đối chiếu độc lập.

## Chuẩn bị

Chạy từ thư mục gốc bằng PowerShell, Docker Desktop đang hoạt động. Dừng stack cũ nếu đang chiếm các cổng 19092, 8081, 8123, 4566. Chỉ chạy một nhánh nghiên cứu tại một thời điểm; máy này có RAM 16 GB. Không dùng `down --volumes`.

```powershell
python -m venv artifacts/research_runtime
.\artifacts\research_runtime\Scripts\python.exe -m pip install -r scripts/research_requirements.txt
# Cần image cơ sở đã build từ Dockerfile dự án.
docker compose build jobmanager
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml build jobmanager
```

Cần `artifacts/week03/uci_2014_h1_20meters.csv` có SHA-256 đã khóa ở tuần 3. Nếu chưa có, dùng quy trình tải UCI và `scripts/audit_uci_week03.py` trong báo cáo tuần 3. Không thay bằng dữ liệu ngẫu nhiên.

## Chạy một nhánh và kiểm tra

```powershell
.\artifacts\research_runtime\Scripts\python.exe scripts/research_services.py flink
.\artifacts\research_runtime\Scripts\python.exe scripts/research_runner.py --engine flink --scenario C0_ordered --run-id lan-moi-001

# Lệnh này dừng Flink/ClickHouse trước khi bật RisingWave.
.\artifacts\research_runtime\Scripts\python.exe scripts/research_services.py risingwave
.\artifacts\research_runtime\Scripts\python.exe scripts/research_runner.py --engine risingwave --scenario C1_duplicate --run-id lan-moi-002
```

Đổi `run-id` cho mỗi lần mới. Script không ghi đè kết quả cũ. Tám ca: `C0_ordered`, `C1_duplicate`, `C1_conflict`, `C2_open_window`, `C2_closed_window`, `C3_no_tail`, `C4_invalid`, `C4_json`. Bản tin đuôi không phải số đo và không tính vào điện năng.

Toàn bộ UCI: dùng nhánh Flink rồi chạy `python scripts/research_full.py --run-id uci-day-du-moi --rate 2000 --timeout 600` bằng Python trong venv trên. Script dùng SQLite cho tham chiếu và đối chiếu từng công tơ để giảm RAM. Phép thử gián đoạn dùng `research_runner.py --intervals 96 --rate 50 --fault taskmanager --timeout 240`; có thể thay bằng `clickhouse`, `redpanda` hoặc `risingwave` đúng nhánh. Restart được thực hiện sau 10 giây. Đây là thao tác trên project nghiên cứu riêng.

## Tuần 8 và tuần 9

`research/week08/PROTOCOL.md` khóa tải, cỡ mẫu, phép đo, thứ tự và giới hạn trước pilot. `scripts/research_pilot.py` chạy/tiếp tục các lượt chưa có kết quả; không chạy song song với lượt thử khác. Muốn làm thí nghiệm độc lập mới, dùng namespace run-id mới và ghi protocol mới, không xóa kết quả cũ để làm lại.

```powershell
.\artifacts\research_runtime\Scripts\python.exe scripts/anomalies_week09.py
.\artifacts\research_runtime\Scripts\python.exe scripts/research_runner.py --engine risingwave --scenario A_labeled --run-id nhan-moi-001
```

Lệnh tạo nhãn ghi **bản sao** tại `artifacts/week09/uci_labeled.csv`. Giữ nguyên train, cột thời gian/split/công tơ và ngày DST. Dùng train để chọn mức nền và giờ tải thấp, seed cố định. Ngưỡng cảnh báo vẫn là ≥50 kW hoặc bằng 0, không chỉnh để làm điểm test đẹp hơn. Kết quả chỉ áp dụng cho kịch bản chèn nhãn.

## Thiết kế và giới hạn bắt buộc ghi trong báo cáo

- Bản này dùng **mốc chốt logic từng lần phát**, không dùng watermark timer gốc. Flink triển khai `KeyedProcessFunction`, RisingWave triển khai SQL với thứ tự offset. Đây là thay đổi có chủ đích để hai nhánh cùng ngữ nghĩa kiểm thử; không gọi kết quả là benchmark watermark gốc.
- Một partition, một số đo/công tơ/15 phút. ID và tọa độ thời gian do bộ chuẩn hóa UCI tạo. Ca xung đột đổi công suất, không đổi danh tính/thời gian. Chưa nghiệm thu đầu vào tùy ý thay ID cho cùng khoảng, đổi thời gian dưới cùng ID, hoặc bytes không phải UTF-8.
- Flink checkpoint lưu state/offset; Kafka sink là **at-least-once**. ClickHouse `FINAL` theo khóa ổn định cho kết quả logic duy nhất, không chứng minh mọi chặng vật lý exactly-once. Audit lưu offset và lý do, payload gốc còn trong topic/lịch phát để truy vết.
- RisingWave có volume `/root/.risingwave`; giữ qua restart. Chưa thử mất điện/hỏng đĩa, nhiều máy hoặc HA.
- Trạng thái dedup/lịch sử giữ lại theo run-id, chưa có chính sách TTL cho vận hành lâu dài. Không coi prototype này là dịch vụ production.
- Dashboard Grafana cũ đọc bảng demo, chưa tự hiển thị bảng `research`; UI/API theo kế hoạch tuần 11–13.

## Dừng và kiểm thử cục bộ

```powershell
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml --profile research --profile week07 stop
.\artifacts\research_runtime\Scripts\python.exe -m unittest discover -s tests
.\artifacts\research_runtime\Scripts\python.exe -m unittest discover -s producer/tests
```

Kết quả chi tiết: `artifacts/research/<run-id>.result.json`, lịch phát, oracle, từng lần query và mẫu CPU/RAM. Các tệp lớn không đưa vào Git; bản tóm tắt nghiệm thu trong `research/` có thể kiểm tra cùng mã nguồn. Dừng container không bảo đảm Windows trả ngay toàn bộ RAM WSL; không tự `wsl --shutdown` khi có công việc khác.

## Tài liệu kỹ thuật đối chiếu

[Flink ProcessFunction 1.20](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/learn-flink/event_driven/), [RisingWave JavaScript UDF](https://docs.risingwave.com/sql/udfs/use-udfs-in-javascript), [Kafka source và metadata](https://docs.risingwave.com/ingestion/sources/kafka). Cú pháp đã chạy trên image được ghi digest trong môi trường; không suy ngữ nghĩa phiên bản chỉ từ tài liệu online. Cấu hình bộ nhớ đối chiếu [mã compactor v2.8.2](https://github.com/risingwavelabs/risingwave/blob/v2.8.2/src/storage/compactor/src/server.rs) và [single-node v2.8.2](https://github.com/risingwavelabs/risingwave/blob/v2.8.2/src/cmd_all/src/single_node.rs).
