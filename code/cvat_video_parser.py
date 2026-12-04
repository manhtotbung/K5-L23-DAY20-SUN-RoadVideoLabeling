"""Parser, writer và hàm hình học dùng chung cho CVAT for video 1.1 XML.

Hỗ trợ:
  - Đọc trực tiếp file .xml hoặc file .zip export từ CVAT (tự tìm annotations.xml bên trong).
  - Đọc <track id="..." label="..."> với <box>, <polyline>, <polygon> và <attribute name="...">.
  - Bỏ qua các shape có outside="1" đúng yêu cầu Mục 11.
  - Ghi file CVAT for video 1.1 XML hợp lệ (tự chèn outside="1" khi kết thúc track).
  - Các hàm đo hình học không phụ thuộc shapely: box_iou, polygon_iou (cv2.fillPoly ROI), polyline_mean_distance.
"""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import cv2
import numpy as np


Point = Tuple[float, float]
BBox = Tuple[float, float, float, float]  # (xtl, ytl, xbr, ybr)


# Schema chuẩn cho 5 lớp chính Road v2.0 (khớp guideline_v0.md & road_v2_labels.json)
CORE_5_SCHEMA: Dict[str, dict] = {
    "lane": {
        "shape_type": "polyline",
        "attributes": {
            "position": ["L1", "R1", "L2", "R2", "other"],
            "style": ["solid", "dashed"],
            "color": ["white", "yellow", "other"],
            "kind": ["single", "double"],
        },
        "static_attrs": ("color", "kind"),
        "dynamic_attrs": ("position", "style"),
    },
    "drivable": {
        "shape_type": "polygon",
        "attributes": {
            "area_type": ["direct", "alternative"],
        },
        "static_attrs": ("area_type",),
        "dynamic_attrs": (),
    },
    "traffic_light": {
        "shape_type": "box",
        "attributes": {
            "color": ["red", "yellow", "green", "off", "unknown"],
            "type": ["vehicle", "pedestrian", "beacon"],
            "facing": ["front", "side", "back"],
            "edge_zone": ["true", "false"],
        },
        "static_attrs": ("type", "facing"),
        "dynamic_attrs": ("color",),
    },
    "traffic_sign": {
        "shape_type": "box",
        "attributes": {
            "group": ["prohibitory", "mandatory", "warning", "information", "supplementary", "other"],
            "facing": ["front", "side", "back"],
            "edge_zone": ["true", "false"],
        },
        "static_attrs": ("group", "facing"),
        "dynamic_attrs": (),
    },
    "crosswalk": {
        "shape_type": "polygon",
        "attributes": {},
        "static_attrs": (),
        "dynamic_attrs": (),
    },
}

EXTRA_4_SCHEMA: Dict[str, dict] = {
    "road_curb": {"shape_type": "polyline", "attributes": {}, "static_attrs": (), "dynamic_attrs": ()},
    "stop_line": {"shape_type": "polyline", "attributes": {}, "static_attrs": (), "dynamic_attrs": ()},
    "road_arrow": {"shape_type": "polygon", "attributes": {}, "static_attrs": (), "dynamic_attrs": ()},
    "road_text": {"shape_type": "polygon", "attributes": {}, "static_attrs": (), "dynamic_attrs": ()},
}

ALL_ROAD_V2_SCHEMA: Dict[str, dict] = {**CORE_5_SCHEMA, **EXTRA_4_SCHEMA}


@dataclass
class ShapeObservation:
    frame: int
    track_id: int
    label: str
    shape_type: str  # "box" | "polyline" | "polygon"
    bbox: Optional[BBox] = None
    points: List[Point] = field(default_factory=list)
    occluded: bool = False
    keyframe: bool = True
    attributes: Dict[str, str] = field(default_factory=dict)

    def centroid(self) -> Point:
        if self.shape_type == "box" and self.bbox is not None:
            x1, y1, x2, y2 = self.bbox
            return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)
        if self.points:
            xs = [p[0] for p in self.points]
            ys = [p[1] for p in self.points]
            return (sum(xs) / len(xs), sum(ys) / len(ys))
        return (0.0, 0.0)

    def box_height(self) -> float:
        if self.bbox is not None:
            return max(0.0, self.bbox[3] - self.bbox[1])
        return 0.0


