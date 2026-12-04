"""Task 0 & Task 6 · Kiểm quy cách dữ liệu tự thu thập (QCD-25 và QCD-27).

Kiểm tra:
  - QCD-25 (nặng): sources.csv đủ cột, nguồn hợp lệ (tu_quay / dashcam_nguoi_than / creative_commons),
                   có giấy phép hoặc đồng ý (thiếu thông tin -> Hold; nguồn cấm / vừa lái vừa quay -> Rework/loại clip),
                   đủ >=10 clip (hoặc 8-9 clip degraded sau 10:05), đủ 4 loại cảnh bắt buộc, >=2 overlap clip.
  - QCD-27 (nhẹ):  mỗi clip có đúng 20 frame .jpg, rộng 1280px, nằm ngang, đặt tên đúng mẫu {team}_{clip}_001..020.jpg,
                   không trùng frame (so SHA-256).

Cách dùng:
  python code/check_data_spec.py --sources sources.csv --frames-dir frames --team teamA --out-json code/data_check.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List

from PIL import Image


REQUIRED_COLUMNS = [
    "clip_id",
    "video_file",
    "source_type",
    "url_or_owner",
    "licence_or_consent",
    "recorded_date",
    "location",
    "start_time",
    "scene",
    "conditions",
    "overlap",
    "note",
]

VALID_SOURCE_TYPES = {"tu_quay", "dashcam_nguoi_than", "creative_commons"}

REQUIRED_SCENES = {
    "giao_lo_co_den": 2,
    "vach_ro": 2,
    "hem_vach_mo": 2,
    "nhieu_bien": 2,
}

FORBIDDEN_PATTERNS = [
    (r"standard\s*youtube", "Video YouTube giấy phép chuẩn (Standard YouTube License)"),
    (r"tiktok\.com|facebook\.com|fb\.watch", "Video mạng xã hội không rõ bản quyền (TikTok/Facebook)"),
    (r"woodscape|bdd100k", "Dataset có điều khoản riêng không được phép dùng"),
    (r"(?<!không\s)(?<!khong\s)(đang\s*lái|vừa\s*lái|người\s*lái\s*quay)", "Vi phạm an toàn: người quay đang lái xe"),
]

PLACEHOLDER_PATTERNS = ("replace_", "todo", "tbd", "điền", "chưa có", "unknown")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_data_spec(
    sources_path: Path,
    frames_dir: Path,
    team: str,
    expected_frames: int = 20,
    expected_width: int = 1280,
) -> Dict:
    findings: List[dict] = []
    if not sources_path.exists():
        findings.append({
            "qc_code": "QCD-25",
            "severity": "nặng",
            "sub_reason": "missing_info",
            "clip_id": "ALL",
            "message": f"Không tìm thấy file {sources_path}",
        })
        return {"ok": False, "summary": {}, "findings": findings}

    with sources_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        rows = list(reader)

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in columns]
    if missing_cols:
        findings.append({
            "qc_code": "QCD-25",
            "severity": "nặng",
            "sub_reason": "missing_info",
            "clip_id": "ALL",
            "message": f"sources.csv thiếu cột bắt buộc: {', '.join(missing_cols)}",
        })

    scene_counts: Counter = Counter()
    source_counts: Counter = Counter()
    overlap_clips: List[str] = []
    night_or_rain = 0
    total_frames_found = 0

    for row in rows:
        clip_id = (row.get("clip_id") or "").strip() or "UNKNOWN"
        src_type = (row.get("source_type") or "").strip()
        owner = (row.get("url_or_owner") or "").strip()
        licence = (row.get("licence_or_consent") or "").strip()
        scene = (row.get("scene") or "").strip()
        conditions = (row.get("conditions") or "").strip().lower()
        overlap = (row.get("overlap") or "").strip().lower() == "yes"
        note = (row.get("note") or "").strip()

        source_counts[src_type] += 1
        if scene:
            scene_counts[scene] += 1
        if overlap:
            overlap_clips.append(clip_id)
        if any(k in conditions for k in ("night", "đêm", "dem", "rain", "mưa", "mua")):
            night_or_rain += 1

        # QCD-25: source & consent/licence validation
        if src_type not in VALID_SOURCE_TYPES:
            findings.append({
                "qc_code": "QCD-25",
                "severity": "nặng",
                "sub_reason": "forbidden_source",
                "clip_id": clip_id,
                "message": f"source_type không hợp lệ: '{src_type}' (chỉ nhận {', '.join(sorted(VALID_SOURCE_TYPES))})",
            })

        combined_text = f"{owner} {licence} {note}".lower()
        for pat, desc in FORBIDDEN_PATTERNS:
            if re.search(pat, combined_text):
                findings.append({
                    "qc_code": "QCD-25",
                    "severity": "nặng",
                    "sub_reason": "forbidden_source",
                    "clip_id": clip_id,
                    "message": f"{desc} (kiểm tra dòng {clip_id})",
                })

        if not owner or any(p in owner.lower() for p in PLACEHOLDER_PATTERNS):
            findings.append({
                "qc_code": "QCD-25",
                "severity": "nặng",
                "sub_reason": "missing_info",
                "clip_id": clip_id,
                "message": f"Thiếu hoặc còn placeholder ở url_or_owner: '{owner}'",
            })
        if not licence or any(p in licence.lower() for p in PLACEHOLDER_PATTERNS):
            findings.append({
                "qc_code": "QCD-25",
                "severity": "nặng",
                "sub_reason": "missing_info",
                "clip_id": clip_id,
                "message": f"Thiếu hoặc còn placeholder ở licence_or_consent: '{licence}'",
            })
        if src_type == "creative_commons" and ("cc" not in licence.lower() and "creative commons" not in licence.lower()):
            findings.append({
                "qc_code": "QCD-25",
                "severity": "nặng",
                "sub_reason": "missing_info",
                "clip_id": clip_id,
                "message": f"Clip Creative Commons nhưng licence_or_consent chưa ghi rõ CC BY...: '{licence}'",
            })

        # QCD-27: frame directory & image spec check
        clip_dir = frames_dir / clip_id
        if not clip_dir.exists():
            findings.append({
                "qc_code": "QCD-27",
                "severity": "nhẹ",
                "sub_reason": "frame_spec",
                "clip_id": clip_id,
                "message": f"Chưa có thư mục frame: {clip_dir}",
            })
            continue

        jpgs = sorted(clip_dir.glob("*.jpg"))
        total_frames_found += len(jpgs)
        if len(jpgs) != expected_frames:
            findings.append({
                "qc_code": "QCD-27",
                "severity": "nhẹ",
                "sub_reason": "frame_spec",
                "clip_id": clip_id,
                "message": f"Số frame = {len(jpgs)} (yêu cầu đúng {expected_frames})",
            })

        expected_names = [f"{team}_{clip_id}_{i:03d}.jpg" for i in range(1, expected_frames + 1)]
        actual_names = [p.name for p in jpgs]
        if len(jpgs) == expected_frames and actual_names != expected_names:
            findings.append({
                "qc_code": "QCD-27",
                "severity": "nhẹ",
                "sub_reason": "frame_spec",
                "clip_id": clip_id,
                "message": f"Tên/thứ tự file không khớp mẫu {team}_{clip_id}_001..{expected_frames:03d}.jpg (thấy {actual_names[0]}..{actual_names[-1]})",
            })

        hashes: Dict[str, str] = {}
        bad_dims = []
        dup_pairs = []
        for p in jpgs:
            with Image.open(p) as im:
                w, h = im.size
            if w != expected_width or w <= h:
                bad_dims.append(f"{p.name}({w}x{h})")
            digest = sha256_file(p)
            if digest in hashes:
                dup_pairs.append(f"{hashes[digest]}=={p.name}")
            else:
                hashes[digest] = p.name

        if bad_dims:
            findings.append({
                "qc_code": "QCD-27",
                "severity": "nhẹ",
                "sub_reason": "frame_spec",
                "clip_id": clip_id,
                "message": f"Sai kích thước/hướng ngang (yêu cầu rộng {expected_width}px, ngang): {', '.join(bad_dims[:3])}",
            })
        if dup_pairs:
            findings.append({
                "qc_code": "QCD-27",
                "severity": "nhẹ",
                "sub_reason": "frame_spec",
                "clip_id": clip_id,
                "message": f"Phát hiện frame trùng (SHA-256 giống nhau): {', '.join(dup_pairs[:3])}",
            })

    # Global clip / scene / overlap checks
    if len(rows) < 8:
        findings.append({
            "qc_code": "QCD-25",
            "severity": "nặng",
            "sub_reason": "missing_info",
            "clip_id": "ALL",
            "message": f"Chỉ có {len(rows)} clip (< 8 clip tối thiểu lúc 10:05; cần gói dự phòng của coach)",
        })
    elif len(rows) < 10:
        findings.append({
            "qc_code": "QCD-27",
            "severity": "nhẹ",
            "sub_reason": "clip_count",
            "clip_id": "ALL",
            "message": f"Có {len(rows)}/10 clip (hợp lệ sau 10:05 nếu ghi rõ trong memo quyết định)",
        })

    for scene_name, min_req in REQUIRED_SCENES.items():
        if scene_counts[scene_name] < min_req:
            findings.append({
                "qc_code": "QCD-27",
                "severity": "nhẹ",
                "sub_reason": "scene_coverage",
                "clip_id": "ALL",
                "message": f"Thiếu loại cảnh '{scene_name}': có {scene_counts[scene_name]}/{min_req}",
            })

    if len(overlap_clips) < 2:
        findings.append({
            "qc_code": "QCD-27",
            "severity": "chính",
            "sub_reason": "overlap_count",
            "clip_id": "ALL",
            "message": f"Cần tối thiểu 2 overlap clip (hiện đánh dấu {len(overlap_clips)})",
        })

    summary = {
        "total_clips": len(rows),
        "total_frames": total_frames_found,
        "source_counts": dict(source_counts),
        "scene_counts": dict(scene_counts),
        "overlap_clips": overlap_clips,
        "night_or_rain_clips": night_or_rain,
        "qcd25_count": sum(1 for f in findings if f["qc_code"] == "QCD-25"),
        "qcd27_count": sum(1 for f in findings if f["qc_code"] == "QCD-27"),
    }
    return {
        "ok": len(findings) == 0,
        "summary": summary,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Kiểm quy cách dữ liệu tự thu thập (QCD-25, QCD-27).")
    parser.add_argument("--sources", type=Path, default=Path("sources.csv"))
    parser.add_argument("--frames-dir", type=Path, default=Path("frames"))
    parser.add_argument("--team", type=str, default="sun")
    parser.add_argument("--out-json", type=Path, default=None, help="Lưu kết quả JSON để qc_and_decision.py đọc")
    args = parser.parse_args()

    result = check_data_spec(args.sources, args.frames_dir, args.team)
    s = result["summary"]
    print("=== KIỂM QUY CÁCH DỮ LIỆU (QCD-25 / QCD-27) ===")
    print(f"Tổng clip: {s.get('total_clips', 0)} | Tổng frame tìm thấy: {s.get('total_frames', 0)}")
    print(f"Nguồn: {s.get('source_counts', {})}")
    print(f"Loại cảnh: {s.get('scene_counts', {})} | Đêm/mưa: {s.get('night_or_rain_clips', 0)}")
    print(f"Overlap clips: {s.get('overlap_clips', [])}")

    if not result["findings"]:
        print("[PASS] Đạt toàn bộ tiêu chí QCD-25 và QCD-27!")
    else:
        print(f"[FINDINGS] Phát hiện {len(result['findings'])} mục cần xử lý:")
        for item in result["findings"]:
            print(f"  - [{item['qc_code']}][{item['severity']}][{item['clip_id']}] {item['message']}")

    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] Đã lưu báo cáo JSON: {args.out_json}")

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
