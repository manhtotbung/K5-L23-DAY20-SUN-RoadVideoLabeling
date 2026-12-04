# Đánh giá Pre-label (Task 2)

- **Clip thử nghiệm:** `c10`
- **Model đã chọn:** `yolov8n (COCO, imgsz=1280, conf=0.15) + 5fps tracker`
- **Phạm vi đếm:** 10 track đầu tiên (tổng pre-label: 15 track; tổng sau sửa: 7 track)

## 1. Bảng đếm giữ / sửa / xoá / bỏ sót

| Hạng mục | Số track | Tỉ lệ (%) | Diễn giải |
| --- | ---: | ---: | --- |
| **Giữ (Accept)** | 0 | 0.0% | Đúng nhãn, thuộc tính và hình sát (không cần sửa) |
| **Sửa (Edit)** | 4 | 40.0% | Phải chỉnh lại khung, thuộc tính hoặc số frame |
| **Xoá (Delete)** | 6 | 60.0% | Nhãn sai / thừa (đèn quảng cáo, đếm ngược, biển giả) |
| **Bỏ sót (Missed)** | 4 | — | Không tính vào mẫu số 10 track; theo lớp: `drivable`: 1, `lane`: 2, `traffic_sign`: 1 |
| **ID switch trước khi sửa** | 2 | — | Số lần tracker đổi ID trên cùng 1 vật |

## 2. Chi tiết từng track pre-label được đánh giá

| Pre Track ID | Lớp | Khớp Edited Track | Phân loại |
| ---: | --- | ---: | --- |
| 1 | `traffic_sign` | 4 | **edit** |
| 2 | `traffic_light` | — | **delete** |
| 3 | `traffic_light` | 5 | **edit** |
| 4 | `traffic_sign` | 4 | **edit** |
| 5 | `traffic_light` | — | **delete** |
| 6 | `traffic_light` | — | **delete** |
| 7 | `traffic_light` | — | **delete** |
| 8 | `traffic_light` | — | **delete** |
| 9 | `traffic_light` | 5 | **edit** |
| 10 | `traffic_light` | — | **delete** |

## 3. Ba chỗ model bỏ sót / sai điển hình trên cảnh Việt Nam
1. **Bỏ sót toàn bộ phần tử mặt đường (`lane`, `drivable`, `crosswalk`):** Model `yolov8n` học trên COCO không có lớp vạch làn, mặt đường hay vạch ngựa vằn (`c10` bỏ sót 1 `drivable`, 2 `lane`, 1 biển chỉ dẫn xanh `traffic_sign`).
2. **Nhầm biển cấm đỏ-xanh Việt Nam thành đèn giao thông ban đêm & ID switch (`c10`):** Biển cấm dừng đỗ `P.130` bên phải bị nhận nhầm thành `traffic_light` màu đỏ ở các track `#2, #7, #8` (3/6 track phải xoá), đồng thời bị đứt ID giữa track `#1` (`f00–f02`) và `#4` (`f05–f06`) → 2 ID switch trên 10 track đầu.
3. **Nhiễu đèn đường/biển trang trí & sai màu HSV (`c10`, đối chứng phụ `c03`):** Ban đêm ở `c10`, đèn toà nhà/đèn đường gây 3 track giả (`#5, #6, #10`) và heuristic HSV đọc đèn đỏ thành `yellow`; kiểm thử đối chứng trên `c03` (4 track) cho thấy COCO còn nhận nhầm trụ hoa trang trí `"2020"` vòng xoay thành `stop sign` và `traffic_light`.

## 4. Chốt Pre-label cho Round 1
- Giữ `yolov8n (COCO, imgsz=1280, conf=0.15) + 5fps tracker` làm pre-label **tham khảo phụ** cho `traffic_light` ở cảnh ban ngày giao lộ lớn. Trên `c01` model cho 24 track ứng viên; trên `c10` ban đêm chỉ đạt 40.0% giữ+sửa hữu ích và 60.0% phải xoá.
- Toàn bộ 5 lớp (`lane`, `drivable`, `crosswalk`, `traffic_sign`, và tinh chỉnh `traffic_light`) được gán bằng **keyframe + nội suy (interpolation)** trong CVAT để bảo đảm không nhiễm lỗi từ model nước ngoài.
