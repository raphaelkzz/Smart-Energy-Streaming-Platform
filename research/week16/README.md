# Tuần 16 — Kiểm thử cuối và chuẩn bị bảo vệ

**Bản chốt ngày 06/12/2026 · Trần Võ Anh Khoa · 22133031.** Bộ hồ sơ ở thư mục `outputs/bao-ve-20261206/`, gồm báo cáo Word, slide PDF ngoại tuyến, video MP4, Excel tiến độ và gói mã nguồn kèm dữ liệu cho bản trình bày.

## Bằng chứng của lần kiểm tra cuối

| Nội dung | Kết quả |
|---|---|
| Kiểm thử cục bộ | 55 bài phía dự án, 28 bài producer và 21 bài React đều đạt, tổng 104. Vite build thành công và pip check xác nhận các phụ thuộc tương thích. |
| Kiểm tra dữ liệu sáu tháng | 12 nhóm kiểm tra HTTP qua FastAPI và ClickHouse đạt. Đối chiếu 120 tổng công tơ/tháng với CSV UCI, sai khác bằng 0. [Bằng chứng API](api-verification.json). |
| Phát lại và mở ứng dụng | Lượt mới `w13-demo-final-20261206` dùng 192 số đo UCI và 4 bản tin đuôi. ClickHouse trả đúng 192 khoảng, sai khác tối đa 0. [Kết quả replay](replay.json). |
| Khách hàng xử lý cảnh báo | MT_002 có 0 cảnh báo, MT_003 có 8. Ghi chú còn sau khi đăng nhập lại, riêng theo tài khoản. Thu hồi quyền chặn đọc và ghi. Edge chạy trên localhost, kiểm tra cả chiều rộng 390 px. [Bằng chứng trình duyệt](demo/verification.json). |
| Tái lập kết quả nghiên cứu | Tính lại số liệu từ 12 lượt đo ngày 27/11. Bảng trung vị khớp từng byte. [Phân tích và hướng dẫn chạy](../week15/README.md). |

## Kịch bản trình bày trong khoảng 7 phút

1. **1 phút.** Mở đầu bằng tình huống khách hàng thấy một chuỗi số đo bằng 0. Nêu hai câu hỏi về thời gian thấy kết quả và khả năng nhận diện bất thường.
2. **1 phút.** Giới thiệu tập dữ liệu sáu tháng, lý do giữ nhãn giờ nguồn và cách chuyển kW thành kWh.
3. **1 phút.** Trình bày hai nhánh cùng đọc Redpanda. Chỉ ra FastAPI và giao diện hiện đọc nhánh ClickHouse.
4. **1 phút.** Giải thích p95, số lần lặp và chênh lệch 6,11 giây tại tải 500. Nêu giới hạn đo trên một máy.
5. **1 phút.** So sánh 36/60 đợt phát hiện đúng với 109/260 điểm chèn. Hai mẫu số trả lời hai câu hỏi khác nhau.
6. **1–2 phút.** Mở MT_003 ngày 01/06/2014, lưu ghi chú và đăng nhập lại. Có thể mở video dự phòng 44 giây có phụ đề trên màn hình.
7. **30 giây.** Kết luận và nêu bước kiểm chứng tiếp theo bằng nhãn sự cố do người vận hành xác nhận.

## Ba câu hỏi có thể gặp

- **Vì sao còn dùng Flink cho ứng dụng nếu RisingWave có p95 thấp hơn?** Nhánh Flink đã được nối với API phân quyền và giao diện khách hàng. Kết quả so sánh là bằng chứng để cân nhắc kiến trúc cho cùng điều kiện tải. Quyết định vận hành còn cần đánh giá tải, chi phí và khả năng khôi phục ở môi trường mục tiêu.
- **Tám số đo bằng 0 có chứng minh mất điện hai giờ không?** Bộ UCI chỉ ghi số đo. Có thể xác định thời điểm và độ dài chuỗi; để kết luận nguyên nhân cần nhật ký vận hành hoặc xác minh thực địa.
- **Số liệu nào mới chạy vào ngày chốt?** Ngày 06/12 đã phát lại ca hai công tơ, chạy kiểm thử và đối chiếu dữ liệu sáu tháng. Kết quả benchmark bắt nguồn từ 12 lượt ngày 27/11; ngày chốt tính lại các chỉ số từ nhật ký đó.
