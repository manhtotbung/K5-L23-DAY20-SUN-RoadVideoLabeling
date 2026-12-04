"""Task 0 · Cắt frame (10 clip x 20 frame @ 5fps, 1280px), tạo contact sheet và làm mờ quyền riêng tư (QCD-26).

Cách dùng:
  1) Tải video Creative Commons (chỉ tải các dòng đã điền licence_or_consent hợp lệ):
     python code/extract_and_sheet.py --sources sources.csv --team teamA --download-cc

  2) Cắt 20 frame/clip từ raw/ và tạo contact sheet (mỗi clip 5x4 + 1 bảng tổng quan contact_sheet.jpg):
     python code/extract_and_sheet.py --sources sources.csv --team teamA

  3) Làm mờ biển số/mặt người và che góc GPS cho ảnh đưa lên slide/CR form (QCD-26):
     python code/extract_and_sheet.py --blur-image frames/c01/teamA_c01_001.jpg ^
         --out blurred_preview/c01_f001_blur.jpg --boxes "120,420,280,470;520,310,590,390" --mask-corner bottom-left
"""

from __future__ import annotations

import argparse
import csv
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont


FORBIDDEN_LICENCE_TERMS = (
    "standard youtube",
    "all rights reserved",
    "replace",
    "todo",
    "tbd",
)


def read_sources(csv_path: Path) -> List[dict]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _is_valid_cc_licence(licence: str) -> bool:
    low = (licence or "").strip().lower()
    if not low:
        return False
    if any(term in low for term in FORBIDDEN_LICENCE_TERMS):
        return False
    return ("cc" in low) or ("creative commons" in low) or ("public domain" in low) or ("cc0" in low)


def download_cc_videos(rows: Iterable[dict], raw_dir: Path) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    yt_dlp = shutil.which("yt-dlp")
    if not yt_dlp:
        raise RuntimeError("Không tìm thấy yt-dlp trong PATH. Cài bằng: pip install yt-dlp")

    for row in rows:
        if (row.get("source_type") or "").strip() != "creative_commons":
            continue
        clip_id = (row.get("clip_id") or "").strip()
        video_file = (row.get("video_file") or "").strip()
        url = (row.get("url_or_owner") or "").strip()
        licence = (row.get("licence_or_consent") or "").strip()

        if not _is_valid_cc_licence(licence):
            print(f"[SKIP][{clip_id}] Giấy phép chưa hợp lệ ('{licence}'). Phải ghi rõ CC BY... trước khi tải.")
            continue
        if not url.startswith("http") or "REPLACE_" in url:
            print(f"[SKIP][{clip_id}] URL chưa hợp lệ: '{url}'")
            continue

        out_path = raw_dir / video_file
        if out_path.exists():
            print(f"[OK][{clip_id}] Đã tồn tại {out_path}, bỏ qua tải.")
            continue

        cmd = [yt_dlp, "-f", "bv*[height<=1080][ext=mp4]/bv*[height<=1080]", "-o", str(out_path), url]
        print(f"[DL][{clip_id}] {' '.join(cmd)}")
        subprocess.run(cmd, check=True)


def extract_clip_frames(
    video_path: Path,
    out_dir: Path,
    team: str,
    clip_id: str,
    start_time: str,
    fps: int = 5,
    width: int = 1280,
    num_frames: int = 20,
) -> List[Path]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("Không tìm thấy ffmpeg trong PATH.")
    if not video_path.exists():
        raise FileNotFoundError(f"Không tìm thấy video gốc: {video_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    for old_jpg in out_dir.glob("*.jpg"):
        old_jpg.unlink()

    pattern = out_dir / f"{team}_{clip_id}_%03d.jpg"
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        start_time.strip() or "00:00:00",
        "-i",
        str(video_path),
        "-vf",
        f"fps={fps},scale={width}:-2",
        "-frames:v",
        str(num_frames),
        "-q:v",
        "2",
        str(pattern),
    ]
    subprocess.run(cmd, check=True)
    extracted = sorted(out_dir.glob(f"{team}_{clip_id}_*.jpg"))
    return extracted


def _load_font(size: int = 16) -> ImageFont.ImageFont:
    for candidate in ("arial.ttf", "DejaVuSans.ttf", "consola.ttf"):
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def build_clip_contact_sheet(
    frame_paths: List[Path],
    out_path: Path,
    cols: int = 5,
    rows: int = 4,
    thumb_w: int = 320,
    title: str = "",
) -> Path:
    if not frame_paths:
        raise ValueError("Danh sách frame rỗng, không thể tạo contact sheet.")

    with Image.open(frame_paths[0]) as sample:
        ratio = sample.height / max(sample.width, 1)
    thumb_h = max(1, int(round(thumb_w * ratio)))

    header_h = 34 if title else 0
    pad = 6
    canvas_w = cols * thumb_w + (cols + 1) * pad
    canvas_h = header_h + rows * thumb_h + (rows + 1) * pad

    sheet = Image.new("RGB", (canvas_w, canvas_h), (18, 26, 40))
    draw = ImageDraw.Draw(sheet)
    font = _load_font(15)

    if title:
        draw.text((pad, 8), title, fill=(240, 245, 255), font=font)

    for idx, fp in enumerate(frame_paths[: cols * rows]):
        r, c = divmod(idx, cols)
        x = pad + c * (thumb_w + pad)
        y = header_h + pad + r * (thumb_h + pad)
        with Image.open(fp) as im:
            thumb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        tag = f"f{idx + 1:03d}"
        draw.rectangle([x + 4, y + 4, x + 56, y + 24], fill=(15, 23, 42))
        draw.text((x + 10, y + 6), tag, fill=(255, 230, 120), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=90)
    return out_path


