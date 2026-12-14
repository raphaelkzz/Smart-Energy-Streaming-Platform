# Báo cáo tuần 12 — Giao diện theo dõi điện năng

**Sinh viên:** Trần Võ Anh Khoa — 22133031. **Hoàn tất báo cáo:** 15/11/2026.

Đã hoàn thành giao diện web gồm đăng nhập, tổng quan tiêu thụ và chi tiết từng công tơ. Giao diện đọc dữ liệu từ API tuần 11, sử dụng kết quả UCI đã lưu trong ClickHouse. Khách hàng chỉ xem được công tơ đã cấp quyền; tài khoản quản trị xem được 20 công tơ trong tập nghiên cứu.

Phần giao diện và kiểm tra trên trình duyệt được thực hiện ngày **11/11**. Ngày **15/11** tiếp tục phần còn dở: bổ sung kiểm thử cho lần sửa bộ lọc ngày cuối cùng, chạy lại kiểm thử cục bộ/build, hoàn thiện báo cáo và cập nhật tài liệu dự án. Không ghi các kết quả HTTP ngày 11/11 thành một lần chạy mới ngày 15/11.

## Những việc đã hoàn thành

| Phần việc | Kết quả |
|---|---|
| Đăng nhập và đăng xuất | Dùng tài khoản API thật; có thông báo sai mật khẩu, hết phiên và lỗi kết nối. Phiên chỉ giữ trong bộ nhớ của trang, không lưu token hoặc mật khẩu vào localStorage/sessionStorage. Tải lại trang cần đăng nhập lại. |
| Trang tổng quan | Hiển thị tổng điện năng, số công tơ có dữ liệu, số khoảng được tính và bảng so sánh mức tiêu thụ. Chỉ lấy các công tơ thuộc quyền của tài khoản. |
| Bộ lọc ngày | Chọn từ ngày đến hết ngày, tối đa 31 ngày trong tháng 1–6/2014. Giao diện đổi ngày cuối thành mốc kết thúc không bao gồm của API. Đã sửa trường hợp ô ngày đã thay đổi nhưng biểu mẫu vẫn gửi giá trị cũ. |
| Trang chi tiết công tơ | Khoảng có tối đa 192 số đo hiển thị đường công suất; khoảng dài hơn hiển thị điện năng từng ngày. Bảng số đo có 24 dòng/trang, đơn vị kW và kWh riêng. |
| Đọc đủ dữ liệu | Tải hết các trang API, mỗi trang tối đa 1.000 dòng, rồi mới vẽ biểu đồ. Đã kiểm tra đủ 2.976 số đo tháng 1, bảng có 124 trang; không chỉ dùng trang API đầu tiên. |
| Chất lượng dữ liệu | Tổng và biểu đồ không tính ngày đổi giờ 30/03/2014. Bảng vẫn giữ số đo của ngày đó và ghi rõ không tính vào tổng. Giữ giờ nguồn, không trình bày giờ mô phỏng năm 2020 thành giờ đo thật. |
| Quyền và lỗi | Xử lý chưa được cấp công tơ, quyền bị thu hồi, dịch vụ dữ liệu không sẵn sàng và phiên hết hạn. Khi tải lại thất bại, xóa kết quả cũ khỏi vùng hiển thị. Phản hồi cũ không ghi đè bộ lọc mới. |
| Bố cục | Có bản màn hình rộng và hẹp, bảng và danh sách công tơ có vùng cuộn khi cần. Đã thử đăng nhập bằng phím Enter, biểu mẫu có nhãn và nút có trạng thái focus. |

Ảnh giao diện đã chạy với dữ liệu thật:

![Chi tiết công tơ trên máy tính](screenshots/detail-desktop.jpg)

[Trang tổng quan](screenshots/overview-desktop.jpg) · [Biểu đồ công suất](screenshots/power-desktop.jpg) · [Giao diện điện thoại](screenshots/power-mobile.jpg) · [Ngày đổi giờ](screenshots/dst-excluded.jpg).

## Kết quả kiểm tra

**Kiểm tra giao diện ngày 11/11:** dùng trình duyệt thật → React đã build → FastAPI → ClickHouse. Tài khoản thử nghiệm được tạo riêng; không sửa tài khoản sử dụng thường xuyên.

