# Báo cáo tuần 11 — API, đăng nhập và quyền xem công tơ

Thực hiện ngày **07/11/2026**, Trần Võ Anh Khoa — 22133031.

Đã hoàn thành phần API theo kế hoạch tuần 11. Khách hàng đăng nhập để xem số đo và điện năng của các công tơ được cấp quyền. Tài khoản quản trị có thể cấp hoặc thu hồi quyền. API đọc kết quả UCI đã qua pipeline và lưu trong ClickHouse; không sinh dữ liệu mẫu mới.

## Những việc đã làm

- Xây API bằng FastAPI, có đặc tả OpenAPI và trang thử tại `/docs`.
- Thêm tài khoản quản trị và khách hàng. Mật khẩu được băm Argon2id; phiên đăng nhập hết hạn sau 30 phút, có thể đăng xuất để hủy ngay. Cơ sở dữ liệu chỉ lưu bản băm của token.
- Lưu tài khoản, phiên và danh sách công tơ được phép xem trong SQLite. Không có chức năng tự đăng ký hoặc tự nâng quyền. Người vận hành tạo tài khoản bằng lệnh trên máy.
- Kiểm tra quyền ở máy chủ cho danh sách, chi tiết, số đo và tổng hợp. Khách hàng chưa được cấp công tơ sẽ thấy danh sách rỗng. Đường dẫn đến công tơ không được phép trả 404, giống công tơ không tồn tại.
- Thêm API cấp/thu hồi quyền chỉ dành cho quản trị. Quyền thay đổi có hiệu lực từ yêu cầu tiếp theo, kể cả khi khách hàng vẫn đang dùng phiên cũ.
- Tạo view chỉ đọc `smart_energy.api_week11_windows`, lấy `kind='window'` của lần chạy `fl-full-v1`, dùng `FINAL` để đọc kết quả logic đã loại trùng. Tài khoản ClickHouse của API chỉ được đọc view này, không được đọc bảng nghiên cứu gốc hoặc ghi dữ liệu.
- Phân trang số đo, giới hạn mỗi trang tối đa 1.000 dòng và mỗi khoảng truy vấn tối đa 31 ngày. Công suất và điện năng trả dưới dạng chuỗi thập phân, kèm đơn vị trong tên trường.
- Giữ riêng giờ nguồn năm 2014 và mốc phát lại mô phỏng năm 2020. Ngày 30/03/2014 vẫn xem được số đo, có cờ chất lượng; mặc định loại ngày này khỏi tổng hợp tiêu thụ.
- Giới hạn đăng nhập 10 lần/phút theo địa chỉ kết nối trong một tiến trình. Không ghi mật khẩu hoặc token vào báo cáo. Thư mục chứa tài khoản/cấu hình được giới hạn quyền hệ điều hành và nằm trong `artifacts/` đã được Git bỏ qua.

Luồng hiện tại:

```mermaid
flowchart LR
    C[Khách hàng / trang thử API] --> A[FastAPI: kiểm tra phiên và quyền công tơ]
    A --> S[(SQLite: tài khoản, phiên, quyền)]
    A --> V[ClickHouse: view chỉ đọc của fl-full-v1]
    V --> D[(Kết quả UCI đã lưu từ pipeline nghiên cứu)]
```

## Kết quả chạy thực tế

Chạy HTTP thật qua Uvicorn → FastAPI → ClickHouse đang lưu dữ liệu của dự án, sử dụng tài khoản kiểm thử tạm thời. Đây là kiểm thử lớp API trên kết quả đã có; đợt này không phát lại Kafka/Flink và không chạy lại benchmark.