@dataclass
class Track:
    track_id: int
    label: str
    shape_type: str
    observations: Dict[int, ShapeObservation] = field(default_factory=dict)

    def sorted_frames(self) -> List[int]:
        return sorted(self.observations.keys())


@dataclass
class VideoAnnotation:
    task_name: str
    num_frames: int
    width: int
    height: int
    tracks: Dict[int, Track] = field(default_factory=dict)

    def frames_index(self) -> Dict[int, List[ShapeObservation]]:
        by_frame: Dict[int, List[ShapeObservation]] = {}
        for tr in self.tracks.values():
            for f_idx, obs in tr.observations.items():
                by_frame.setdefault(f_idx, []).append(obs)
        return by_frame

    def all_frames(self) -> List[int]:
        frames = set()
        for tr in self.tracks.values():
            frames.update(tr.observations.keys())
        if self.num_frames > 0:
            frames.update(range(self.num_frames))
        return sorted(frames)


def _parse_points(points_str: str) -> List[Point]:
    pts: List[Point] = []
    for token in (points_str or "").strip().split(";"):
        token = token.strip()
        if not token:
            continue
        x_s, y_s = token.split(",")
        pts.append((float(x_s), float(y_s)))
    return pts


def _format_points(pts: Sequence[Point]) -> str:
    return ";".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def _read_xml_bytes(path: Path) -> bytes:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path, "r") as zf:
            xml_names = [n for n in zf.namelist() if n.lower().endswith(".xml")]
            if not xml_names:
                raise ValueError(f"File zip không chứa file .xml: {path}")
            return zf.read(xml_names[0])
    return path.read_bytes()


def load_cvat_video_xml(path: Path) -> VideoAnnotation:
    """Đọc file CVAT for video 1.1 (.xml hoặc .zip), bỏ qua các shape có outside='1'."""
    root = ET.fromstring(_read_xml_bytes(path))

    task_name = path.stem
    num_frames = 0
    width, height = 1280, 720

    meta_task = root.find("./meta/task") or root.find("./meta/job")
    if meta_task is not None:
        name_el = meta_task.find("name")
        if name_el is not None and name_el.text:
            task_name = name_el.text.strip()
        size_el = meta_task.find("size")
        if size_el is not None and size_el.text:
            num_frames = int(size_el.text.strip())
        orig = meta_task.find("original_size")
        if orig is not None:
            w_el, h_el = orig.find("width"), orig.find("height")
            if w_el is not None and w_el.text:
                width = int(w_el.text.strip())
            if h_el is not None and h_el.text:
                height = int(h_el.text.strip())

    tracks: Dict[int, Track] = {}
    max_frame_seen = -1

    for tr_el in root.findall("track"):
        tid = int(tr_el.attrib["id"])
        label = tr_el.attrib["label"].strip()
        track_obs: Dict[int, ShapeObservation] = {}
        detected_shape_type = ""

        for child in tr_el:
            tag = child.tag.lower()
            if tag not in ("box", "polyline", "polygon"):
                continue
            # Mục 11: bỏ qua shape có outside="1"
            if child.attrib.get("outside", "0") == "1":
                continue

            frame_idx = int(child.attrib["frame"])
            max_frame_seen = max(max_frame_seen, frame_idx)
            occluded = child.attrib.get("occluded", "0") == "1"
            keyframe = child.attrib.get("keyframe", "1") == "1"

            attrs: Dict[str, str] = {}
            for attr_el in child.findall("attribute"):
                aname = attr_el.attrib.get("name", "").strip()
                aval = (attr_el.text or "").strip()
                if aname:
                    attrs[aname] = aval

            bbox: Optional[BBox] = None
            pts: List[Point] = []
            if tag == "box":
                bbox = (
                    float(child.attrib["xtl"]),
                    float(child.attrib["ytl"]),
                    float(child.attrib["xbr"]),
                    float(child.attrib["ybr"]),
                )
            else:
                pts = _parse_points(child.attrib.get("points", ""))

            detected_shape_type = tag
            track_obs[frame_idx] = ShapeObservation(
                frame=frame_idx,
                track_id=tid,
                label=label,
                shape_type=tag,
                bbox=bbox,
                points=pts,
                occluded=occluded,
                keyframe=keyframe,
                attributes=attrs,
            )

        if track_obs:
            tracks[tid] = Track(
                track_id=tid,
                label=label,
                shape_type=detected_shape_type,
                observations=track_obs,
            )

    if num_frames == 0 and max_frame_seen >= 0:
        num_frames = max_frame_seen + 1

    return VideoAnnotation(
        task_name=task_name,
        num_frames=num_frames,
        width=width,
        height=height,
        tracks=tracks,
    )