- Khách hàng được cấp MT_002 và MT_003 thấy đúng hai công tơ. Tổng từ 01–07/01/2014 hiển thị **4.784,87 kWh**, 1.344 khoảng.
- MT_002 trong cùng bảy ngày: **4.533,78 kWh**, công suất cao nhất **38,41 kW**, 672 số đo. Biểu đồ bảy ngày đọc từ dữ liệu API, bảng chuyển được sang trang 2/28.
- MT_002 riêng ngày 01/01: **624,64 kWh**, đỉnh **34,14 kW**, 96 số đo. Giá trị giao diện làm tròn; API giữ chuỗi thập phân chi tiết.
- Chọn toàn tháng 1: tải đủ **2.976 số đo**, bảng hiển thị 124 trang. Chọn riêng 30/03: tổng hợp không có số đo đủ điều kiện, bảng giữ **96 số đo** có ghi chú ngày đổi giờ.
- Thu hồi MT_002 của khách hàng bằng công cụ phía máy chủ, sau đó bấm xem dữ liệu bằng phiên cũ: chi tiết bị chặn và số liệu cũ không còn hiển thị. Quay về tổng quan chỉ còn MT_003. Dữ liệu đã tải trước lúc thu hồi không thể bị thu lại; quyền mới áp dụng cho yêu cầu tiếp theo.
- Ép hết hạn phiên thử nghiệm: lần đọc tiếp theo đưa về trang đăng nhập. Đăng nhập tài khoản chưa cấp công tơ: hiển thị hướng dẫn liên hệ người quản lý. Quản trị thấy đủ **20 công tơ**.
- Khi ClickHouse chưa chạy, giao diện báo chưa truy cập được dữ liệu; sau khôi phục, nút “Thử lại” đọc được số liệu. Đăng xuất hoạt động và xóa giao diện dữ liệu của phiên cũ.
- Đã kiểm tra bố cục ở chiều rộng **1.366 px và 390 px**; trang hẹp không tràn ngang toàn trang, bảng/danh sách cuộn trong vùng riêng. Không có lỗi JavaScript hoặc cảnh báo console trong lần kiểm tra cuối. Không coi đây là kiểm định khả năng tiếp cận đầy đủ hoặc kiểm tra mọi loại điện thoại.

**Kiểm tra API ngày 11/11:** chạy lại `scripts/verify_api_week11.py` sau khi nối giao diện vào FastAPI. Cả **12 nhóm kiểm tra** đạt, **120/120 nhóm công tơ/tháng** khớp CSV UCI; sai khác tổng điện năng bằng 0. View có 347.520 cửa sổ, tổng hợp mặc định giữ 345.600 cửa sổ sau khi loại ngày đổi giờ. Xem [bằng chứng HTTP](api-20261111/verification.json) và [đối chiếu số liệu](api-20261111/summary_comparison.json). Đợt này đọc kết quả pipeline đã lưu; không phát lại Kafka/Flink hoặc chạy benchmark.

**Kiểm tra cục bộ ngày 15/11:** 21 kiểm thử frontend, 52 kiểm thử trong `tests` và 28 kiểm thử producer — tổng **101/101 đạt**. Build frontend thành công, `pip check` không có xung đột. Mô hình và dữ liệu đã khóa tuần 10 được kiểm tra lại, không thay ngưỡng hoặc dùng test để chọn lại k. Starlette vẫn có cảnh báo chuyển TestClient từ httpx sang httpx2 trong tương lai; đây không phải lỗi kiểm thử.

## Cách chạy giao diện

Máy hiện tại đã có môi trường Python, thư viện frontend, dữ liệu ClickHouse và cấu hình API. Cần mở Docker Desktop trước. Các lệnh sau chạy tại thư mục dự án, không gọi script sinh dữ liệu mẫu.

```powershell
Set-Location E:\tieu_luan_chuyen_nganh
$py = '.\artifacts\research_runtime\Scripts\python.exe'

# Chỉ cần khi cài lần đầu hoặc thư viện thay đổi
& $py -m pip install -r api/requirements.txt
pnpm --dir frontend install --frozen-lockfile

# Build giao diện trước khi mở API
pnpm --dir frontend build
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml up -d --no-deps clickhouse
& $py -m api.manage setup
```

Nếu ClickHouse vừa bật chưa sẵn sàng, chờ vài giây rồi chạy lại `setup`. Trên máy mới cần Node.js tương thích Vite (20.19+ hoặc 22.12+), pnpm và Python; đồng thời khôi phục dữ liệu nghiên cứu theo [hướng dẫn pipeline](../README.md). `setup` chỉ tạo view và tài khoản đọc dữ liệu, không tự tải UCI hoặc chạy toàn pipeline. Có `pnpm-lock.yaml` để giữ các phiên bản đã kiểm thử; lần cài ban đầu dùng pnpm 11.25.0.

