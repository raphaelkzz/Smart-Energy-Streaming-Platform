# Sơ đồ thiết kế Smart Energy

[Đặc tả yêu cầu](SRS.md) · [Triển khai](deployment.md)

## 1. Mô hình dữ liệu

```mermaid
---
config:
  er:
    nodeSpacing: 100
    rankSpacing: 210
---
erDiagram
    direction TB
    registrations {
        text token_hash PK
        text email
        text username
        real created
    }
    users ||--o| customer_emails : "có"
    users ||--o{ sessions : "mở"
    users ||--o{ grants : "được cấp"
    users ||--o{ alert_reviews : "ghi chú"
    users {
        text username PK
        text password_hash
        text role
        int active
    }
    customer_emails {
        text email PK
        text username FK,UK
    }
    sessions {
        text token_hash PK
        text username FK
        real expires_at
    }
    grants {
        text username PK,FK
        text meter_id PK
    }
    alert_reviews {
        text username PK,FK
        text run_id PK
        text model_id PK
        text meter_id PK
        int stamp PK
        text acknowledged_at
        text note
        int version
    }
```

ERD vật lý của sáu bảng SQLite trong [api/auth.py](../api/auth.py). Yêu cầu đăng ký tồn tại trước khi có tài khoản. Sau khi xác nhận, tài khoản và địa chỉ email được ghi cùng giao dịch, các yêu cầu liên quan được xóa. Tài khoản tạo từ dòng lệnh có thể không có email.

## 2. Quan hệ giữa công tơ và số đo

```mermaid
erDiagram
    direction LR
    METER ||..o{ grants : "quyền xem"
    METER ||..o{ WINDOW : "theo kỳ"
    WINDOW ||..o{ alert_reviews : "được đánh giá"
    METER {
        text meter_id PK
    }
    WINDOW {
        text run_id PK
        text meter_id PK
        int window_start_ms PK
        text power_kw
        text energy_kwh
    }
    grants {
        text username PK
        text meter_id PK
    }
    alert_reviews {
        text username PK
        text run_id PK
        text model_id PK
        text meter_id PK
        int stamp PK
    }
```

ERD logic. Đường đứt biểu diễn liên kết do ứng dụng kiểm tra. METER là danh mục METERS trong mã. WINDOW là kỳ đo logic. Với ClickHouse, [research_records](../clickhouse/init/003_research.sql) dùng ReplacingMergeTree(source_offset) sắp theo (run_id, kind, item_id). Với bản web dùng thử, bảng readings dùng khóa (meter_id, stamp), run_id là uci-snapshot-v1. Không có khóa ngoại liên cơ sở dữ liệu.

## 3. Sơ đồ lớp của dịch vụ web

```mermaid
classDiagram
    direction TB
    class FastAPI {
        +post()
        +get()
        +put()
        +delete()
    }
    class Accounts {
        +request_registration()
        +confirm_registration()
        +login()
        +resolve()
        +allowed()
        +grant()
        +logout()
    }
    class Guests {
        +issue()
    }
    class LoginLimiter {
        +allow(key)
    }
    class LakeReport {
        +report(data)
        +months(data, meter)
    }
    class DataSource {
        <<interface>>
        +readings()
        +summary()
        +coverage()
        +weekly_comparison()
    }
    class ClickHouse {
        +query(sql, params)
        +where()
    }
    class Snapshot {
        +slots()
    }
    class ReadingPage {
        +items
        +next_after_ms
        +metadata
    }
    class Reading {
        +meter_id
        +window_start_ms
        +power_kw
        +energy_kwh
    }
    Guests --|> Accounts
    FastAPI ..> Accounts : xác thực
    FastAPI ..> LoginLimiter : giới hạn
    FastAPI ..> DataSource : đọc
    FastAPI ..> LakeReport : kiểm tra quyền trước khi gọi
    LakeReport ..> ClickHouse : kiểm tra tổng tháng trên máy
    FastAPI ..> ReadingPage : phản hồi
    ReadingPage "1" *-- "0..*" Reading
    ClickHouse ..|> DataSource
    Snapshot ..|> DataSource
```

DataSource là giao diện quy ước theo các phương thức chung, không phải lớp cơ sở Python. create_app gắn các hàm xử lý vào FastAPI. Hai lớp ClickHouse và Snapshot cung cấp cùng bốn phép đọc. Mô-đun alerts tính cảnh báo khi truy vấn. Guests kế thừa Accounts và chỉ được khởi tạo với cơ sở dữ liệu riêng.

## 4. Đăng ký và xác nhận email

