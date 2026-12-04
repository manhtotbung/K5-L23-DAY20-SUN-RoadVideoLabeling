"""Tiện ích xuất Markdown (guideline_v0.md, guideline_v1.md) hoặc HTML (present.html) sang PDF.

Ưu tiên dùng Microsoft Edge / Google Chrome chế độ headless (--print-to-pdf) có sẵn trên Windows
để giữ trọn vẹn tiếng Việt có dấu, bảng biểu và định dạng 16:9 của 5 slide.

Cách dùng:
  python code/export_pdf.py --md guideline_v0.md --out guideline_v0.pdf
  python code/export_pdf.py --md guideline_v1.md --out guideline_v1.pdf
  python code/export_pdf.py --html present.html --out present.pdf
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional


def find_chromium() -> Optional[Path]:
    candidates = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return Path(c)
    return None


def _inline_md(text: str) -> str:
    s = html.escape(text)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"(?<!href=\")(https?://[^\s<]+)", r'<a href="\1">\1</a>', s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = s.replace("&lt;br&gt;", "<br>")
    return s


def markdown_to_html(md_text: str, title: str) -> str:
    """Chuyển đổi Markdown chuẩn (heading, list, table, blockquote) sang HTML gọn 1 trang A4."""
    lines = md_text.splitlines()
    out = []
    in_ul = False
    in_ol = False
    in_table = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    def close_table():
        nonlocal in_table
        if in_table:
            out.append("</tbody></table>")
            in_table = False

    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s:
            close_lists()
            close_table()
            i += 1
            continue

        if s == "---":
            close_lists()
            close_table()
            out.append("<hr>")
            i += 1
            continue

        if s.startswith("|") and s.endswith("|"):
            close_lists()
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not in_table:
                out.append("<table><thead><tr>" + "".join(f"<th>{_inline_md(c)}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
                # Bỏ qua dòng gạch ngang | --- | --- |
                if i + 1 < len(lines) and set(lines[i + 1].replace("|", "").replace(":", "").replace("-", "").strip()) == set():
                    i += 2
                    continue
            else:
                out.append("<tr>" + "".join(f"<td>{_inline_md(c)}</td>" for c in cells) + "</tr>")
            i += 1
            continue

        close_table()

        if s.startswith("### "):
            close_lists()
            out.append(f"<h3>{_inline_md(s[4:])}</h3>")
        elif s.startswith("## "):
            close_lists()
            out.append(f"<h2>{_inline_md(s[3:])}</h2>")
        elif s.startswith("# "):
            close_lists()
            out.append(f"<h1>{_inline_md(s[2:])}</h1>")
        elif s.startswith("> "):
            close_lists()
            out.append(f"<blockquote>{_inline_md(s[2:])}</blockquote>")
        elif re.match(r"^\d+\.\s+", s):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item = re.sub(r"^\d+\.\s+", "", s)
            out.append(f"<li>{_inline_md(item)}</li>")
        elif s.startswith("- ") or s.startswith("* "):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            body_item = s[2:]
            if body_item.startswith("[ ] "):
                body_item = "☐ " + body_item[4:]
            elif body_item.startswith("[x] ") or body_item.startswith("[X] "):
                body_item = "☑ " + body_item[4:]
            out.append(f"<li>{_inline_md(body_item)}</li>")
        else:
            close_lists()
            out.append(f"<p>{_inline_md(s)}</p>")
        i += 1

    close_lists()
    close_table()

    body = "\n".join(out)
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  @page {{ size: A4; margin: 12mm 14mm; }}
  body {{ font-family: "Segoe UI", system-ui, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #222; margin: 0; }}
  h1 {{ font-size: 16pt; color: #1a3355; border-bottom: 3px solid #2e548a; padding-bottom: 4px; margin: 0 0 8px; }}
  h2 {{ font-size: 12.5pt; color: #2e548a; margin: 12px 0 6px; }}
  h3 {{ font-size: 11pt; color: #1a3355; margin: 8px 0 4px; }}
  p, li {{ margin: 3px 0; }}
  ul, ol {{ padding-left: 18px; margin: 4px 0; }}
  code {{ font-family: Consolas, monospace; font-size: 9.5pt; background: #e8effa; padding: 1px 4px; border-radius: 3px; color: #1a3355; }}
  blockquote {{ margin: 6px 0; padding: 6px 10px; border-left: 4px solid #c83538; background: #fdf3f3; font-size: 9.8pt; }}
  table {{ width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 9.5pt; }}
  th {{ background: #2e548a; color: #fff; text-align: left; padding: 5px 8px; }}
  td {{ border: 1px solid #d5deec; padding: 5px 8px; vertical-align: top; }}
  hr {{ border: 0; border-top: 1px solid #d5deec; margin: 8px 0; }}
</style>
</head>
<body>{body}</body>
</html>
"""


def html_to_pdf(html_path: Path, out_pdf: Path) -> Path:
    browser = find_chromium()
    if browser is None:
        raise RuntimeError(
            "Không tìm thấy Microsoft Edge hoặc Chrome để in PDF headless. "
            f"Bạn có thể mở {html_path} trong trình duyệt rồi bấm Ctrl+P -> Save as PDF."
        )
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    uri = html_path.resolve().as_uri()
    cmd = [
        str(browser),
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={out_pdf.resolve()}",
        uri,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not out_pdf.exists():
        raise RuntimeError(f"Trình duyệt không sinh được file PDF: {out_pdf}")
    return out_pdf


def main() -> int:
    parser = argparse.ArgumentParser(description="Xuất Markdown hoặc HTML sang PDF bằng Edge/Chrome headless.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--md", type=Path, help="File Markdown (VD: guideline_v0.md)")
    group.add_argument("--html", type=Path, help="File HTML (VD: present.html)")
    parser.add_argument("--out", type=Path, required=True, help="File PDF đầu ra")
    args = parser.parse_args()

    if args.html:
        html_to_pdf(args.html, args.out)
        print(f"[OK] Đã xuất PDF: {args.out}")
        return 0

    md_text = args.md.read_text(encoding="utf-8")
    rendered = markdown_to_html(md_text, title=args.md.stem)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_html = Path(tmp) / f"{args.md.stem}.html"
        tmp_html.write_text(rendered, encoding="utf-8")
        html_to_pdf(tmp_html, args.out)
    print(f"[OK] Đã xuất PDF từ Markdown: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
