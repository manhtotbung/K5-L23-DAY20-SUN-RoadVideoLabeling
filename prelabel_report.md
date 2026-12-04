# Đánh giá Pre-label (Task 2)

> Chạy `python code/eval_prelabel.py ...` để tự động cập nhật bảng số liệu thực tế của nhóm.

- **Clip thử nghiệm:** `c03` (20 frame, giao lộ có đèn)
- **Model đã chọn:** `yolov8n` (pre-trained COCO + ByteTrack tracker, chạy CPU)
- **Áp dụng cho lớp:** `traffic_light` (COCO `traffic light` + heuristic màu HSV), `traffic_sign` (COCO `stop sign` → chỉ một phần nhỏ biển Việt Nam)

## 1. Bảng đếm trên 10 track đầu tiên

| Hạng mục | Số lượng | Tỉ lệ (%) | Ghi chú |
| --- | ---: | ---: | --- |
| **Giữ (Accept)** | 0 | 0.0% | *(Cập nhật sau khi chạy `eval_prelabel.py`)* |
| **Sửa (Edit)** | 0 | 0.0% | |
| **Xoá (Delete)** | 0 | 0.0% | |
| **Bỏ sót (Missed)** | 0 | — | Track người phải vẽ thêm |
| **ID switch trước khi sửa** | 0 | — | Số lần đổi ID trên cùng vật |

## 2. Ba chỗ model bỏ sót / sai điển hình trên cảnh Việt Nam
1. **Lớp phần tử mặt đường (`lane`, `drivable`, `crosswalk`):** Model detection COCO hoàn toàn không dự đoán được vạch làn, vùng xe chạy và vạch ngựa vằn.
2. **Hệ thống biển báo Việt Nam (QCVN 41):** COCO chỉ có lớp `stop sign`, bỏ sót toàn bộ biển cấm xe/cấm đỗ, biển hiệu lệnh, biển cảnh báo, biển chỉ dẫn và biển phụ Việt Nam.
3. **Màu đèn & đèn đếm ngược:** Model không dự đoán màu đèn (`red/yellow/green/off`), dễ bắt nhầm bảng đếm ngược hoặc đèn quảng cáo/đèn hậu xe thành `traffic_light`.

## 3. Quyết định Pre-label cho Round 1
- Dùng `yolov8n` làm pre-label **chỉ cho `traffic_light`** (giảm thao tác vẽ hộp ban đầu), tắt hoặc lọc bỏ `stop sign` sai; các lớp `lane`, `drivable`, `crosswalk`, `traffic_sign` vẽ bằng **keyframe + nội suy (interpolation)** trong CVAT.
- Ghi nhớ nguyên tắc: không giữ nguyên pre-label mà không kiểm kỹ từng track (tỉ lệ sửa = 0 là dấu hiệu cảnh báo chưa kiểm tra).
