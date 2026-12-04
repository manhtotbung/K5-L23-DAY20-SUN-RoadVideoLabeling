# Báo cáo Đồng thuận IAA (v0)

## 1. Bảng tổng hợp chỉ số

| Chỉ số | v0 | Ngưỡng mục tiêu |
| --- | ---: | --- |
| F1 tổng (micro) | 0.799 | Gần 1.0 |
| F1 trung bình (macro) | 0.857 | Gần 1.0 |
| Độ lệch đường vạch (px) | 5.95 px | ≤ 5.0 px |
| Cohen's kappa trung bình | 0.895 | ≥ 0.80 (< 0.60 sửa quy tắc) |
| ID switch (tổng) | 3 | Càng thấp càng tốt |
| Flicker (tổng) | 4 | Càng thấp càng tốt |

## 2. Chi tiết F1 theo lớp (v0)

| Lớp | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `crosswalk` | 24 | 0 | 0 | 1.000 | 1.000 | **1.000** |
| `drivable` | 89 | 31 | 31 | 0.742 | 0.742 | **0.742** |
| `lane` | 54 | 3 | 3 | 0.947 | 0.947 | **0.947** |
| `traffic_light` | 126 | 54 | 54 | 0.700 | 0.700 | **0.700** |
| `traffic_sign` | 109 | 13 | 13 | 0.893 | 0.893 | **0.893** |

## 3. Cohen's kappa theo thuộc tính (v0)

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
| `traffic_light.color` | 0.983 | Tốt (≥0.8) |
| `traffic_light.edge_zone` | 1.000 | Tốt (≥0.8) |
| `traffic_light.facing` | 0.333 | Thấp (<0.6) — cần sửa guideline |
| `traffic_light.occluded` | 1.000 | Tốt (≥0.8) |
| `traffic_light.type` | 1.000 | Tốt (≥0.8) |
| `traffic_sign.edge_zone` | 1.000 | Tốt (≥0.8) |
| `traffic_sign.facing` | 1.000 | Tốt (≥0.8) |
| `traffic_sign.group` | 0.428 | Thấp (<0.6) — cần sửa guideline |
| `traffic_sign.occluded` | 1.000 | Tốt (≥0.8) |

## 4. Ba chỗ đồng thuận thấp nhất (v0)

1. Thuộc tính `traffic_light.facing`: Cohen's kappa = 0.333
2. Thuộc tính `traffic_sign.group`: Cohen's kappa = 0.428
3. Lớp `traffic_light`: F1 = 0.700 (TP=126, FP=54, FN=54)
