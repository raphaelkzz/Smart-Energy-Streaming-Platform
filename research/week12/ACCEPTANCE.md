# Phạm vi nghiệm thu tuần 12

Chốt ngày 11/11/2026, trước khi kiểm thử giao diện.

1. Đăng nhập/đăng xuất bằng tài khoản API thật; xử lý sai mật khẩu và hết phiên. Không lưu token/mật khẩu vào localStorage hoặc sessionStorage.
2. Tổng quan chỉ có công tơ được cấp; có tổng kWh, số công tơ có dữ liệu, số khoảng; lọc ngày trong sáu tháng UCI, tối đa 31 ngày.
3. Chi tiết có biểu đồ và bảng đọc từ API thật, tải đầy đủ phân trang; không trộn kết quả của công tơ/ngày trước khi đổi bộ lọc. Phân biệt kW và kWh, giữ giờ nguồn và quy tắc loại ngày DST khỏi đánh giá.
4. Có trạng thái đang tải, chưa cấp quyền, lỗi dữ liệu và quyền bị thu hồi; kiểm tra màn hình rộng/hẹp, nhãn biểu mẫu và thao tác bàn phím cơ bản.
5. Build chạy cùng origin với FastAPI; kiểm thử hồi quy, kiểm tra giao diện trong trình duyệt, lưu bằng chứng và hướng dẫn chạy. Không thay dữ liệu UCI/model đã khóa hoặc tự push/deploy.

Kết quả là web app chạy local theo đề cương. Chưa triển khai Internet; câu hỏi triển khai của người dùng được ghi nhận để có thể bổ sung sau, không coi là yêu cầu thuê máy chủ hoặc xuất bản ngay. UI cảnh báo/ghi chú và nối cảnh báo thuộc công việc tiếp theo tuần 13.
