# Báo cáo tuần 7 — Nhánh đối chiếu RisingWave

**Bổ sung ngày 06/11/2026:** xem [nghiệm thu mới](../RECHECK_20261106.md) và [bản research](../README.md). Nhánh mới có xử lý trùng/trễ/lỗi, volume, restart và cùng mốc chốt logic với Flink. Nội dung dưới đây giữ lịch sử thử nghiệm SQL watermark native ngày 18/10, không phải trạng thái mới nhất.

Ngày chạy: 18/10/2026. Đã dựng nhánh thử `Redpanda → RisingWave` tách khỏi Flink–ClickHouse trong Compose profile `week07`. RisingWave v2.8.2 đọc topic UCI `energy.meter.raw.v2`, dùng watermark 5 phút, đóng cửa sổ 15 phút rồi tạo materialized view. SQL nằm ở `risingwave/sql/week07.sql`; `scripts/verify_week07.py` đối chiếu từng cửa sổ với cùng phép tính ngoại tuyến của tuần 5. Đây là **đối chiếu phép gộp trên lịch chuẩn**, chưa phải bản thay thế đầy đủ của pipeline Flink (chưa có DLQ, khử trùng và sink ClickHouse).

## Kết quả đã chạy

- Dùng đúng 96 mốc × 20 công tơ của tuần 6, thêm 40 bản tin đuôi; SHA-256 file tham chiếu trùng tuần 6: `a9c92db0699ed3b945aa3f54d7e6e3c918f71ccba6a1c147f7d13d4ff3c93308`.
- Producer xác nhận 1.960 bản tin trong 19,601 giây ở tốc độ đặt 100 bản tin/giây. RisingWave cho **1.920/1.920 cửa sổ**, thiếu/thừa 0, sai vượt ngưỡng 0, sai khác số học lớn nhất `1E-14`. [Bằng chứng](verification.json).
- 9 mẫu `docker stats` trong lượt phát cho Redpanda + RisingWave: tổng RAM container cao nhất 507,5 MiB, tổng CPU container cao nhất 22,1%. Chưa gồm producer, Docker Desktop/WSL hoặc hệ điều hành; không dùng số này để tuyên bố RisingWave nhẹ hơn nhánh trước vì thành phần, vòng đời dữ liệu và cách đo chưa đồng nhất.
- RisingWave báo `EMIT ON WINDOW CLOSE` là tính năng thử nghiệm trong bản v2.8.2. Cần giữ rủi ro thay đổi ngữ nghĩa/phiên bản ở báo cáo nghiên cứu. Lần đầu đặt giới hạn RAM container 3 GiB khiến tiến trình không khởi động do ngưỡng bộ nhớ nội bộ cho compactor; đã bỏ giới hạn RAM riêng, giới hạn 4 CPU và khởi động thành công. Không coi đây là yêu cầu phần cứng tối thiểu chung.

Tài liệu kỹ thuật đối chiếu: [watermark](https://docs.risingwave.com/processing/watermarks) và [xuất kết quả khi cửa sổ đóng](https://docs.risingwave.com/processing/emit-on-window-close). Cú pháp và cảnh báo thực tế đã được kiểm trên image v2.8.2 như ghi ở trên; không dùng mô tả của bản mới hơn để thay cho kết quả chạy.

## Chạy lại trên Windows PowerShell

Cần dữ liệu và image producer theo [tuần 5](../week05/README.md), Docker Desktop đang chạy. Từ thư mục gốc repository:

```powershell
docker compose --profile week07 up -d redpanda topic-init risingwave
docker compose --profile week07 run --rm --no-deps week07-psql -h risingwave -p 4566 -U root -d dev -v ON_ERROR_STOP=1 -f /sql/week07.sql
python scripts/prepare_week05.py --intervals 96 --run-id week07-lan-moi
```

Sau khi lệnh tạo materialized view thành công, mở terminal thứ hai trong thư mục dự án để lấy mẫu tài nguyên:

```powershell
python scripts/measure_week06.py sample --run-id week07-lan-moi --duration 35 --services redpanda,risingwave
```

Trong khi lệnh lấy mẫu đang chạy, phát dữ liệu ở terminal đầu tiên:

```powershell
docker compose run --rm --no-deps producer python replay_week05.py --schedule /artifacts/week05/week07-lan-moi.jsonl --rate 100
python scripts/verify_week07.py --run-id week07-lan-moi --timeout 120
docker compose --profile week07 down
```

Không chạy lại file SQL trên cùng RisingWave còn chứa source/view đã tạo; hoặc dùng môi trường mới. `down` không dùng `--volumes` nên không xóa volume của Redpanda/ClickHouse. RisingWave profile thử nghiệm hiện không gắn volume riêng: trạng thái của nhánh này không được hứa giữ sau khi xóa/recreate container, nhưng JSON bằng chứng vẫn lưu ngoài container.

## Khác biệt và việc cần làm tiếp

Flink `v2` đẩy kết quả sang ClickHouse; RisingWave phục vụ trực tiếp từ materialized view. Hai nhánh đã khớp với **tham chiếu độc lập** trên lịch phát đúng thứ tự, nhưng chưa kiểm bản tin trùng, đến muộn hoặc lỗi; SQL RisingWave hiện chỉ lọc hàng hợp lệ, không tái hiện toàn bộ nhánh kiểm tra/DLQ của Flink. Độ trễ tuần 6 lấy `produced_at_ms → ClickHouse stored_at`; nhánh RisingWave chưa có mốc tương đương, vì vậy **chưa so sánh độ trễ**. Tuần 8 cần chốt chung điểm bắt đầu/kết thúc quan sát, số lượt lặp, warmup, tài nguyên và thử thêm các tình huống lỗi trước khi đưa ra kết luận so sánh kiến trúc.
