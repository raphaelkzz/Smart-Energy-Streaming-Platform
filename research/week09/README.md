# Tuần 9 — Nhãn thử nghiệm và cảnh báo ngưỡng cố định

Ngày thực hiện: 06/11/2026. Mục tiêu là có bộ tình huống tái lập và mốc đánh giá, **không phải** đạt độ chính xác cảnh báo 100%.

## Dữ liệu và cách tạo nhãn

Đọc lại 347.520 số đo UCI đã kiểm ở tuần 3. Dữ liệu gốc không đổi; bản sao có nhãn tại `artifacts/week09/uci_labeled.csv` thêm giá trị trước khi chèn, ID sự kiện và loại bất thường. Giữ nguyên split, giờ nguồn, công tơ và metadata. Không sửa 208.500 dòng train hoặc 1.920 dòng ngày đổi giờ.

`CONFIG.json` khóa seed 22133031, ba độ dài 1/8/4 khoảng và khoảng cách vị trí bắt đầu tối thiểu 96 khoảng. Mỗi công tơ, mỗi phần validation/test chèn một sự kiện mỗi loại, tổng 120 sự kiện, 520 điểm:

| Loại | Thời lượng | Công suất sau chèn |
|---|---|---|
| Tăng vọt | 1 khoảng, 15 phút | 3 × giá trị gốc + mức nền |
| Tải cao kéo dài | 8 khoảng, 2 giờ | 1,8 × giá trị gốc + 0,25 × mức nền |
| Tải cao ở giờ nền thấp | 4 khoảng, 1 giờ | Giá trị gốc + 2 × mức nền |

Mức nền = max(1 kW, trung vị **train hợp lệ** của công tơ). Giờ nền thấp chọn theo trung vị từng giờ trên train, hòa thì chọn giờ nhỏ hơn. Vị trí ngẫu nhiên trong từng split, không trùng nhau, không ở ngày DST. Không chọn lại biên độ hoặc vị trí theo điểm test.

Đây là biến đổi có kiểm soát trên dữ liệu thật, không thay bộ nguồn bằng dữ liệu tự sinh. Nhãn không chứng minh rò điện, trộm điện hay hỏng thiết bị; UCI không cung cấp nhãn sự cố thực đã xác minh.

## Chấm cảnh báo

Giữ baseline đã chốt ở tuần 2: cảnh báo khi công suất ≥50 kW hoặc bằng 0. Một số đo logic tương ứng một khoảng 15 phút nên min/max trong khoảng chính là giá trị đó.

- Theo điểm: TP/FP/FN, precision, recall và F1 so với vị trí chèn. FP ở đây chỉ là **ngoài nhãn chèn**, không phải số báo sai thực địa.
- Theo sự kiện: gộp cảnh báo liên tiếp cùng công tơ; không nối qua điểm bị loại. Ghép một-một theo IoU ≥0,1, ưu tiên IoU lớn hơn, hòa theo thứ tự thời gian. Không dùng point-adjustment để biến cả sự kiện thành đúng khi chỉ phát hiện một điểm.
- Báo số cảnh báo ngoài vùng chèn trên công tơ-ngày và thời gian tới điểm cảnh báo đầu tiên trong mỗi sự kiện. Thời gian tính bằng khoảng nguồn 15 phút, không phải tốc độ replay.
- Tính thêm cảnh báo trên dữ liệu nguyên bản tại cùng vùng nhãn để thấy mức nền vốn đã kích hoạt ngưỡng. Không coi đó là nhãn thật của dữ liệu nguyên bản.

## Kết quả baseline

| Tập | TP / FP theo nhãn / FN (điểm) | Precision | Recall | F1 | Sự kiện ghép được |
|---|---|---:|---:|---:|---:|
| Validation | 210 / 29.031 / 50 | 0,72% | 80,77% | 1,42% | 31 / 60 |
| Test | 217 / 29.419 / 43 | 0,73% | 83,46% | 1,45% | 30 / 60 |

Ngoài vùng chèn có khoảng 40,25 và 40,78 điểm cảnh báo/công tơ-ngày tương ứng. Ngưỡng 50 kW khá thấp so với một số công tơ UCI, nên nhiều điểm nguyên bản đã bị cảnh báo. Kết quả này là lý do cần kiểm tra ngưỡng theo công tơ/giờ ở tuần 10, **chưa phải bằng chứng Median/MAD tốt hơn**. Không chỉnh baseline sau khi thấy test để tăng điểm.

Số liệu gốc và thống kê train ở [verification.json](verification.json). Kiểm độc lập checksum, giữ nguyên dữ liệu và đếm TP/FP/FN bằng `scripts/verify_anomalies_week09.py`. Mẫu tích hợp gồm tất cả 520 điểm được chèn cùng 480 điểm lân cận, tổng 1.000 số đo; lịch phát giữ các khoảng trống thời gian, dùng để kiểm bảo toàn giá trị qua pipeline, không thay cho tập chấm điểm đầy đủ.

## Chạy lại

```powershell
.\artifacts\research_runtime\Scripts\python.exe scripts/verify_anomalies_week09.py
.\artifacts\research_runtime\Scripts\python.exe scripts/research_services.py flink
.\artifacts\research_runtime\Scripts\python.exe scripts/research_runner.py --engine flink --scenario A_labeled --run-id nhan-lan-moi
```

Xem [hướng dẫn chung](../README.md) và bảng nghiệm thu bổ sung để biết kết quả hai nhánh. Tuần 9 chưa cung cấp cảnh báo qua API/UI khách hàng; phần đó thuộc tuần 11–13. Bước kế tiếp là triển khai Median/MAD, chỉ chọn tham số trên validation và khóa trước đánh giá test.