def build_master_contact_sheet(
    clip_entries: List[Tuple[dict, List[Path]]],
    out_path: Path,
    sample_indices: Tuple[int, ...] = (0, 6, 13, 19),
    thumb_w: int = 260,
) -> Path:
    """Ghép 4 frame đại diện của mỗi clip thành 1 contact_sheet.jpg tổng quan toàn bộ 10 clip."""
    valid = [(meta, fps) for meta, fps in clip_entries if fps]
    if not valid:
        raise ValueError("Chưa có clip nào có frame để tạo contact_sheet.jpg.")

    with Image.open(valid[0][1][0]) as sample:
        ratio = sample.height / max(sample.width, 1)
    thumb_h = max(1, int(round(thumb_w * ratio)))

    cols = len(sample_indices)
    label_w = 240
    pad = 6
    header_h = 40
    canvas_w = label_w + cols * thumb_w + (cols + 2) * pad
    canvas_h = header_h + len(valid) * (thumb_h + pad) + pad

    canvas = Image.new("RGB", (canvas_w, canvas_h), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    font_h = _load_font(17)
    font_s = _load_font(13)

    draw.text(
        (pad, 10),
        f"Master Contact Sheet ({len(valid)} clips) - Sample frames: {', '.join(f'f{i+1:03d}' for i in sample_indices)}",
        fill=(255, 255, 255),
        font=font_h,
    )

    for row_i, (meta, fps) in enumerate(valid):
        y = header_h + pad + row_i * (thumb_h + pad)
        clip_id = meta.get("clip_id", f"c{row_i+1:02d}")
        scene = meta.get("scene", "")
        cond = meta.get("conditions", "")
        overlap = (meta.get("overlap") or "").strip().lower() == "yes"
        src_type = meta.get("source_type", "")

        box_bg = (90, 28, 36) if overlap else (30, 48, 78)
        draw.rectangle([pad, y, pad + label_w, y + thumb_h], fill=box_bg)
        lines = [
            f"{clip_id} {'[OVERLAP]' if overlap else ''}".strip(),
            f"Scene: {scene}",
            f"Cond: {cond}",
            f"Source: {src_type}",
            f"Frames: {len(fps)}",
        ]
        for li, text in enumerate(lines):
            draw.text((pad + 10, y + 10 + li * 22), text, fill=(240, 246, 255), font=font_s)

        for col_i, s_idx in enumerate(sample_indices):
            pick = fps[min(s_idx, len(fps) - 1)]
            x = label_w + 2 * pad + col_i * (thumb_w + pad)
            with Image.open(pick) as im:
                thumb = im.convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            canvas.paste(thumb, (x, y))
            draw.rectangle([x + 4, y + 4, x + 52, y + 22], fill=(0, 0, 0))
            draw.text((x + 8, y + 5), f"f{min(s_idx, len(fps)-1)+1:03d}", fill=(255, 225, 100), font=font_s)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=90)
    return out_path


def blur_privacy_regions(
    image_path: Path,
    out_path: Path,
    boxes: List[Tuple[int, int, int, int]],
    mask_corner: Optional[str] = None,
    corner_frac: Tuple[float, float] = (0.35, 0.12),
    blur_radius: int = 16,
) -> Path:
    """Làm mờ biển số/mặt người theo danh sách box (x1,y1,x2,y2) và che góc GPS/timestamp (QCD-26)."""
    with Image.open(image_path) as im:
        img = im.convert("RGB")

    w, h = img.size
    for x1, y1, x2, y2 in boxes:
        bx1, by1 = max(0, min(w, x1)), max(0, min(h, y1))
        bx2, by2 = max(0, min(w, x2)), max(0, min(h, y2))
        if bx2 > bx1 and by2 > by1:
            crop = img.crop((bx1, by1, bx2, by2)).filter(ImageFilter.GaussianBlur(radius=blur_radius))
            img.paste(crop, (bx1, by1))

    if mask_corner:
        cw, ch = int(w * corner_frac[0]), int(h * corner_frac[1])
        corner_map = {
            "bottom-left": (0, h - ch, cw, h),
            "bottom-right": (w - cw, h - ch, w, h),
            "top-left": (0, 0, cw, ch),
            "top-right": (w - cw, 0, w, ch),
        }
        rect = corner_map.get(mask_corner.lower())
        if rect:
            draw = ImageDraw.Draw(img)
            draw.rectangle(rect, fill=(10, 10, 10))
            draw.text((rect[0] + 10, rect[1] + 10), "[GPS/HUD MASKED - QCD-26]", fill=(220, 220, 220), font=_load_font(16))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, quality=92)
    return out_path