def write_cvat_video_xml(ann: VideoAnnotation, out_path: Path) -> Path:
    """Xuất đối tượng VideoAnnotation ra chuẩn CVAT for video 1.1 XML."""
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"

    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = ann.task_name
    ET.SubElement(task, "size").text = str(ann.num_frames)
    ET.SubElement(task, "mode").text = "interpolation"
    orig = ET.SubElement(task, "original_size")
    ET.SubElement(orig, "width").text = str(ann.width)
    ET.SubElement(orig, "height").text = str(ann.height)

    for tid in sorted(ann.tracks.keys()):
        tr = ann.tracks[tid]
        tr_el = ET.SubElement(root, "track", {"id": str(tr.track_id), "label": tr.label, "source": "auto"})
        frames = tr.sorted_frames()
        for f_idx in frames:
            obs = tr.observations[f_idx]
            attrib = {
                "frame": str(obs.frame),
                "outside": "0",
                "occluded": "1" if obs.occluded else "0",
                "keyframe": "1" if obs.keyframe else "0",
            }
            if obs.shape_type == "box" and obs.bbox is not None:
                x1, y1, x2, y2 = obs.bbox
                attrib.update({"xtl": f"{x1:.2f}", "ytl": f"{y1:.2f}", "xbr": f"{x2:.2f}", "ybr": f"{y2:.2f}"})
                shape_el = ET.SubElement(tr_el, "box", attrib)
            else:
                attrib["points"] = _format_points(obs.points)
                shape_el = ET.SubElement(tr_el, obs.shape_type, attrib)

            for k, v in obs.attributes.items():
                a_el = ET.SubElement(shape_el, "attribute", {"name": k})
                a_el.text = str(v)

        # Đóng track ở frame ngay sau frame cuối nếu chưa tới cuối clip
        if frames and frames[-1] + 1 < ann.num_frames:
            last_obs = tr.observations[frames[-1]]
            end_attrib = {
                "frame": str(frames[-1] + 1),
                "outside": "1",
                "occluded": "0",
                "keyframe": "1",
            }
            if last_obs.shape_type == "box" and last_obs.bbox is not None:
                x1, y1, x2, y2 = last_obs.bbox
                end_attrib.update({"xtl": f"{x1:.2f}", "ytl": f"{y1:.2f}", "xbr": f"{x2:.2f}", "ybr": f"{y2:.2f}"})
                ET.SubElement(tr_el, "box", end_attrib)
            else:
                end_attrib["points"] = _format_points(last_obs.points)
                ET.SubElement(tr_el, last_obs.shape_type, end_attrib)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    return out_path


# ---------------------------------------------------------------------------
# Hàm hình học chuẩn (box IoU, polygon IoU bằng ROI raster, polyline distance)
# ---------------------------------------------------------------------------