| Nội dung kiểm tra | Kết quả |
|---|---|
| Dữ liệu trong view của lần chạy đã chọn | 347.520 cửa sổ |
| Tổng hợp 20 công tơ × 6 tháng so với CSV UCI gốc | 120/120 nhóm khớp; sai khác điện năng lớn nhất bằng 0 |
| Số cửa sổ trong tổng hợp mặc định | 345.600; loại 1.920 số đo của ngày đổi giờ |
| Đọc phân trang cho hai khách hàng | 192/192 số đo khớp, qua 6 trang; không thiếu hoặc trùng |
| Chưa đăng nhập | Trả 401 |
| Khách hàng đọc công tơ của người khác | Trả 404 ở chi tiết, số đo và tổng hợp |
| Khách hàng tự cấp/thu hồi quyền | Trả 403 |
| Quản trị cấp rồi thu hồi quyền | Khách hàng đọc được sau cấp; bị chặn sau thu hồi bằng cùng phiên |
| Token bị sửa, hết hạn hoặc đã đăng xuất | Đều bị chặn |
| Tài khoản ClickHouse của API đọc bảng gốc hoặc thử ghi | Đều bị chặn |
| Kiểm thử cục bộ toàn dự án | 78/78 đạt: 50 ở `tests`, 28 ở `producer/tests`; gồm 22 bài mới tuần 11 |
| Mô hình, dữ liệu và nhãn đã khóa tuần 10 | Kiểm tra checksum vẫn đạt; không đổi k hoặc chấm lại để chọn ngưỡng |

Bằng chứng: [kiểm thử HTTP/ClickHouse](run-20261107/verification.json), [đối chiếu 120 nhóm](run-20261107/summary_comparison.json), [ví dụ số đo](run-20261107/readings_example.json), [đặc tả OpenAPI](run-20261107/openapi.json), [nghiệm thu](completion.json).

## Cách chạy trên máy hiện tại

Mở Docker Desktop, mở PowerShell tại thư mục dự án. Các lệnh sau dùng môi trường Python đã có. Nếu làm trên máy mới, tạo môi trường bằng `python -m venv artifacts/research_runtime`, rồi cài các thư viện bên dưới. Cần khôi phục dữ liệu nghiên cứu `fl-full-v1` theo [hướng dẫn pipeline](../README.md) trước khi có số đo để đọc; `setup` không tự tải UCI hoặc chạy toàn pipeline.

```powershell
Set-Location E:\tieu_luan_chuyen_nganh
$py = '.\artifacts\research_runtime\Scripts\python.exe'
& $py -m pip install -r api/requirements.txt
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml up -d --no-deps clickhouse
& $py -m api.manage setup
```

`setup` đọc thông tin quản trị ClickHouse từ Compose/.env để tạo view và tài khoản chỉ đọc. Thông tin kết nối được lưu riêng tại `artifacts/api/settings.json`, không in mật khẩu ra màn hình. Không cần bật Flink/RisingWave để xem kết quả đã lưu. Nếu ClickHouse vừa khởi động và chưa sẵn sàng, chờ vài giây rồi chạy lại `setup`.

Tạo tài khoản **một lần**, tự nhập mật khẩu tối thiểu 12 ký tự khi được hỏi. Không có mật khẩu mặc định:

```powershell
& $py -m api.manage create-user khoa --role admin
& $py -m api.manage create-user khach01 --meters MT_002
& $py -m api.manage create-user khach02 --meters MT_003
```

Tài khoản đã tồn tại sẽ không bị ghi đè. Muốn đặt lại mật khẩu dùng `& $py -m api.manage password khoa`; thao tác này cũng hủy các phiên cũ của tài khoản đó.

Khởi động API:

