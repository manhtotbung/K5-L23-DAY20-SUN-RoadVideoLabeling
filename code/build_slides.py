"""Task 7 · Sinh khuôn 5 slide chuẩn (present.pptx và present.html sẵn sàng in ra present.pdf).

Khớp đúng 5 slide yêu cầu ở Mục 6 - Task 7:
  Slide 1: Dữ liệu và pre-label
  Slide 2: Quy trình và phân vai (Round 1 -> Round 2)
  Slide 3: Đồng thuận v0 -> v1 (số liệu cụ thể + biểu đồ cột)
  Slide 4: 2 edge case tiêu biểu, form CR đã gửi và kết quả duyệt (chèn ảnh đã làm mờ QCD-26 nếu có)
  Slide 5: Quyết định Release / Hold / Rework và 1 bài học

Cách dùng:
  python code/build_slides.py --config code/slides_data.json --out-pptx present.pptx --out-html present.html
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import sys
from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


VIN_BLUE = RGBColor(0x2E, 0x54, 0x8A)
VIN_DARK = RGBColor(0x1A, 0x33, 0x55)
VIN_RED = RGBColor(0xC8, 0x35, 0x38)
VIN_OK = RGBColor(0x2F, 0x8F, 0x5B)
VIN_BG = RGBColor(0xF4, 0xF7, 0xFC)
VIN_MUTED = RGBColor(0x5A, 0x66, 0x7A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def make_iaa_chart(v0: dict, v1: dict, out_png: Path) -> Path:
    """Vẽ biểu đồ so sánh F1 và Cohen's kappa (v0 -> v1) cho Slide 3."""
    labels = ["F1 (micro)", "Cohen's kappa"]
    vals_v0 = [float(v0.get("f1", 0)), float(v0.get("kappa", 0))]
    vals_v1 = [float(v1.get("f1", 0)), float(v1.get("kappa", 0))]

    fig, ax = plt.subplots(figsize=(5.4, 3.1), dpi=150)
    x = [0, 1]
    w = 0.34
    b0 = ax.bar([i - w / 2 for i in x], vals_v0, width=w, color="#93b1dc", label="v0 (Round 1)")
    b1 = ax.bar([i + w / 2 for i in x], vals_v1, width=w, color="#2e548a", label="v1 (Round 2)")

    ax.axhline(0.80, color="#2f8f5b", linestyle="--", linewidth=1.2, label="Mục tiêu 0.80")
    ax.set_ylim(0, 1.08)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=11, fontweight="bold")
    ax.set_ylabel("Điểm chỉ số")
    ax.set_title("Cải thiện đồng thuận v0 → v1", fontsize=12, fontweight="bold", color="#1a3355")
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(frameon=False, fontsize=9, loc="lower right")

    for bars in (b0, b1):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 0.02, f"{h:.2f}", ha="center", va="bottom", fontsize=10, fontweight="bold")

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, facecolor="white")
    plt.close(fig)
    return out_png


def _add_header(slide, slide_num: int, title: str, team: str) -> None:
    # Top bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.95))
    bar.fill.solid()
    bar.fill.fore_color.rgb = VIN_BLUE
    bar.line.fill.background()

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0.95), Inches(13.333), Inches(0.08))
    accent.fill.solid()
    accent.fill.fore_color.rgb = VIN_RED
    accent.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.18), Inches(10.8), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = f"{slide_num}/5 · {title}"
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE

    tb_r = slide.shapes.add_textbox(Inches(11.3), Inches(0.28), Inches(1.6), Inches(0.45))
    p_r = tb_r.text_frame.paragraphs[0]
    p_r.text = f"Nhóm {team}"
    p_r.alignment = PP_ALIGN.RIGHT
    p_r.font.size = Pt(14)
    p_r.font.bold = True
    p_r.font.color.rgb = WHITE


