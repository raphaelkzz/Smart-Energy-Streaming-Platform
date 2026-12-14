# Smart Energy UI

Giao diện React/Vite của tuần 12. Đọc API FastAPI tuần 11, không sinh dữ liệu điện năng mẫu.

Từ thư mục gốc dự án:

```powershell
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend test
pnpm --dir frontend build
```

Sau khi build, khởi động API theo [hướng dẫn tuần 12](../research/week12/README.md), mở `http://127.0.0.1:8000/ui/`. `dist/` và `node_modules/` không đưa vào Git; giữ `pnpm-lock.yaml` để cài lại. Thư viện React, CSS và biểu đồ được đóng gói cục bộ, không cần tải font/chart từ CDN lúc sử dụng.

Phát triển: `pnpm --dir frontend dev`; API vẫn cần chạy ở `127.0.0.1:8000`. Vite proxy `/auth`, `/meters`, `/summary` đến API. Bản build được FastAPI phục vụ cùng origin ở `/ui/`, không mở CORS rộng.

- `src/main.jsx`: đăng nhập, tổng quan, chi tiết công tơ, biểu đồ và bảng.
- `src/data.js`: gọi API, quy đổi ngày cuối bao gồm, tải đủ các trang và cộng điện năng từng ngày.
- `src/style.css`: bố cục máy tính/điện thoại và trạng thái focus.
- `src/*.test.*`: kiểm tra bộ lọc ngày, phân trang API, quyền, lỗi, hết phiên và phản hồi cũ.

Token chỉ giữ trong bộ nhớ, tải lại trang phải đăng nhập lại. Kiểm soát quyền thực tế nằm ở API; việc ẩn công tơ trên giao diện không thay thế kiểm tra phía máy chủ. Cảnh báo/xác nhận/ghi chú chưa nằm trong UI tuần 12. Chưa deploy Internet.
