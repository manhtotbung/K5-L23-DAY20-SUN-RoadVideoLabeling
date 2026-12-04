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


def run_yolo_prelabel(
    frames_dir: Path,
    out_xml: Path,
    model_name: str = "yolov8n.pt",
    conf: float = 0.25,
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
    fallback_tid = 10000

    for frame_idx, fp in enumerate(frame_paths):
        bgr = cv2.imread(str(fp))
        if bgr is None:
            continue

        results = model.track(
            source=bgr,
            persist=True,
            conf=conf,
            classes=target_classes,
            verbose=False,
        )
        if not results or results[0].boxes is None or len(results[0].boxes) == 0:
            continue

        boxes = results[0].boxes
        xyxy_arr = boxes.xyxy.cpu().numpy()
        cls_arr = boxes.cls.cpu().numpy().astype(int)
        id_arr = boxes.id.cpu().numpy().astype(int) if boxes.id is not None else None

        for i in range(len(xyxy_arr)):
            x1, y1, x2, y2 = [float(v) for v in xyxy_arr[i]]
            if (y2 - y1) < min_box_height:
                continue

            cls_id = int(cls_arr[i])
            if id_arr is not None:
                tid = int(id_arr[i])
            else:
                tid = fallback_tid
                fallback_tid += 1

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

            if tid not in tracks:
                tracks[tid] = Track(track_id=tid, label=label, shape_type="box")

            tracks[tid].observations[frame_idx] = ShapeObservation(
                frame=frame_idx,
                track_id=tid,
                label=label,
                shape_type="box",
                bbox=(x1, y1, x2, y2),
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
    parser = argparse.ArgumentParser(description="Task 2: Chạy YOLO + ByteTrack pre-label xuất CVAT video 1.1 XML.")
    parser.add_argument("--frames-dir", type=Path, required=True, help="Thư mục chứa 20 frame (VD: frames/c03)")
    parser.add_argument("--out", type=Path, required=True, help="File CVAT XML đầu ra")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Model Ultralytics YOLO (mặc định: yolov8n.pt)")
    parser.add_argument("--conf", type=float, default=0.25, help="Ngưỡng confidence")
    parser.add_argument("--no-stop-sign", action="store_true", help="Chỉ xuất traffic_light, bỏ qua stop sign")
    args = parser.parse_args()

    ann = run_yolo_prelabel(
        frames_dir=args.frames_dir,
        out_xml=args.out,
        model_name=args.model,
        conf=args.conf,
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