def _add_card(slide, left: float, top: float, width: float, height: float, heading: str, bullets: list, accent_color=VIN_BLUE) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = RGBColor(0xD5, 0xDE, 0xEC)
    box.line.width = Pt(1.2)

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.16), Inches(width - 0.44), Inches(height - 0.30))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = heading
    p0.font.size = Pt(16)
    p0.font.bold = True
    p0.font.color.rgb = accent_color
    p0.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}"
        p.font.size = Pt(13.5)
        p.font.color.rgb = RGBColor(0x2D, 0x2D, 0x2D)
        p.space_after = Pt(5)


def build_pptx(data: dict, chart_png: Path, out_pptx: Path) -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    team = data.get("team_name", "teamA")

    # --- Slide 1: Dữ liệu & Pre-label ---
    s1 = prs.slides.add_slide(blank)
    _add_header(s1, 1, "Dữ liệu tự thu thập & Đánh giá Pre-label", team)
    d1 = data["slide1_data_prelabel"]
    ps = d1["prelabel_stats"]
    tot_pre = max(1, ps["accept"] + ps["edit"] + ps["delete"])
    _add_card(
        s1, 0.55, 1.35, 6.0, 5.65,
        "Bộ dữ liệu 10 clip giao thông VN",
        [
            f"Nguồn & quy mô: {d1['sources_summary']}",
            f"Phủ loại cảnh: {d1['scenes_summary']}",
            f"Lọc & loại bỏ: {d1['rejected_clips']}",
            "Quyền riêng tư (QCD-26): làm mờ biển số, mặt người & che GPS trên mọi ảnh trình bày.",
        ],
    )
    _add_card(
        s1, 6.8, 1.35, 6.0, 5.65,
        f"Pre-label: {d1['prelabel_model']}",
        [
            f"Giữ (Accept): {ps['accept']} track ({100*ps['accept']/tot_pre:.1f}%)",
            f"Sửa (Edit): {ps['edit']} track ({100*ps['edit']/tot_pre:.1f}%)",
            f"Xoá (Delete): {ps['delete']} track ({100*ps['delete']/tot_pre:.1f}%)",
            f"Bỏ sót (Missed): {ps['missed']} track | ID switch trước sửa: {ps['id_switch']}",
            f"Kết luận: {d1['prelabel_takeaway']}",
        ],
        accent_color=VIN_RED,
    )

    # --- Slide 2: Quy trình & Phân vai ---
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, 2, "Quy trình làm việc & Đổi vai Round 1 → Round 2", team)
    members = data["slide2_roles"]["members"]
    rows_n = len(members) + 1
    tbl_shape = s2.shapes.add_table(rows_n, 3, Inches(0.55), Inches(1.35), Inches(12.23), Inches(3.7))
    tbl = tbl_shape.table
    headers = ["Thành viên", "Vai Round 1 (Task 0–5)", "Vai Round 2 (Task 6–7)"]
    for ci, h in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = VIN_BLUE
        cell.text_frame.paragraphs[0].font.color.rgb = WHITE
        cell.text_frame.paragraphs[0].font.bold = True
        cell.text_frame.paragraphs[0].font.size = Pt(14)

    for ri, m in enumerate(members, 1):
        vals = [m["name"], m["round1"], m["round2"]]
        for ci, val in enumerate(vals):
            cell = tbl.cell(ri, ci)
            cell.text = val
            cell.text_frame.paragraphs[0].font.size = Pt(13)

    _add_card(s2, 0.55, 5.25, 12.23, 1.85, "Kỷ luật quy trình buổi thực hành", data["slide2_roles"]["workflow_rules"])

    # --- Slide 3: Đồng thuận v0 -> v1 ---
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, 3, "Đồng thuận IAA: v0 → v1 trên 2 Overlap Clips", team)
    d3 = data["slide3_iaa"]
    v0, v1 = d3["v0"], d3["v1"]

    t3 = s3.shapes.add_table(6, 4, Inches(0.55), Inches(1.4), Inches(6.5), Inches(3.8)).table
    for ci, h in enumerate(["Chỉ số", "v0", "v1", "Δ"]):
        c = t3.cell(0, ci)
        c.text = h
        c.fill.solid()
        c.fill.fore_color.rgb = VIN_BLUE
        c.text_frame.paragraphs[0].font.color.rgb = WHITE
        c.text_frame.paragraphs[0].font.bold = True
        c.text_frame.paragraphs[0].font.size = Pt(13.5)

    metric_rows = [
        ("F1 tổng (micro)", f"{v0['f1']:.3f}", f"{v1['f1']:.3f}", f"{v1['f1']-v0['f1']:+.3f}"),
        ("Độ lệch vạch lane", f"{v0['lane_px']:.1f} px", f"{v1['lane_px']:.1f} px", f"{v1['lane_px']-v0['lane_px']:+.1f} px"),
        ("Cohen's kappa", f"{v0['kappa']:.3f}", f"{v1['kappa']:.3f}", f"{v1['kappa']-v0['kappa']:+.3f}"),
        ("ID switch", str(v0["id_switch"]), str(v1["id_switch"]), f"{v1['id_switch']-v0['id_switch']:+d}"),
        ("Flicker", str(v0["flicker"]), str(v1["flicker"]), f"{v1['flicker']-v0['flicker']:+d}"),
    ]
    for ri, rvals in enumerate(metric_rows, 1):
        for ci, val in enumerate(rvals):
            cell = t3.cell(ri, ci)
            cell.text = val
            cell.text_frame.paragraphs[0].font.size = Pt(13)

    if chart_png.exists():
        s3.shapes.add_picture(str(chart_png), Inches(7.25), Inches(1.4), width=Inches(5.55))

    _add_card(
        s3, 0.55, 5.45, 12.23, 1.65,
        f"Overlap clips: {d3['overlap_desc']} · F1 vs Team-Gold: {d3.get('gold_f1', 0):.3f}",
        [d3["note"]],
        accent_color=VIN_OK,
    )

    # --- Slide 4: 2 Edge Cases & CR Form ---
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, 4, "2 Edge Case tiêu biểu & Đề xuất sửa Guideline (CR Form)", team)
    ecs = data["slide4_edge_cases"][:2]
    for idx, ec in enumerate(ecs):
        left = 0.55 + idx * 6.25
        _add_card(
            s4, left, 1.35, 6.0, 5.65,
            f"{ec['cr_id']} · {ec['evidence']}",
            [
                f"Vấn đề phát hiện: {ec['problem']}",
                f"Quyết định duyệt & quy tắc v1: {ec['decision']}",
            ],
            accent_color=VIN_BLUE if idx == 0 else VIN_RED,
        )
        img_p = Path(ec["image_path"]) if ec.get("image_path") else None
        if img_p and img_p.exists():
            s4.shapes.add_picture(str(img_p), Inches(left + 0.3), Inches(4.15), width=Inches(5.4))

    # --- Slide 5: Quyết định & 1 Bài học ---
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, 5, "Quyết định Release / Hold / Rework & Bài học", team)
    d5 = data["slide5_decision"]
    dec_color = VIN_OK if d5["decision"].lower() == "release" else (VIN_RED if d5["decision"].lower() == "rework" else RGBColor(0xD9, 0x8A, 0x1C))

    badge = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.35), Inches(12.23), Inches(1.15))
    badge.fill.solid()
    badge.fill.fore_color.rgb = dec_color
    badge.line.fill.background()
    bp = badge.text_frame.paragraphs[0]
    bp.text = f"QUYẾT ĐỊNH: {d5['decision'].upper()}  |  Mẫu kiểm: {d5['sample_count']} nhãn · Nặng: {d5['severe']} · Chính: {d5['major_pct']:.1f}% · Nhẹ: {d5['minor']} · QCD: {d5['qcd']}"
    bp.alignment = PP_ALIGN.CENTER
    bp.font.size = Pt(18)
    bp.font.bold = True
    bp.font.color.rgb = WHITE

    _add_card(
        s5, 0.55, 2.75, 6.0, 4.25,
        "Cơ sở số liệu & Rủi ro còn lại",
        [
            f"Lý do khớp quy tắc QC 2: {d5['reason']}",
            f"Rủi ro còn lại: {d5['residual_risk']}",
        ],
        accent_color=dec_color,
    )
    _add_card(
        s5, 6.8, 2.75, 6.0, 4.25,
        "1 Bài học cốt lõi của nhóm",
        [d5["lesson_learned"]],
        accent_color=VIN_BLUE,
    )

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_pptx)
    return out_pptx