```powershell
& $py -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Mở [trang thử API](http://127.0.0.1:8000/docs). Trang này chỉ hoạt động khi lệnh trên đang chạy. Chọn `POST /auth/login`, nhập tài khoản/mật khẩu, bấm Execute; sao chép `access_token` vào nút **Authorize**. Chỉ dán giá trị token, không thêm chữ `Bearer` vì giao diện tự thêm.

Thử theo thứ tự:

1. Đăng nhập `khach01`, gọi `GET /meters`: chỉ thấy `MT_002`.
2. Gọi `GET /meters/MT_002/readings`, `start=2014-01-01T00:00:00`, `end=2014-01-02T00:00:00`, `limit=37`: nhận trang đầu. Dùng `next_after_ms` làm `after_ms` ở trang tiếp theo; giá trị `null` nghĩa là hết trang.
3. Đổi đường dẫn sang `MT_003`: bị từ chối với 404. `GET /summary` chỉ tổng hợp công tơ được cấp.
4. Đăng nhập tài khoản quản trị, gọi `PUT /admin/users/khach01/meters/MT_003`. Đăng nhập lại khách hàng để xem hai công tơ. Dùng `DELETE` cùng đường dẫn để thu hồi quyền. Kiểm thử tự động đã xác nhận không cần đổi token để quyền mới có hiệu lực.
5. Gọi `POST /auth/logout`, rồi gọi lại `/meters` bằng token đó: nhận 401.

`start` được tính bao gồm, `end` không bao gồm. Chỉ nhập nhãn giờ nguồn, không thêm `Z` hoặc múi giờ. Mốc phải trùng khoảng 15 phút, nằm trong tháng 1–6/2014. Nếu không truyền ngày, API dùng 01/01/2014 để có dữ liệu minh họa. `include_dst=true` cho phép xem tổng của cả ngày đổi giờ, không biến ngày đó thành dữ liệu đủ điều kiện đánh giá.

Dừng API bằng `Ctrl+C`, dừng ClickHouse khi không dùng để giảm RAM:

```powershell
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop clickhouse
```

Đợt nghiệm thu đã dừng API kiểm thử và ClickHouse, giữ nguyên volume. Các tài khoản kiểm thử là tạm thời và đã được xóa cùng thư mục tạm; tạo tài khoản riêng bằng các lệnh trên để demo thủ công.

## Đặc tả và chạy lại kiểm thử

| Endpoint | Quyền | Công dụng |
|---|---|---|
| `GET /health` | Công khai | Kiểm tra tiến trình API, không xác nhận ClickHouse sẵn sàng |
| `POST /auth/login` | Công khai, có giới hạn tần suất | Nhận token phiên 30 phút |
| `POST /auth/logout`, `GET /auth/me` | Đăng nhập | Hủy phiên / xem tài khoản và quyền hiện tại |
| `GET /meters`, `GET /meters/{meter_id}` | Đăng nhập, kiểm tra quyền | Danh sách và thông tin nguồn công tơ |
| `GET /meters/{meter_id}/readings` | Đăng nhập, kiểm tra quyền | Số đo và điện năng từng khoảng, có phân trang |
| `GET /summary`, `GET /meters/{meter_id}/summary` | Đăng nhập, kiểm tra quyền | Số khoảng, tổng kWh và công suất lớn nhất theo công tơ |
| `PUT`, `DELETE /admin/users/{username}/meters/{meter_id}` | Quản trị | Cấp / thu hồi quyền của khách hàng |

Các response có schema trong OpenAPI. Token gửi bằng header `Authorization: Bearer ...`. API không nhận tên bảng, SQL hay `run_id` từ khách hàng để đổi nguồn. Lỗi dữ liệu trả 503 với thông báo chung, không gửi truy vấn/mật khẩu nội bộ ra client. Phản hồi có `Cache-Control: no-store`.

```powershell
& $py -m unittest discover -s tests -v
& $py -m unittest discover -s producer/tests -v
& $py -m pip check
# Cần ClickHouse đang chạy và đã setup; thư mục bằng chứng phải chưa tồn tại.
$run = Get-Date -Format 'yyyyMMdd-HHmmss'
& $py scripts/verify_api_week11.py --out "artifacts/week11/check-$run"
```

Script tự mở API trên cổng tạm của máy, tạo tài khoản tạm, chạy kiểm tra rồi tự dừng và xóa tài khoản tạm. Không cần chạy Uvicorn thủ công cùng lúc. Không ghi token hoặc mật khẩu vào bằng chứng.

## Mức hoàn thành và phần tiếp theo

Hoàn thành **5/5 nhóm công việc tuần 11 (100% phạm vi tuần)**: xác thực; phân quyền; API đọc dữ liệu thật; kiểm soát truy vấn/thời gian; đặc tả và kiểm thử. Đây không phải tuyên bố phần mềm đã sẵn sàng triển khai thương mại.

Tuần này phục vụ một lần chạy UCI đã xác minh, chưa phải điện kế đang gửi dữ liệu trực tiếp. Chưa đưa cảnh báo Median/MAD lên API, chưa có màn hình khách hàng hoặc thao tác xác nhận cảnh báo. Các nội dung đó sẽ nối tiếp theo kế hoạch tuần 12–13. Không thay ngưỡng đã khóa tuần 10.

Bản chạy phục vụ demo trên máy cá nhân, một tiến trình. Giới hạn đăng nhập nằm trong bộ nhớ và được đặt lại khi khởi động. Chưa có đăng nhập SSO/MFA, nhật ký quản trị đầy đủ, HTTPS hay triển khai nhiều máy. Khi cần đưa lên mạng phải bổ sung các phần này và cấu hình lại cổng/database; hiện tại chỉ mở API ở `127.0.0.1`. Quyền từng khách hàng do API kiểm soát; tài khoản dịch vụ ClickHouse không phải tài khoản đăng nhập của khách hàng.

Phiên bản đã thử: Python 3.10, FastAPI 0.162.0, Uvicorn 0.54.0, pwdlib 0.3.1, httpx 0.28.1, ClickHouse 26.7.5.10. Starlette hiện cảnh báo chuyển TestClient sang httpx2 trong tương lai; 78 test vẫn chạy đạt, `pip check` không có xung đột. Chưa thay thư viện test ngoài phạm vi cần thiết.

Tài liệu kỹ thuật dùng trong triển khai: [FastAPI — băm mật khẩu với pwdlib/Argon2](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/), [ClickHouse HTTP interface — tham số truy vấn](https://clickhouse.com/docs/interfaces/http), [ClickHouse view — SQL SECURITY DEFINER](https://clickhouse.com/docs/sql-reference/statements/create/view). API này dùng phiên ngẫu nhiên lưu phía máy chủ để thu hồi ngay, không dùng JWT theo ví dụ của tài liệu FastAPI.

## Nội dung ngắn để đưa vào báo cáo tiến độ

**Công việc đã thực hiện:** Xây dựng API để đọc số đo và tổng hợp điện năng từ dữ liệu UCI đã lưu. Bổ sung đăng nhập, đăng xuất và quyền xem theo từng công tơ. Tài khoản quản trị có thể cấp hoặc thu hồi quyền cho khách hàng.

**Kết quả đạt được:** API đã đọc được dữ liệu thật trong ClickHouse. Hai tài khoản khách hàng chỉ xem được công tơ đã cấp. Đã đối chiếu 120 nhóm tổng hợp theo công tơ và tháng, tất cả đều khớp dữ liệu gốc. 78 bài kiểm thử cục bộ đạt, cùng các kiểm tra truy cập qua HTTP thật.

**Khó khăn / vướng mắc:** Dữ liệu dùng để chạy thử là dữ liệu lịch sử nên cần phân biệt giờ ghi trong bộ dữ liệu và giờ mô phỏng khi phát lại. Phần này đã được xử lý trong API và ghi rõ trong tài liệu. Giao diện khách hàng sẽ thực hiện ở tuần sau.

**Kế hoạch tuần tới:** Xây dựng màn hình đăng nhập, trang tổng quan và trang chi tiết công tơ. Nối giao diện với API để hiển thị số đo và biểu đồ theo đúng quyền của từng tài khoản.