Tạo tài khoản sử dụng **một lần** nếu chưa có; lệnh sẽ hỏi mật khẩu và không ghi đè tài khoản cũ:

```powershell
& $py -m api.manage create-user khoa --role admin
& $py -m api.manage create-user khach01 --meters MT_002 MT_003
```

Không có tài khoản/mật khẩu mặc định. Nếu đã tạo tài khoản ở tuần 11 thì dùng lại. Muốn đặt lại mật khẩu: `& $py -m api.manage password khoa`. Sau đó mở ứng dụng:

```powershell
& $py -m uvicorn api.app:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

Truy cập **[http://127.0.0.1:8000/ui/](http://127.0.0.1:8000/ui/)** khi máy chủ đang chạy. Giao diện và API dùng cùng địa chỉ; không cần bật một máy chủ React riêng cho bản demo đã build. `/docs` vẫn là trang thử API cho người phát triển. Giao diện chưa có trang tạo tài khoản hoặc quản lý cấp quyền; dùng lệnh và API quản trị của tuần 11.

Demo theo thứ tự:

1. Đăng nhập `khach01`, xem danh sách MT_002/MT_003 và tổng điện năng của bảy ngày đầu tháng 1.
2. Chọn MT_002, xem biểu đồ từng ngày và chuyển trang số đo.
3. Chọn cùng ngày bắt đầu/kết thúc 01/01/2014 để xem đường công suất trong một ngày; chọn 01–31/01 để thử tải đủ tháng.
4. Chọn 30/03/2014 để giải thích vì sao số đo vẫn được giữ nhưng không tính vào tổng đánh giá.
5. Đăng xuất, đăng nhập tài khoản quản trị để thấy đủ 20 công tơ.

Tải lại trang sẽ yêu cầu đăng nhập lại vì token chỉ ở bộ nhớ. Phiên API có thời hạn 30 phút; không có chức năng “ghi nhớ đăng nhập” trong tuần 12. Khi cần sửa frontend có thể chạy `pnpm --dir frontend dev`; Vite chuyển tiếp các yêu cầu đọc dữ liệu/đăng nhập đến API ở cổng 8000. Bản nghiệm thu dùng build tĩnh do FastAPI phục vụ.

Dừng máy chủ bằng `Ctrl+C`; dừng ClickHouse để giảm RAM, không xóa volume:

```powershell
docker compose -p smart-energy-research -f compose.yaml -f compose.research.yaml stop clickhouse
```

Ngày chốt báo cáo 15/11, không có máy chủ ở cổng 8000 và Docker engine đang tắt. Thư mục của phiên kiểm tra giao diện `artifacts/week12/ui-check-u7934dt0/` vẫn được giữ vì thao tác dọn bị cơ chế kiểm tra tự động chặn; không còn phiên QA nào chưa hết hạn. Thư mục này nằm ngoài Git và không được API thông thường sử dụng. Tài khoản sử dụng thường xuyên và dữ liệu dự án được giữ nguyên. Các tài khoản tạm của script kiểm thử HTTP riêng đã được script dọn trong lần chạy 11/11.

## Kiểm thử và khả năng tái lập

```powershell
pnpm --dir frontend test
pnpm --dir frontend build
& $py -m unittest discover -s tests -v
& $py -m unittest discover -s producer/tests -v
& $py -m pip check