def _img_to_data_uri(path: Optional[Path]) -> str:
    if not path or not path.exists():
        return ""
    ext = path.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_html_slides(data: dict, chart_png: Path, out_html: Path) -> Path:
    """Sinh bản 5 slide HTML 16:9 chuẩn để trình chiếu ngay trên trình duyệt hoặc xuất ra present.pdf."""
    esc = html.escape
    team = esc(data.get("team_name", "teamA"))
    d1 = data["slide1_data_prelabel"]
    ps = d1["prelabel_stats"]
    tot_pre = max(1, ps["accept"] + ps["edit"] + ps["delete"])
    d2 = data["slide2_roles"]
    d3 = data["slide3_iaa"]
    v0, v1 = d3["v0"], d3["v1"]
    d4 = data["slide4_edge_cases"][:2]
    d5 = data["slide5_decision"]

    chart_uri = _img_to_data_uri(chart_png)
    dec_low = d5["decision"].lower()
    dec_bg = "#2f8f5b" if dec_low == "release" else ("#c83538" if dec_low == "rework" else "#d98a1c")

    member_rows = "\n".join(
        f"<tr><td><b>{esc(m['name'])}</b></td><td>{esc(m['round1'])}</td><td>{esc(m['round2'])}</td></tr>"
        for m in d2["members"]
    )
    rule_items = "\n".join(f"<li>{esc(r)}</li>" for r in d2["workflow_rules"])

    ec_cards = []
    for ec in d4:
        img_uri = _img_to_data_uri(Path(ec["image_path"])) if ec.get("image_path") else ""
        img_tag = f'<img src="{img_uri}" style="max-width:100%;max-height:220px;border-radius:8px;margin-top:10px;border:1px solid #d5deec;">' if img_uri else '<div class="img-ph">Chèn ảnh frame đã làm mờ biển số/mặt (QCD-26) từ blurred_preview/</div>'
        ec_cards.append(
            f"""<div class="card">
              <h3>{esc(ec['cr_id'])} · <span class="muted">{esc(ec['evidence'])}</span></h3>
              <p><b>Vấn đề:</b> {esc(ec['problem'])}</p>
              <p><b>Quyết định duyệt &amp; v1:</b> {esc(ec['decision'])}</p>
              {img_tag}
            </div>"""
        )

    doc = f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Present Lab Ngày 20 · Nhóm {team}</title>