def parse_boxes(raw: str) -> List[Tuple[int, int, int, int]]:
    if not raw or not raw.strip():
        return []
    boxes = []
    for part in raw.split(";"):
        part = part.strip()
        if not part:
            continue
        coords = [int(v.strip()) for v in part.split(",")]
        if len(coords) != 4:
            raise ValueError(f"Box phải có đúng 4 số x1,y1,x2,y2: '{part}'")
        boxes.append((coords[0], coords[1], coords[2], coords[3]))
    return boxes


def main() -> int:
    parser = argparse.ArgumentParser(description="Task 0: Cắt frame, tạo contact sheet & làm mờ quyền riêng tư.")
    parser.add_argument("--sources", type=Path, default=Path("sources.csv"), help="Đường dẫn sources.csv")
    parser.add_argument("--raw-dir", type=Path, default=Path("raw"), help="Thư mục video gốc raw/")
    parser.add_argument("--frames-dir", type=Path, default=Path("frames"), help="Thư mục xuất frames/")
    parser.add_argument("--team", type=str, default="sun", help="Tên nhóm dùng đặt tên file frame")
    parser.add_argument("--master-sheet", type=Path, default=Path("contact_sheet.jpg"), help="File contact sheet tổng")
    parser.add_argument("--download-cc", action="store_true", help="Tải video Creative Commons bằng yt-dlp trước khi cắt")
    parser.add_argument("--clips", nargs="*", help="Chỉ chạy một số clip_id cụ thể (VD: c01 c02)")
    # Privacy blur mode (QCD-26)
    parser.add_argument("--blur-image", type=Path, help="Ảnh cần làm mờ biển số/mặt/GPS (QCD-26)")
    parser.add_argument("--boxes", type=str, default="", help="Các box cần blur: 'x1,y1,x2,y2;x1,y1,x2,y2'")
    parser.add_argument("--mask-corner", type=str, default=None, choices=["bottom-left", "bottom-right", "top-left", "top-right"])
    parser.add_argument("--out", type=Path, help="Đường dẫn ảnh đầu ra khi dùng --blur-image")
    args = parser.parse_args()

    if args.blur_image:
        out_path = args.out or Path("blurred_preview") / f"{args.blur_image.stem}_blur.jpg"
        saved = blur_privacy_regions(args.blur_image, out_path, parse_boxes(args.boxes), args.mask_corner)
        print(f"[OK] Đã xuất ảnh làm mờ (QCD-26): {saved}")
        return 0

    rows = read_sources(args.sources)
    if args.clips:
        wanted = set(args.clips)
        rows = [r for r in rows if (r.get("clip_id") or "").strip() in wanted]

    if args.download_cc:
        download_cc_videos(rows, args.raw_dir)

    clip_entries: List[Tuple[dict, List[Path]]] = []
    missing_videos = []
    for row in rows:
        clip_id = (row.get("clip_id") or "").strip()
        video_file = (row.get("video_file") or "").strip()
        start_time = (row.get("start_time") or "00:00:00").strip()
        video_path = args.raw_dir / video_file
        clip_out_dir = args.frames_dir / clip_id

        if not video_path.exists():
            print(f"[WARN][{clip_id}] Chưa có video gốc: {video_path}")
            missing_videos.append(clip_id)
            existing = sorted(clip_out_dir.glob("*.jpg")) if clip_out_dir.exists() else []
            clip_entries.append((row, existing))
            continue

        extracted = extract_clip_frames(
            video_path=video_path,
            out_dir=clip_out_dir,
            team=args.team,
            clip_id=clip_id,
            start_time=start_time,
        )
        status = "OK" if len(extracted) == 20 else f"WARN ({len(extracted)}/20)"
        print(f"[{status}][{clip_id}] Đã cắt {len(extracted)} frame → {clip_out_dir}")

        if extracted:
            sheet_path = args.frames_dir / f"{clip_id}_contact_sheet.jpg"
            title = f"{args.team} · {clip_id} ({row.get('scene', '')} | {row.get('conditions', '')} | start={start_time})"
            build_clip_contact_sheet(extracted, sheet_path, title=title)
            print(f"      Contact sheet clip: {sheet_path}")
        clip_entries.append((row, extracted))

    if any(fps for _, fps in clip_entries):
        build_master_contact_sheet(clip_entries, args.master_sheet)
        print(f"[OK] Đã tạo master contact sheet: {args.master_sheet}")
    else:
        print("[WARN] Chưa có frame nào trong frames/ để ghép contact_sheet.jpg.")

    if missing_videos:
        print(f"[INFO] Các clip chưa có file trong {args.raw_dir}: {', '.join(missing_videos)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