def box_iou(b1: BBox, b2: BBox) -> float:
    x1 = max(b1[0], b2[0])
    y1 = max(b1[1], b2[1])
    x2 = min(b1[2], b2[2])
    y2 = min(b1[3], b2[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0.0:
        return 0.0
    area1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    area2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    denom = area1 + area2 - inter
    return inter / denom if denom > 0.0 else 0.0


def polygon_iou(pts1: Sequence[Point], pts2: Sequence[Point]) -> float:
    """Tính IoU giữa 2 polygon bất kỳ bằng raster hóa trên vùng bao chung (không cần shapely)."""
    if len(pts1) < 3 or len(pts2) < 3:
        return 0.0
    a1 = np.asarray(pts1, dtype=np.float64)
    a2 = np.asarray(pts2, dtype=np.float64)

    # Kiểm tra nhanh bounding box rời nhau
    if a1[:, 0].max() < a2[:, 0].min() or a2[:, 0].max() < a1[:, 0].min():
        return 0.0
    if a1[:, 1].max() < a2[:, 1].min() or a2[:, 1].max() < a1[:, 1].min():
        return 0.0

    min_x = math.floor(min(a1[:, 0].min(), a2[:, 0].min()))
    min_y = math.floor(min(a1[:, 1].min(), a2[:, 1].min()))
    max_x = math.ceil(max(a1[:, 0].max(), a2[:, 0].max()))
    max_y = math.ceil(max(a1[:, 1].max(), a2[:, 1].max()))

    w = max(1, max_x - min_x + 1)
    h = max(1, max_y - min_y + 1)
    # Giới hạn kích thước mask để chạy nhanh nếu polygon quá lớn
    scale = 1.0
    if max(w, h) > 1600:
        scale = 1600.0 / max(w, h)
        w = max(1, int(math.ceil(w * scale)))
        h = max(1, int(math.ceil(h * scale)))

    p1 = np.round((a1 - [min_x, min_y]) * scale).astype(np.int32)
    p2 = np.round((a2 - [min_x, min_y]) * scale).astype(np.int32)

    m1 = np.zeros((h, w), dtype=np.uint8)
    m2 = np.zeros((h, w), dtype=np.uint8)
    cv2.fillPoly(m1, [p1], 1)
    cv2.fillPoly(m2, [p2], 1)

    inter = int(np.logical_and(m1, m2).sum())
    union = int(np.logical_or(m1, m2).sum())
    return inter / union if union > 0 else 0.0


def _resample_polyline(pts: Sequence[Point], step_px: float = 5.0) -> np.ndarray:
    arr = np.asarray(pts, dtype=np.float64)
    if len(arr) <= 1:
        return arr
    out = [arr[0]]
    for i in range(len(arr) - 1):
        p0, p1 = arr[i], arr[i + 1]
        seg_len = float(np.linalg.norm(p1 - p0))
        if seg_len < 1e-6:
            continue
        n_steps = max(1, int(math.ceil(seg_len / step_px)))
        for k in range(1, n_steps + 1):
            t = k / n_steps
            out.append(p0 + t * (p1 - p0))
    return np.asarray(out, dtype=np.float64)


def _point_to_segments_min_dist(points: np.ndarray, poly: np.ndarray) -> np.ndarray:
    """Khoảng cách ngắn nhất từ mỗi điểm trong `points` (N,2) tới các đoạn thẳng của `poly` (M,2)."""
    if len(poly) == 1:
        return np.linalg.norm(points - poly[0], axis=1)

    a = poly[:-1]  # (S, 2)
    b = poly[1:]   # (S, 2)
    ab = b - a     # (S, 2)
    ab_sq = np.sum(ab * ab, axis=1)  # (S,)

    # Broadcast: points (N, 1, 2), a (1, S, 2)
    ap = points[:, None, :] - a[None, :, :]  # (N, S, 2)
    denom = np.where(ab_sq > 1e-12, ab_sq, 1.0)[None, :]
    t = np.sum(ap * ab[None, :, :], axis=2) / denom
    t = np.clip(t, 0.0, 1.0)
    proj = a[None, :, :] + t[:, :, None] * ab[None, :, :]
    dists = np.linalg.norm(points[:, None, :] - proj, axis=2)  # (N, S)
    return np.min(dists, axis=1)


def polyline_mean_distance(pts1: Sequence[Point], pts2: Sequence[Point], step_px: float = 5.0) -> float:
    """Khoảng cách trung bình hai chiều (px) giữa hai đường polyline."""
    if not pts1 or not pts2:
        return float("inf")
    s1 = _resample_polyline(pts1, step_px=step_px)
    s2 = _resample_polyline(pts2, step_px=step_px)
    p1 = np.asarray(pts1, dtype=np.float64)
    p2 = np.asarray(pts2, dtype=np.float64)
    d12 = float(np.mean(_point_to_segments_min_dist(s1, p2)))
    d21 = float(np.mean(_point_to_segments_min_dist(s2, p1)))
    return 0.5 * (d12 + d21)


def observation_metric(obs1: ShapeObservation, obs2: ShapeObservation) -> Tuple[float, Optional[float]]:
    """Trả về (score_cao_la_tot, lane_dist_px_hoac_None).

    - box / polygon: score = IoU trong [0, 1].
    - polyline: trả về dist_px; score quy đổi = max(0, 1 - dist_px / 50.0) để xếp hạng ghép tham lam.
    """
    if obs1.shape_type != obs2.shape_type:
        return (0.0, None)
    if obs1.shape_type == "box" and obs1.bbox is not None and obs2.bbox is not None:
        return (box_iou(obs1.bbox, obs2.bbox), None)
    if obs1.shape_type == "polygon":
        return (polygon_iou(obs1.points, obs2.points), None)
    if obs1.shape_type == "polyline":
        dist = polyline_mean_distance(obs1.points, obs2.points)
        score = max(0.0, 1.0 - dist / 50.0) if math.isfinite(dist) else 0.0
        return (score, dist)
    return (0.0, None)


def is_observation_match(
    obs1: ShapeObservation,
    obs2: ShapeObservation,
    iou_threshold: float = 0.5,
    lane_match_px: float = 15.0,
) -> Tuple[bool, float, Optional[float]]:
    """Kiểm tra 2 observation cùng label có khớp không. Trả về (matched, score, lane_dist_px)."""
    if obs1.label != obs2.label or obs1.shape_type != obs2.shape_type:
        return (False, 0.0, None)
    score, dist = observation_metric(obs1, obs2)
    if obs1.shape_type == "polyline":
        return (dist is not None and dist <= lane_match_px, score, dist)
    return (score >= iou_threshold, score, None)


def dump_road_v2_cvat_json(include_all_9: bool = False) -> str:
    schema = ALL_ROAD_V2_SCHEMA if include_all_9 else CORE_5_SCHEMA
    palette = {
        "lane": "#ff9f1c",
        "drivable": "#2ec4b6",
        "traffic_light": "#e71d36",
        "traffic_sign": "#3a86ff",
        "crosswalk": "#8338ec",
        "road_curb": "#fb5607",
        "stop_line": "#ff006e",
        "road_arrow": "#06d6a0",
        "road_text": "#ffd166",
    }
    labels = []
    for name, spec in schema.items():
        cvat_type = "rectangle" if spec["shape_type"] == "box" else spec["shape_type"]
        attrs = []
        for attr_name, vals in spec["attributes"].items():
            is_checkbox = set(vals) == {"true", "false"}
            attrs.append({
                "name": attr_name,
                "mutable": attr_name in spec["dynamic_attrs"] or is_checkbox,
                "input_type": "checkbox" if is_checkbox else "select",
                "default_value": "false" if is_checkbox else vals[0],
                "values": ["false"] if is_checkbox else list(vals),
            })
        labels.append({
            "name": name,
            "color": palette.get(name, "#888888"),
            "type": cvat_type,
            "attributes": attrs,
        })
    return json.dumps(labels, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Kiểm tra nhanh parser CVAT video 1.1 hoặc sinh JSON labels.")
    p.add_argument("--inspect", type=Path, help="Đọc và in tóm tắt một file CVAT XML/ZIP")
    p.add_argument("--dump-labels", action="store_true", help="In JSON cấu hình label để dán vào CVAT")
    p.add_argument("--all-9", action="store_true", help="Xuất đủ 9 lớp thay vì 5 lớp chính")
    args = p.parse_args()

    if args.dump_labels:
        print(dump_road_v2_cvat_json(include_all_9=args.all_9))
    elif args.inspect:
        va = load_cvat_video_xml(args.inspect)
        print(f"Task: {va.task_name} | Frames: {va.num_frames} | Size: {va.width}x{va.height} | Tracks: {len(va.tracks)}")
        for tid, tr in sorted(va.tracks.items()):
            f_list = tr.sorted_frames()
            print(f"  Track #{tid:2d} [{tr.label:13s}][{tr.shape_type:8s}] frames {f_list[0]}..{f_list[-1]} (n={len(f_list)})")
