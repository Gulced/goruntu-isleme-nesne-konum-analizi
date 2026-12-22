"""teslim/BMT317_Sunum.pptx dosyasının PDF kopyasını üretir (Google Chrome ile).

Yalnızca sunum.py'nin kullandığı öğeleri çizer: metin, şekil, çizgi, tablo, resim.
"""

import base64
import html
import subprocess
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
prs = Presentation(ROOT / "teslim" / "BMT317_Sunum.pptx")
EMU = 9525  # 1 CSS pikseli


def px(value):
    return value / EMU


def box(shape, extra=""):
    return (f"position:absolute;left:{px(shape.left):.1f}px;top:{px(shape.top):.1f}px;"
            f"width:{px(shape.width):.1f}px;height:{px(shape.height):.1f}px;{extra}")


def paragraphs(frame, default=18):
    out = []
    for p in frame.paragraphs:
        align = {2: "center", 3: "right"}.get(int(p.alignment or 1), "left")
        runs = []
        for run in p.runs:
            size = run.font.size.pt if run.font.size else default
            color = "#000000"
            if run.font.color and run.font.color.type is not None:
                color = f"#{run.font.color.rgb}"
            runs.append(f'<span style="font-size:{size}pt;color:{color};font-weight:{700 if run.font.bold else 400}">'
                        f"{html.escape(run.text)}</span>")
        after = p.space_after.pt if p.space_after else 0
        out.append(f'<p style="text-align:{align};margin:0 0 {after}pt">{"".join(runs) or f"<span style=font-size:{default}pt>&nbsp;</span>"}</p>')
    return "".join(out)


def render(shape):
    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
        data = base64.b64encode(shape.image.blob).decode()
        return f'<img style="{box(shape)}" src="data:{shape.image.content_type};base64,{data}">'
    if shape.shape_type == MSO_SHAPE_TYPE.LINE:
        line = shape.line
        x1, y1, x2, y2 = (px(v) for v in (shape.begin_x, shape.begin_y, shape.end_x, shape.end_y))
        return (f'<svg style="position:absolute;left:0;top:0" width="100%" height="100%"><line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                f'stroke="#{line.color.rgb}" stroke-width="{line.width.pt * 4 / 3}"/></svg>')
    if shape.has_table:
        rows = []
        for i, row in enumerate(shape.table.rows):
            fill = "#4f81bd" if i == 0 else ("#d0d8e8" if i % 2 else "#e9edf4")
            cells = []
            for cell in row.cells:
                content = paragraphs(cell.text_frame)
                if i == 0:
                    content = content.replace("font-weight:400", "font-weight:700")
                fill = f"#{cell.fill.fore_color.rgb}" if cell.fill.type == 1 else "#ffffff"
                cells.append(f'<td style="background:{fill}">{content}</td>')
            rows.append(f'<tr style="background:{fill};height:{px(row.height):.1f}px">{"".join(cells)}</tr>')
        columns = "".join(f'<col style="width:{px(c.width):.1f}px">' for c in shape.table.columns)
        return (f'<table style="position:absolute;left:{px(shape.left)}px;top:{px(shape.top)}px;width:{px(shape.width)}px">'
                f"<colgroup>{columns}</colgroup>{''.join(rows)}</table>")
    if shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
        style = ""
        if shape.fill.type == 1:
            style += f"background:#{shape.fill.fore_color.rgb};"
        if shape.line.fill.type == 1:
            style += f"border:1.5px solid #{shape.line.color.rgb};box-sizing:border-box;"
        if shape.auto_shape_type == MSO_SHAPE.OVAL:
            style += "border-radius:50%;"
        elif shape.auto_shape_type == MSO_SHAPE.ROUNDED_RECTANGLE:
            style += "border-radius:14px;"
        return f'<div style="{box(shape, style)}"></div>'
    frame = shape.text_frame
    return (f'<div style="position:absolute;left:{px(shape.left)}px;top:{px(shape.top)}px;width:{px(shape.width)}px;'
            f'padding:4.8px 9.6px;box-sizing:border-box">{paragraphs(frame)}</div>')


width, height = px(prs.slide_width), px(prs.slide_height)
pages = []
for slide in prs.slides:
    background = "#ffffff"
    if slide.background._element.bg is not None and slide.background.fill.type == 1:
        background = f"#{slide.background.fill.fore_color.rgb}"
    pages.append(f'<section style="background:{background}">' + "".join(render(s) for s in slide.shapes) + "</section>")
document = (f'<!doctype html><meta charset="utf-8"><style>@page{{size:{width}px {height}px;margin:0}}'
            "body{margin:0;font-family:Calibri,Carlito,Helvetica,Arial,sans-serif;line-height:1.2;-webkit-print-color-adjust:exact}"
            f"section{{position:relative;width:{width}px;height:{height}px;overflow:hidden;break-after:page}}"
            "table{border-collapse:collapse;table-layout:fixed}td{border:1px solid #fff;padding:4px 9px;vertical-align:top}</style>"
            + "".join(pages))
target = ROOT / "teslim" / "BMT317_Sunum.pdf"
with tempfile.TemporaryDirectory() as folder:
    page = Path(folder) / "sunum.html"
    page.write_text(document, encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={folder}/chrome", "--no-pdf-header-footer",
                    f"--print-to-pdf={target}", page.as_uri()], check=True, capture_output=True, timeout=90)
print(target)
