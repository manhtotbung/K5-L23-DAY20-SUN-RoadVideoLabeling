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