# Cần ClickHouse đang chạy; mỗi lần dùng một thư mục bằng chứng mới
$run = Get-Date -Format 'yyyyMMdd-HHmmss'
& $py scripts/verify_api_week11.py --out "artifacts/week12/api-$run"
```

Để kiểm tra giao diện bằng tài khoản dùng một lần, có thể chạy `& $py scripts/preview_week12.py` thay lệnh Uvicorn. Script chỉ mở ở localhost, tạo ba tài khoản QA riêng và in mật khẩu ngẫu nhiên của phiên thử. Không lưu mật khẩu vào báo cáo; không dùng các tài khoản QA làm tài khoản thật. Thoát bình thường bằng `Ctrl+C` sẽ xóa thư mục tài khoản tạm. Nếu bị ngắt cưỡng bức, cần dọn đúng thư mục `artifacts/week12/ui-check-*` của phiên thử sau khi chắc chắn tiến trình đã dừng.

Trong ngày 11/11, Docker gặp lỗi socket chạy tạm `dockerInference` và `engine.sock`. Đã giữ bản sao các thư mục socket lỗi rồi khởi động lại thành công. Không xóa dữ liệu hoặc volume dự án, không factory reset. Không tự lặp lại thao tác sửa này nếu chưa xác định đúng lỗi mới.

## Khi hoàn tất có thành ứng dụng triển khai được không?

Sản phẩm hướng tới là **ứng dụng web có giao diện, API, tài khoản và hệ thống xử lý dữ liệu**. Chạy trên máy cá nhân vẫn là một ứng dụng web; nơi chạy có thể chuyển sang máy chủ sau khi hoàn thiện. Bản tuần 12 đã build giao diện tĩnh và phục vụ cùng API, thuận tiện cho bước triển khai tiếp theo.

**Phạm vi đã chốt hiện tại là chạy và nghiệm thu local. Chưa triển khai Internet, chưa tạo dịch vụ cloud hoặc phát sinh chi phí máy chủ.** Để có đường dẫn truy cập từ bên ngoài cần thêm công việc triển khai:

- Đặt API/giao diện và kho dữ liệu trên hạ tầng phù hợp; cấu hình địa chỉ dịch vụ bằng môi trường triển khai, thay các đường dẫn/cấu hình phụ thuộc máy hiện tại.
- Bổ sung HTTPS, quản lý bí mật, mạng riêng cho cơ sở dữ liệu, sao lưu tài khoản và dữ liệu; kiểm tra đăng nhập/phân quyền trên môi trường mới.
- Cấu hình khởi động lại, theo dõi lỗi, giới hạn truy cập và lưu trữ bền vững. Bản hiện tại dùng SQLite và bộ giới hạn đăng nhập trong một tiến trình, chưa có thiết kế chạy nhiều máy.
- Chọn giữa bản demo online đọc dữ liệu đã xử lý và bản chạy cả pipeline streaming liên tục. Hai phạm vi này có nhu cầu tài nguyên khác nhau; chưa chốt nhà cung cấp hay chi phí.

Không chỉ đưa thư mục frontend lên hosting rồi coi là đã triển khai toàn bộ dự án: UI cần API và ClickHouse hoạt động. Trước mắt tiếp tục tuần 13 để nối cảnh báo, thao tác xác nhận/ghi chú và demo luồng hoàn chỉnh, giữ nguyên mô hình đã khóa tuần 10. Benchmark chính thức vẫn thuộc tuần 14.

Tài liệu kỹ thuật đã tham khảo trong lần triển khai: [Vite — build và yêu cầu Node.js](https://vite.dev/guide/), [FastAPI — phục vụ file tĩnh](https://fastapi.tiangolo.com/tutorial/static-files/).

## Nội dung ngắn cho báo cáo tiến độ

**Công việc đã thực hiện:** Xây dựng màn hình đăng nhập, trang tổng quan và trang chi tiết công tơ. Kết nối giao diện với API để hiển thị số đo, tổng điện năng và biểu đồ theo khoảng ngày. Bổ sung thông báo khi chưa có quyền, hết phiên đăng nhập hoặc chưa tải được dữ liệu.

**Kết quả đạt được:** Giao diện đã đọc được dữ liệu thật từ ClickHouse thông qua API. Khách hàng chỉ xem được các công tơ đã cấp quyền. Đã kiểm tra đủ số đo của cả tháng, phân trang và xử lý ngày đổi giờ. 101 bài kiểm thử cục bộ đạt; kiểm tra API với dữ liệu thật khớp cả 120 nhóm công tơ/tháng. Bố cục đã được xem trên màn hình rộng và hẹp.

**Khó khăn và cách xử lý:** Đã sửa lỗi bộ lọc ngày có thể gửi giá trị cũ. Docker gặp lỗi tệp chạy tạm; đã khôi phục để kiểm tra dữ liệu, giữ nguyên volume dự án. Kết quả kiểm tra dữ liệu thật ngày 11/11 và kiểm tra cục bộ ngày 15/11 được ghi riêng.

**Kế hoạch tuần tới:** Nối kết quả cảnh báo vào API và giao diện, bổ sung xác nhận cảnh báo và ghi chú, sau đó kiểm tra luồng sử dụng từ đầu đến cuối. Chưa điều chỉnh ngưỡng đã khóa theo kết quả test.

**Tiến độ:** 100% phạm vi tuần 12 — 5/5 nhóm nghiệm thu trong [ACCEPTANCE.md](ACCEPTANCE.md). Đây là tiến độ công việc, không phải độ chính xác cảnh báo hoặc chứng nhận sẵn sàng thương mại.
