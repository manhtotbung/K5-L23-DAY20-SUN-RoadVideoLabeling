"""Task 2 · Chạy pre-label bằng Ultralytics YOLO + ByteTrack và xuất chuẩn CVAT for video 1.1 XML.

Ánh xạ COCO → Road v2.0:
  - COCO class 9  (traffic light) → label `traffic_light` (+ heuristic HSV ước lượng màu red/yellow/green/off/unknown)
  - COCO class 11 (stop sign)     → label `traffic_sign`  (group = prohibitory)

Lưu ý (đúng trọng tâm Task 2):
  Model học trên COCO KHÔNG nhận ra lane, drivable, crosswalk và đa số biển báo QCVN 41 Việt Nam.
  Kết quả bỏ sót / sai này chính là số liệu thực nghiệm quan trọng để nhóm ghi vào prelabel_report.md và Slide 1.

Cách dùng:
  python code/prelabel_yolo.py --frames-dir frames/c03 --out cvat_export/teamA_c03_prelabel.xml --model yolov8n.pt --conf 0.25
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List

import cv2
import numpy as np
from PIL import Image

from cvat_video_parser import ShapeObservation, Track, VideoAnnotation, write_cvat_video_xml


COCO_TRAFFIC_LIGHT = 9
COCO_STOP_SIGN = 11


def estimate_traffic_light_color(bgr_img: np.ndarray, x1: float, y1: float, x2: float, y2: float) -> str:
    """Heuristic HSV đơn giản ước lượng màu đèn đang sáng trong hộp bounding box."""
    h_img, w_img = bgr_img.shape[:2]
    ix1, iy1 = max(0, int(round(x1))), max(0, int(round(y1)))
    ix2, iy2 = min(w_img, int(round(x2))), min(h_img, int(round(y2)))
    if ix2 - ix1 < 4 or iy2 - iy1 < 4:
        return "unknown"

    crop = bgr_img[iy1:iy2, ix1:ix2]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    bright = (v > 140) & (s > 80)
    if int(bright.sum()) < max(3, int(0.02 * crop.shape[0] * crop.shape[1])):
        return "off"

    red_mask = bright & ((h <= 12) | (h >= 165))
    yellow_mask = bright & (h >= 15) & (h <= 38)
    green_mask = bright & (h >= 42) & (h <= 98)

    counts = {
        "red": int(red_mask.sum()),
        "yellow": int(yellow_mask.sum()),
        "green": int(green_mask.sum()),
    }
    best_color, best_px = max(counts.items(), key=lambda kv: kv[1])
    if best_px == 0:
        return "unknown"
    return best_color


def _box_iou(b1: tuple, b2: tuple) -> float:
    x1 = max(b1[0], b2[0])
    y1 = max(b1[1], b2[1])
    x2 = min(b1[2], b2[2])
    y2 = min(b1[3], b2[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    a1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    a2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    return inter / max(a1 + a2 - inter, 1e-6)


def _box_center_dist(b1: tuple, b2: tuple) -> float:
    cx1, cy1 = 0.5 * (b1[0] + b1[2]), 0.5 * (b1[1] + b1[3])
    cx2, cy2 = 0.5 * (b2[0] + b2[2]), 0.5 * (b2[1] + b2[3])
    return float(((cx1 - cx2) ** 2 + (cy1 - cy2) ** 2) ** 0.5)


def run_yolo_prelabel(
    frames_dir: Path,
    out_xml: Path,
    model_name: str = "yolov8n.pt",
    conf: float = 0.20,
    imgsz: int = 1280,
    min_box_height: float = 8.0,
    include_stop_sign: bool = True,
) -> VideoAnnotation:
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise RuntimeError("Thiếu thư viện ultralytics. Cài bằng: pip install ultralytics") from exc

    frame_paths = sorted(frames_dir.glob("*.jpg"))
    if not frame_paths:
        raise FileNotFoundError(f"Không có ảnh .jpg nào trong {frames_dir}")

    with Image.open(frame_paths[0]) as im:
        width, height = im.size

    target_classes = [COCO_TRAFFIC_LIGHT]
    if include_stop_sign:
        target_classes.append(COCO_STOP_SIGN)

    model = YOLO(model_name)
    tracks: Dict[int, Track] = {}
    # Simple 5fps IoU + centroid association tracker (avoids ByteTrack dropping conf 0.18..0.49 on 5fps video)
    active_tracks: Dict[int, dict] = {}
    next_tid = 1

    for frame_idx, fp in enumerate(frame_paths):
        bgr = cv2.imread(str(fp))
        if bgr is None:
            continue

        results = model.predict(
            source=bgr,
            conf=conf,
            imgsz=imgsz,
            classes=target_classes,
            verbose=False,
        )
        if not results or results[0].boxes is None or len(results[0].boxes) == 0:
            continue

        boxes = results[0].boxes
        xyxy_arr = boxes.xyxy.cpu().numpy()
        cls_arr = boxes.cls.cpu().numpy().astype(int)

        used_tids = set()
        for i in range(len(xyxy_arr)):
            x1, y1, x2, y2 = [float(v) for v in xyxy_arr[i]]
            if (y2 - y1) < min_box_height:
                continue

            cls_id = int(cls_arr[i])
            if cls_id == COCO_TRAFFIC_LIGHT:
                label = "traffic_light"
                color = estimate_traffic_light_color(bgr, x1, y1, x2, y2)
                attrs = {
                    "color": color,
                    "type": "vehicle",
                    "facing": "front",
                    "edge_zone": "false",
                }
            elif cls_id == COCO_STOP_SIGN:
                label = "traffic_sign"
                attrs = {
                    "group": "prohibitory",
                    "facing": "front",
                    "edge_zone": "false",
                }
            else:
                continue

            bbox = (x1, y1, x2, y2)
            best_tid = None
            best_cost = 1e9
            for tid, state in active_tracks.items():
                if tid in used_tids or state["label"] != label:
                    continue
                gap = frame_idx - state["last_frame"]
                if gap <= 0 or gap > 2:
                    continue
                iou = _box_iou(bbox, state["bbox"])
                dist = _box_center_dist(bbox, state["bbox"])
                max_dist = max(65.0, 2.5 * max(y2 - y1, x2 - x1)) * gap
                if iou >= 0.12 or dist <= max_dist:
                    cost = dist - 100.0 * iou
                    if cost < best_cost:
                        best_cost = cost
                        best_tid = tid

            if best_tid is None:
                tid = next_tid
                next_tid += 1
            else:
                tid = best_tid

            used_tids.add(tid)
            active_tracks[tid] = {"label": label, "bbox": bbox, "last_frame": frame_idx}

            if tid not in tracks:
                tracks[tid] = Track(track_id=tid, label=label, shape_type="box")

            tracks[tid].observations[frame_idx] = ShapeObservation(
                frame=frame_idx,
                track_id=tid,
                label=label,
                shape_type="box",
                bbox=bbox,
                occluded=False,
                keyframe=True,
                attributes=attrs,
            )

    ann = VideoAnnotation(
        task_name=frames_dir.name,
        num_frames=len(frame_paths),
        width=width,
        height=height,
        tracks=tracks,
    )
    write_cvat_video_xml(ann, out_xml)
    return ann


def main() -> int:
    parser = argparse.ArgumentParser(description="Task 2: Chạy YOLO + 5fps tracker pre-label xuất CVAT video 1.1 XML.")
    parser.add_argument("--frames-dir", type=Path, required=True, help="Thư mục chứa 20 frame (VD: frames/c03)")
    parser.add_argument("--out", type=Path, required=True, help="File CVAT XML đầu ra")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Model Ultralytics YOLO (mặc định: yolov8n.pt)")
    parser.add_argument("--conf", type=float, default=0.20, help="Ngưỡng confidence")
    parser.add_argument("--imgsz", type=int, default=1280, help="Kích thước ảnh đầu vào (mặc định: 1280)")
    parser.add_argument("--no-stop-sign", action="store_true", help="Chỉ xuất traffic_light, bỏ qua stop sign")
    args = parser.parse_args()

    ann = run_yolo_prelabel(
        frames_dir=args.frames_dir,
        out_xml=args.out,
        model_name=args.model,
        conf=args.conf,
        imgsz=args.imgsz,
        include_stop_sign=not args.no_stop_sign,
    )
    print(f"[OK] Đã xuất pre-label CVAT XML: {args.out}")
    print(f"     Frames: {ann.num_frames} | Số track phát hiện: {len(ann.tracks)}")
    for tid, tr in sorted(ann.tracks.items()):
        fs = tr.sorted_frames()
        print(f"     - Track #{tid:3d} [{tr.label}] frames {fs[0]}..{fs[-1]} (n={len(fs)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