```mermaid
sequenceDiagram
    participant U as Khách hàng
    participant UI as React
    participant A as FastAPI
    participant D as SQLite
    participant M as SMTP
    U->>UI: Nhập tên và email
    UI->>A: POST /auth/register
    A->>D: Kiểm tra trùng và lưu mã băm
    alt Có yêu cầu mới
        A->>M: Gửi liên kết xác nhận
        alt Gửi thành công
            M-->>U: Thư có liên kết dùng một lần
            A-->>UI: 202 Kiểm tra hộp thư
        else Lỗi gửi thư
            A->>D: Xóa mã vừa tạo
            A-->>UI: 503 Chưa gửi được
        end
    else Email đã đăng ký hoặc gửi lại quá sớm
        A-->>UI: 202 Phản hồi chung
    end
    opt Người nhận mở liên kết
        U->>UI: Đặt mật khẩu
        UI->>A: POST /auth/confirm
        A->>D: Kiểm tra mã và hạn 30 phút
        alt Mã hợp lệ, không trùng
            A->>D: Tạo tài khoản và xóa yêu cầu
            A-->>UI: 204 Có thể đăng nhập
        else Hết hạn hoặc đã dùng
            A-->>UI: 400 Liên kết không hợp lệ
        end
    end
```

Áp dụng cho bản đầy đủ. Nếu trùng tên hoặc xung đột lúc xác nhận, API trả 409. Người dùng mới cần quản trị viên cấp công tơ. Mailpit chỉ dùng để kiểm tra thư cục bộ.

## 5. Kiểm tra quyền và so sánh tuần

```mermaid
sequenceDiagram
    participant U as Người xem
    participant UI as React
    participant A as FastAPI
    participant D as Accounts
    participant S as Kho số đo
    U->>UI: Chọn công tơ và tuần
    UI->>A: GET weekly-comparison + Bearer
    A->>D: resolve và allowed
    alt Không có phiên
        A-->>UI: 401 Đăng nhập lại
    else Không được cấp công tơ
        A-->>UI: 404 Không tìm thấy
    else Có quyền và tuần hợp lệ
        A->>S: weekly_comparison
        alt Có ngày đổi giờ
            S-->>A: dst
        else Thiếu kỳ đo
            S-->>A: incomplete và số kỳ
        else Đủ 672 kỳ mỗi tuần
            S->>S: Tính chênh lệch theo 6 khung
            S-->>A: complete và số liệu
        end
        A-->>UI: Trả trạng thái và kết quả
        UI-->>U: Hiển thị mức thay đổi hoặc lý do
    end
```

Áp dụng cho cả hai chế độ. API trả 422 nếu ngày không phải thứ Hai hoặc không đủ khoảng lịch sử. Khi tổng tuần trước bằng 0, phần trăm là null. Không hiển thị số liệu cũ nếu lần chọn mới không đủ điều kiện.

## 6. Xác nhận cảnh báo và lưu ghi chú

```mermaid
sequenceDiagram
    participant U as Người xem
    participant UI as React
    participant A as FastAPI
    participant S as Kho số đo
    participant D as SQLite
    U->>UI: Xem cảnh báo
    UI->>A: GET alerts + Bearer
    A->>D: Kiểm tra phiên, quyền và ghi chú
    A->>S: Đọc từng trang số đo
    A->>A: Tính ngưỡng Median/MAD
    A-->>UI: Cảnh báo kèm phiên bản
    U->>UI: Nhập ghi chú
    UI->>A: PUT review với note và version
    A->>A: Xác thực lại và kiểm tra mốc
    A->>S: Đọc lại đúng kỳ đo
    alt Không còn cảnh báo
        A-->>UI: 404 Không tìm thấy
    else Vẫn có cảnh báo
        A->>D: Khóa ghi và kiểm tra lại quyền
        alt Phiên bản cũ và nội dung khác
            A-->>UI: 409 Yêu cầu tải lại
        else Được phép lưu
            A->>D: Ghi mới hoặc giữ bản trùng
            A-->>UI: 200 Ghi chú và phiên bản
        end
    end
```

Một ghi chú gắn với tài khoản, lượt dữ liệu, phiên bản mô hình, công tơ và thời điểm. Gửi lại cùng nội dung giữ nguyên phiên bản. Khi bị thu hồi quyền, thao tác lưu trả 404.

## 7. Xử lý và đối chiếu dữ liệu luồng

