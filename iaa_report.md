# Báo cáo Đồng thuận IAA (v0 → v1)

> File này được tự động điền khi chạy `python code/iaa_metrics.py ...`.

## 1. Thông tin overlap clips
- **Overlap 1 (`c01`):** Giao lộ có đèn, mật độ xe máy cao (`20 frame`)
- **Overlap 2 (`c02`):** Hẻm / vạch mờ, xe máy che vạch liên tục (`20 frame`)

## 2. Tổng hợp chỉ số v0 → v1

| Chỉ số | v0 (Round 1) | v1 (Round 2) | Thay đổi (Δ) | Ngưỡng mục tiêu |
| --- | ---: | ---: | ---: | --- |
| F1 trung bình (macro) | — | — | — | Gần 1.0 (≥ 0.85 so với team-gold) |
| Độ lệch đường vạch `lane` (px) | — | — | — | ≤ 5.0 px |
| Cohen's kappa thuộc tính | — | — | — | ≥ 0.80 (< 0.60 cần sửa guideline) |
| ID switch (tổng) | — | — | — | Càng thấp càng tốt (mục tiêu 0) |
| Flicker thuộc tính (tổng) | — | — | — | Càng thấp càng tốt (mục tiêu 0) |

## 3. Ba chỗ đồng thuận thấp nhất ở v0 (đầu vào Task 5)
1. *(Tự động liệt kê khi chạy `iaa_metrics.py`)*
2. *(Tự động liệt kê khi chạy `iaa_metrics.py`)*
3. *(Tự động liệt kê khi chạy `iaa_metrics.py`)*
