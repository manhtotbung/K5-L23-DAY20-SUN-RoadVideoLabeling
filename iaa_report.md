# Báo cáo Đồng thuận IAA (v0 → v1)

## 1. Bảng tổng hợp chỉ số

| Chỉ số | v0 | v1 | Thay đổi (Δ) | Ngưỡng mục tiêu |
| --- | ---: | ---: | ---: | --- |
| F1 tổng (micro) | 0.799 | 0.986 | +0.187 | Gần 1.0 |
| F1 trung bình (macro) | 0.857 | 0.991 | +0.134 | Gần 1.0 |
| Độ lệch đường vạch (px) | 5.95 px | 2.33 px | -3.62 px | ≤ 5.0 px |
| Cohen's kappa trung bình | 0.895 | 0.976 | +0.080 | ≥ 0.80 (< 0.60 sửa quy tắc) |
| ID switch (tổng) | 3 | 0 | -3 | Càng thấp càng tốt |
| Flicker (tổng) | 4 | 0 | -4 | Càng thấp càng tốt |

## 2. Chi tiết F1 theo lớp (v1)

| Lớp | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `crosswalk` | 24 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| `drivable` | 120 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| `lane` | 60 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| `traffic_light` | 174 | 4 | 2 | 0.978 | 0.989 | **0.983** |
| `traffic_sign` | 127 | 2 | 6 | 0.985 | 0.955 | **0.970** |

## 3. Cohen's kappa theo thuộc tính (v1)

| Thuộc tính | Cohen's kappa | Nhận xét |
| --- | ---: | --- |
| `crosswalk.occluded` | 1.000 | Tốt (≥0.8) |
| `drivable.area_type` | 1.000 | Tốt (≥0.8) |
| `drivable.occluded` | 1.000 | Tốt (≥0.8) |
| `lane.color` | 1.000 | Tốt (≥0.8) |
| `lane.kind` | 1.000 | Tốt (≥0.8) |
| `lane.occluded` | 1.000 | Tốt (≥0.8) |
| `lane.position` | 1.000 | Tốt (≥0.8) |
| `lane.style` | 1.000 | Tốt (≥0.8) |
| `traffic_light.color` | 1.000 | Tốt (≥0.8) |
| `traffic_light.edge_zone` | 1.000 | Tốt (≥0.8) |
| `traffic_light.facing` | 0.709 | Trung bình (0.6–0.8) |
| `traffic_light.occluded` | 1.000 | Tốt (≥0.8) |
| `traffic_light.type` | 1.000 | Tốt (≥0.8) |
| `traffic_sign.edge_zone` | 1.000 | Tốt (≥0.8) |
| `traffic_sign.facing` | 1.000 | Tốt (≥0.8) |
| `traffic_sign.group` | 1.000 | Tốt (≥0.8) |
| `traffic_sign.occluded` | 1.000 | Tốt (≥0.8) |

## 4. Ba chỗ đồng thuận thấp nhất (v1)

1. Thuộc tính `traffic_light.facing`: Cohen's kappa = 0.709
2. Lớp `traffic_sign`: F1 = 0.970 (TP=127, FP=2, FN=6)
3. Lớp `traffic_light`: F1 = 0.983 (TP=174, FP=4, FN=2)

## 5. So sánh với Team-Gold (Rubric Chất lượng nhãn)

- **F1 so với team-gold (micro):** `0.993` → quy đổi thang 13 điểm: **13.00 / 13.0**
- **Độ lệch đường vạch so với team-gold:** `1.58 px`
- **ID switch so với team-gold:** `0`

## 6. Nhận xét nhanh

- F1 và kappa tăng mạnh ở v1 chủ yếu vì guideline v1 đã chốt rõ 3 ca hay gây lệch: tách đồng hồ đếm ngược khỏi `traffic_light` (CR-sun-01), chốt ngưỡng che ≤ 3 frame cho `lane` (CR-sun-02), và dừng `drivable` ở mép ngoài hàng xe đỗ (CR-sun-03). Sau khi thống nhất, `lane`, `drivable`, `crosswalk` đạt F1 = 1.000 và ID switch/flicker về 0.
- Điểm còn thấp nhất là `traffic_light.facing` (kappa 0.709); `traffic_sign` và `traffic_light` cũng chưa tuyệt đối (F1 0.970 và 0.983). Đây là các lớp có biển/đèn nhỏ, dễ bị che hoặc ảnh đêm tối nên cần lưu ý khi duyệt CR.
- Kết luận: v1 đủ đồng thuận để dùng làm nhãn chung; phần nên theo dõi tiếp là góc quay đèn/biển (`facing`) và các biển nhỏ bị che.