<style>
  @page {{ size: 1280px 720px; margin: 0; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Segoe UI", system-ui, sans-serif; background: #e8eef7; color: #2d2d2d; }}
  .slide {{
    width: 1280px; height: 720px; margin: 16px auto; background: #f4f7fc;
    display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 8px 28px rgba(0,0,0,.12);
    page-break-after: always; break-after: page;
  }}
  .hdr {{
    background: #2e548a; color: #fff; padding: 20px 44px; border-bottom: 6px solid #c83538;
    display: flex; justify-content: space-between; align-items: baseline;
  }}
  .hdr h1 {{ margin: 0; font-size: 28px; font-weight: 800; }}
  .hdr span {{ font-size: 16px; font-weight: 700; opacity: .9; }}
  .body {{ padding: 28px 44px; flex: 1; display: flex; flex-direction: column; gap: 18px; }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; flex: 1; }}
  .card {{ background: #fff; border: 1px solid #d5deec; border-radius: 12px; padding: 20px 24px; }}
  .card h3 {{ margin: 0 0 12px; color: #1a3355; font-size: 19px; }}
  .card ul {{ margin: 0; padding-left: 20px; line-height: 1.6; font-size: 16px; }}
  .card p {{ margin: 8px 0; line-height: 1.55; font-size: 16px; }}
  .muted {{ color: #667085; font-weight: 500; font-size: 15px; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 15px; }}
  th {{ background: #2e548a; color: #fff; text-align: left; padding: 10px 14px; }}
  td {{ border-top: 1px solid #d5deec; padding: 9px 14px; }}
  td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .badge {{ background: {dec_bg}; color: #fff; padding: 18px 24px; border-radius: 12px; text-align: center; font-size: 21px; font-weight: 800; }}
  .img-ph {{ margin-top: 14px; padding: 48px 16px; border: 2px dashed #b9c9e2; border-radius: 8px; text-align: center; color: #667085; font-size: 14px; }}
  @media print {{
    body {{ background: #fff; }}
    .slide {{ margin: 0; box-shadow: none; }}
  }}
</style>
</head>
<body>

<section class="slide">
  <div class="hdr"><h1>1/5 · Dữ liệu tự thu thập &amp; Đánh giá Pre-label</h1><span>Nhóm {team} · {esc(data.get('date',''))}</span></div>
  <div class="body"><div class="grid2">
    <div class="card">
      <h3>Bộ dữ liệu giao thông Việt Nam</h3>
      <ul>
        <li><b>Quy mô &amp; nguồn:</b> {esc(d1['sources_summary'])}</li>
        <li><b>Phủ 4 loại cảnh:</b> {esc(d1['scenes_summary'])}</li>
        <li><b>Clip đã loại:</b> {esc(d1['rejected_clips'])}</li>
        <li><b>An toàn &amp; quyền riêng tư (QCD-26):</b> Không vừa lái vừa quay; ảnh trình bày đã làm mờ biển số, mặt người &amp; che GPS.</li>
      </ul>
    </div>
    <div class="card">
      <h3>Pre-label: {esc(d1['prelabel_model'])}</h3>
      <table>
        <tr><th>Hạng mục (10 track đầu)</th><th class="num">Số</th><th class="num">Tỉ lệ</th></tr>
        <tr><td>Giữ (Accept)</td><td class="num">{ps['accept']}</td><td class="num">{100*ps['accept']/tot_pre:.1f}%</td></tr>
        <tr><td>Sửa (Edit)</td><td class="num">{ps['edit']}</td><td class="num">{100*ps['edit']/tot_pre:.1f}%</td></tr>
        <tr><td>Xoá (Delete)</td><td class="num">{ps['delete']}</td><td class="num">{100*ps['delete']/tot_pre:.1f}%</td></tr>
        <tr><td>Bỏ sót (Missed) / ID switch trước sửa</td><td class="num">{ps['missed']} / {ps['id_switch']}</td><td class="num">—</td></tr>
      </table>
      <p style="margin-top:14px;"><b>Chốt Round 1:</b> {esc(d1['prelabel_takeaway'])}</p>
    </div>
  </div></div>
</section>

<section class="slide">
  <div class="hdr"><h1>2/5 · Quy trình làm việc &amp; Đổi vai Round 1 → Round 2</h1><span>Nhóm {team}</span></div>
  <div class="body">
    <div class="card">
      <table>
        <tr><th>Thành viên</th><th>Vai Round 1 (Task 0–5)</th><th>Vai Round 2 (Task 6–7)</th></tr>
        {member_rows}
      </table>
    </div>
    <div class="card">
      <h3>Kỷ luật vận hành xưởng nhãn</h3>
      <ul>{rule_items}</ul>
    </div>
  </div>
</section>

<section class="slide">
  <div class="hdr"><h1>3/5 · Đồng thuận IAA: v0 → v1 trên 2 Overlap Clips</h1><span>Nhóm {team}</span></div>
  <div class="body">
    <div class="grid2" style="flex:0 0 auto;">
      <div class="card">
        <h3>Bảng chỉ số v0 → v1</h3>
        <table>
          <tr><th>Chỉ số</th><th class="num">v0</th><th class="num">v1</th><th class="num">Δ</th></tr>
          <tr><td>F1 tổng (micro)</td><td class="num">{v0['f1']:.3f}</td><td class="num"><b>{v1['f1']:.3f}</b></td><td class="num">{v1['f1']-v0['f1']:+.3f}</td></tr>
          <tr><td>Độ lệch đường vạch</td><td class="num">{v0['lane_px']:.1f} px</td><td class="num"><b>{v1['lane_px']:.1f} px</b></td><td class="num">{v1['lane_px']-v0['lane_px']:+.1f} px</td></tr>
          <tr><td>Cohen's kappa</td><td class="num">{v0['kappa']:.3f}</td><td class="num"><b>{v1['kappa']:.3f}</b></td><td class="num">{v1['kappa']-v0['kappa']:+.3f}</td></tr>
          <tr><td>ID switch</td><td class="num">{v0['id_switch']}</td><td class="num"><b>{v1['id_switch']}</b></td><td class="num">{v1['id_switch']-v0['id_switch']:+d}</td></tr>
          <tr><td>Flicker</td><td class="num">{v0['flicker']}</td><td class="num"><b>{v1['flicker']}</b></td><td class="num">{v1['flicker']-v0['flicker']:+d}</td></tr>
        </table>
      </div>
      <div class="card" style="display:flex;align-items:center;justify-content:center;">
        <img src="{chart_uri}" style="max-width:100%;max-height:310px;" alt="Biểu đồ IAA v0 đến v1">
      </div>
    </div>
    <div class="card">
      <p><b>Overlap clips:</b> {esc(d3['overlap_desc'])} · <b>F1 so với Team-Gold:</b> {d3.get('gold_f1',0):.3f}</p>
      <p>{esc(d3['note'])}</p>
    </div>
  </div>
</section>

<section class="slide">
  <div class="hdr"><h1>4/5 · 2 Edge Case tiêu biểu &amp; Kết quả duyệt CR Form</h1><span>Nhóm {team}</span></div>
  <div class="body"><div class="grid2">{''.join(ec_cards)}</div></div>
</section>

<section class="slide">
  <div class="hdr"><h1>5/5 · Quyết định Release / Hold / Rework &amp; Bài học</h1><span>Nhóm {team}</span></div>
  <div class="body">
    <div class="badge">QUYẾT ĐỊNH: {esc(d5['decision'].upper())} &nbsp;|&nbsp; Mẫu: {d5['sample_count']} nhãn · Nặng: {d5['severe']} · Chính: {d5['major_pct']:.1f}% · Nhẹ: {d5['minor']} · QCD: {d5['qcd']}</div>
    <div class="grid2">
      <div class="card">
        <h3>Cơ sở quyết định &amp; Rủi ro còn lại</h3>
        <p><b>Lý do khớp quy tắc QC 2:</b> {esc(d5['reason'])}</p>
        <p><b>Rủi ro còn lại:</b> {esc(d5['residual_risk'])}</p>
      </div>
      <div class="card">
        <h3>1 Bài học cốt lõi của nhóm</h3>
        <p style="font-size:18px;line-height:1.65;">{esc(d5['lesson_learned'])}</p>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")
    return out_html


def main() -> int:
    parser = argparse.ArgumentParser(description="Task 7: Tạo khuôn 5 slide (present.pptx + present.html).")
    parser.add_argument("--config", type=Path, default=Path("code/slides_data.json"))
    parser.add_argument("--out-pptx", type=Path, default=Path("present.pptx"))
    parser.add_argument("--out-html", type=Path, default=Path("present.html"))
    parser.add_argument("--chart-png", type=Path, default=Path("code/iaa_chart.png"))
    args = parser.parse_args()

    data = json.loads(args.config.read_text(encoding="utf-8"))
    chart = make_iaa_chart(data["slide3_iaa"]["v0"], data["slide3_iaa"]["v1"], args.chart_png)
    build_pptx(data, chart, args.out_pptx)
    build_html_slides(data, chart, args.out_html)
    print(f"[OK] Đã tạo slide: {args.out_pptx} và {args.out_html}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