```mermaid
sequenceDiagram
    participant P as Python
    participant B as Redpanda
    participant F as Flink
    participant C as ClickHouse
    participant R as RisingWave
    P->>B: Phát lại số đo từ UCI
    par Nhánh phục vụ
        B->>F: Bản tin đầu vào
        F->>F: Kiểm tra hợp lệ và trùng lặp
        F->>B: Kết quả kỳ đã chốt và nhật ký
        B->>C: Đọc qua Kafka engine
        C->>C: Ghi research_records
    and Nhánh đối chứng
        B->>R: Cùng đầu vào
        R->>R: Cập nhật kết quả bằng SQL
    end
    P->>C: Truy vấn kỳ đo của Flink
    P->>R: Truy vấn kỳ đo đối chứng
    P->>P: So với CSV và tổng hợp độ trễ
```

Hai nhánh dùng chung nguồn UCI để đối chiếu. Ứng dụng cục bộ đọc ClickHouse. Render đọc số đo tĩnh tạo khi đóng gói và lưu dữ liệu tài khoản trên Neon PostgreSQL. Bản này dùng các bảng trong ERD tài khoản trừ bảng đăng ký qua email.

## 8. Mô hình sao của dbt

```mermaid
erDiagram
    dim_meter ||--o{ fact_energy : measures
    dim_date ||--o{ fact_energy : dates
    dim_time ||--o{ fact_energy : slots
    dim_meter ||--o{ fact_alert : reports
    dim_date ||--o{ fact_alert : dates
    dim_time ||--o{ fact_alert : slots
    fact_energy ||--o| fact_alert : triggers
    dim_meter {
        int meter_key PK
        string meter_id
    }
    dim_date {
        int date_key PK
        date calendar_day
        string month_id
        boolean weekend
        boolean dst_day
    }
    dim_time {
        int time_key PK
        int hour_id
        int minute_id
    }
    fact_energy {
        int meter_key PK,FK
        int date_key PK,FK
        int time_key PK,FK
        decimal power_kw
        decimal energy_kwh
        boolean eligible
    }
    fact_alert {
        int meter_key PK,FK
        int date_key PK,FK
        int time_key PK,FK
        string reason
    }
```

Khóa logic của một kỳ gồm công tơ, ngày và thứ tự khoảng 15 phút. dbt kiểm tra tính duy nhất và tham chiếu. Một cảnh báo là một kỳ đủ điều kiện có công suất bằng 0 hoặc vượt ngưỡng. Một sự cố có thể kéo dài nhiều kỳ, còn việc xác nhận sự cố cần bằng chứng riêng.

## 9. Quy trình kiểm tra trước khi xuất

```mermaid
sequenceDiagram
    participant A as Airflow
    participant Q as Python và GX
    participant L as Iceberg trên MinIO
    participant D as dbt và DuckDB
    participant C as ClickHouse
    participant M as Mailpit
    A->>Q: Kiểm tra từng dòng và năm điều kiện tổng hợp
    alt Sai dữ liệu hoặc mã nguồn CSV
        Q-->>A: Ghi nhật ký và tệp cách ly cục bộ
        A->>M: Báo bước lỗi nếu hết lượt thử
    else Tập nguồn đạt yêu cầu
        A->>L: Tạo Bronze, Silver và sáu bảng Gold
        A->>D: Dựng mô hình sao từ Silver
        D-->>A: Kết quả kiểm thử và manifest
        A->>A: So sánh 120 dòng theo tháng
        A->>C: Đọc các kỳ từ Flink
        alt Hai phép đối chiếu đều đạt
            A->>C: Ghi bảng tạm, đọc lại và đổi bảng
            C-->>A: Xác nhận bằng tài khoản chỉ đọc
            A->>A: Xuất kết quả và thông tin nguồn gốc
        else Kết quả khác nhau
            A->>A: Giữ bản công bố trước
        end
    end
```

## 10. Nguồn gốc và giám sát

```mermaid
flowchart LR
    CSV[CSV UCI] --> Bronze --> Silver
    Silver --> Gold[Gold theo tháng]
    Silver --> stg_silver
    stg_silver --> dim_meter & dim_date & dim_time
    stg_silver --> fact_energy & fact_alert
    dim_meter & dim_date & dim_time --> monthly_usage
    fact_energy & fact_alert --> monthly_usage
    Gold --> Check{Kiểm tra}
    monthly_usage --> Check
    Flink[Kết quả Flink] --> Check
    Check -->|Khớp| Release[ClickHouse và báo cáo]
    Manifest[dbt manifest] --> Release
    Release --> UI[Trang Lakehouse]
    Run[Trạng thái Airflow] --> Exporter --> Prometheus --> Grafana
```

Quan hệ giữa bảy mô hình lấy từ manifest. Đường đi trước và sau dbt do mã ứng dụng quy định. [Cách kiểm tra và chạy lại](operations.md).
