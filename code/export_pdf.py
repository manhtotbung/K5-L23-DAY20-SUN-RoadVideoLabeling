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
import base64
import html
import mimetypes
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


def _img_data_uri(src: str, base_dir: Optional[Path]) -> Optional[str]:
    if base_dir is None:
        return None
    p = (base_dir / src).resolve()
    if not p.exists() or not p.is_file():
        return None
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or "image/jpeg"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _inline_md(text: str, base_dir: Optional[Path] = None) -> str:
    s = html.escape(text)

    def _repl_img(m: re.Match) -> str:
        alt, src = m.group(1), m.group(2)
        uri = _img_data_uri(src, base_dir)
        if uri:
            return f'<img src="{uri}" alt="{alt}" style="max-width:100%;height:auto;border-radius:6px;display:block;margin:4px auto;">'
        return f"<i>[{alt}: {src}]</i>"

    s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _repl_img, s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<span>\1</span>", s)
    s = re.sub(r"(?<!href=\")(https?://[^\s<]+)", r'<a href="\1">\1</a>', s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = s.replace("&lt;br&gt;", "<br>")
    return s


def markdown_to_html(md_text: str, title: str, base_dir: Optional[Path] = None, compact: bool = False) -> str:
    """Chuyển đổi Markdown chuẩn (heading, list, table, code block, image, blockquote) sang HTML."""
    lines = md_text.splitlines()
    out = []
    in_ul = False
    in_ol = False
    in_table = False
    in_code = False
    code_buf = []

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

        if s.startswith("```"):
            close_lists()
            close_table()
            if not in_code:
                in_code = True
                code_buf = []
            else:
                out.append("<pre>" + html.escape("\n".join(code_buf)) + "</pre>")
                in_code = False
                code_buf = []
            i += 1
            continue

        if in_code:
            code_buf.append(raw)
            i += 1
            continue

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
                out.append("<table><thead><tr>" + "".join(f"<th>{_inline_md(c, base_dir)}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
                # Bỏ qua dòng gạch ngang | --- | --- |
                if i + 1 < len(lines) and set(lines[i + 1].replace("|", "").replace(":", "").replace("-", "").strip()) == set():
                    i += 2
                    continue
            else:
                out.append("<tr>" + "".join(f"<td>{_inline_md(c, base_dir)}</td>" for c in cells) + "</tr>")
            i += 1
            continue

        close_table()

        if s.startswith("### "):
            close_lists()
            out.append(f"<h3>{_inline_md(s[4:], base_dir)}</h3>")
        elif s.startswith("## "):
            close_lists()
            out.append(f"<h2>{_inline_md(s[3:], base_dir)}</h2>")
        elif s.startswith("# "):
            close_lists()
            out.append(f"<h1>{_inline_md(s[2:], base_dir)}</h1>")
        elif s.startswith("> "):
            close_lists()
            out.append(f"<blockquote>{_inline_md(s[2:], base_dir)}</blockquote>")
        elif re.match(r"^\d+\.\s+", s):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item = re.sub(r"^\d+\.\s+", "", s)
            out.append(f"<li>{_inline_md(item, base_dir)}</li>")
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
            out.append(f"<li>{_inline_md(body_item, base_dir)}</li>")
        else:
            close_lists()
            out.append(f"<p>{_inline_md(s, base_dir)}</p>")
        i += 1

    close_lists()
    close_table()
    if in_code and code_buf:
        out.append("<pre>" + html.escape("\n".join(code_buf)) + "</pre>")

    body = "\n".join(out)
    if compact:
        css_extra = """
  @page { size: A4; margin: 6mm 9mm; }
  body { font-size: 7.9pt; line-height: 1.23; }
  h1 { font-size: 12.5pt; margin: 0 0 3px; padding-bottom: 2px; }
  h2 { font-size: 9.4pt; margin: 5px 0 2px; }
  p, li { margin: 1px 0; }
  ul, ol { padding-left: 14px; margin: 1.5px 0; }
  table { font-size: 7.6pt; margin: 2.5px 0; }
  th, td { padding: 2.5px 5px; }
  code { font-size: 7.5pt; padding: 0 2.5px; }
  hr { margin: 3px 0; }
"""
    else:
        css_extra = ""
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  @page {{ size: A4; margin: 12mm 14mm; }}
  body {{ font-family: "Segoe UI", system-ui, sans-serif; font-size: 10pt; line-height: 1.45; color: #222; margin: 0; }}
  h1 {{ font-size: 16pt; color: #1a3355; border-bottom: 3px solid #2e548a; padding-bottom: 4px; margin: 0 0 8px; }}
  h2 {{ font-size: 12.2pt; color: #2e548a; margin: 12px 0 6px; page-break-after: avoid; }}
  h3 {{ font-size: 10.8pt; color: #1a3355; margin: 8px 0 4px; page-break-after: avoid; }}
  p, li {{ margin: 3px 0; }}
  ul, ol {{ padding-left: 18px; margin: 4px 0; }}
  code {{ font-family: Consolas, monospace; font-size: 9pt; background: #e8effa; padding: 1px 4px; border-radius: 3px; color: #1a3355; }}
  pre {{ font-family: Consolas, monospace; font-size: 8.8pt; background: #f4f7fc; border: 1px solid #d5deec; border-left: 4px solid #2e548a; padding: 8px 10px; border-radius: 4px; white-space: pre-wrap; margin: 6px 0; }}
  blockquote {{ margin: 6px 0; padding: 6px 10px; border-left: 4px solid #c83538; background: #fdf3f3; font-size: 9.5pt; }}
  table {{ width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 9.2pt; }}
  th {{ background: #2e548a; color: #fff; text-align: left; padding: 5px 8px; }}
  td {{ border: 1px solid #d5deec; padding: 5px 8px; vertical-align: top; }}
  img {{ max-width: 100%; max-height: 260px; object-fit: contain; }}
  hr {{ border: 0; border-top: 1px solid #d5deec; margin: 8px 0; }}
  {css_extra}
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
    parser.add_argument("--one-page", action="store_true", help="Chế độ gọn 1 trang A4 (dùng cho guideline_v0/v1)")
    args = parser.parse_args()

    if args.html:
        html_to_pdf(args.html, args.out)
        print(f"[OK] Đã xuất PDF: {args.out}")
        return 0

    md_text = args.md.read_text(encoding="utf-8")
    rendered = markdown_to_html(md_text, title=args.md.stem, base_dir=args.md.resolve().parent, compact=args.one_page)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_html = Path(tmp) / f"{args.md.stem}.html"
        tmp_html.write_text(rendered, encoding="utf-8")
        html_to_pdf(tmp_html, args.out)
    print(f"[OK] Đã xuất PDF từ Markdown: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
