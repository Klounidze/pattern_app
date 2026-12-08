"""
Генерация SVG 1:1, разбивка на A4 (каждая страница — самостоятельный кусок
геометрии, без <use> и вложенных viewBox), экспорт PDF.
"""
import math
import re
from typing import List, Tuple

CM = 37.795


# ---------- утилиты ----------
def svg_path(points_cm: List[Tuple[float, float]], close=True) -> str:
    d = "M " + " L ".join(f"{x*CM:.2f},{y*CM:.2f}" for x, y in points_cm)
    return d + (" Z" if close else "")


def wrap_svg(width_cm: float, height_cm: float, body: str,
             with_grid=True) -> str:
    w = width_cm * CM
    h = height_cm * CM
    grid = ""
    if with_grid:
        lines = []
        step = CM
        x = 0.0
        while x <= w:
            lines.append(
                f'<line x1="{x:.2f}" y1="0" x2="{x:.2f}" y2="{h:.2f}" '
                f'stroke="#eee" stroke-width="0.5"/>')
            x += step
        y = 0.0
        while y <= h:
            lines.append(
                f'<line x1="0" y1="{y:.2f}" x2="{w:.2f}" y2="{y:.2f}" '
                f'stroke="#eee" stroke-width="0.5"/>')
            y += step
        x = 0.0
        while x <= w:
            lines.append(
                f'<line x1="{x:.2f}" y1="0" x2="{x:.2f}" y2="{h:.2f}" '
                f'stroke="#bbb" stroke-width="0.8"/>')
            x += 5 * CM
        y = 0.0
        while y <= h:
            lines.append(
                f'<line x1="0" y1="{y:.2f}" x2="{w:.2f}" y2="{y:.2f}" '
                f'stroke="#bbb" stroke-width="0.8"/>')
            y += 5 * CM
        grid = "\n".join(lines)

    ctrl = (f'<rect x="{w-11*CM:.2f}" y="{h-11*CM:.2f}" width="{10*CM:.2f}" '
            f'height="{10*CM:.2f}" fill="none" stroke="red" stroke-width="1"/>'
            f'<text x="{w-10.7*CM:.2f}" y="{h-10.3*CM:.2f}" font-size="10" '
            f'fill="red">10 см</text>')

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" '
            f'height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}">'
            f'<rect width="100%" height="100%" fill="white"/>'
            f'{grid}{body}{ctrl}</svg>')


# ---------- общая «болванка» корсажа ----------
def _bodice_parts(m: dict):
    neck = m["neck_half"]
    sh = m["shoulder"]
    bw = m["chest_half"] / 2
    ah = m["armhole_depth"]
    wh = m["waist_half"]
    bl = m["back_len"]

    back = [
        (0, 0),
        (neck, 0),
        (neck + 1.5, 2),
        (neck + sh, 6),
        (neck + sh + 1, ah),
        (neck + sh + bw * 0.6, ah + 8),
        (wh, bl),
        (0, bl),
    ]
    front = [
        (0, 0),
        (neck, 0),
        (neck + sh, 6),
        (neck + sh + 1, ah),
        (neck + sh + bw * 0.6, ah + 8),
        (wh, bl),
        (0, bl),
    ]
    return back, front


# ---------- лекала ----------
def build_jumpsuit_body(m: dict) -> str:
    parts = []
    x0, y0 = 5, 5

    neck = m["neck_half"]
    sh = m["shoulder"]
    bw = m["chest_half"] / 2
    ah = m["armhole_depth"]
    wh = m["waist_half"]
    hh = m["hip_half"]
    bl = m["back_len"]
    leg = m["leg_len"]
    crotch = m["crotch_depth"]

    back = [
        (x0, y0),
        (x0 + neck, y0),
        (x0 + neck + 1.5, y0 + 2),
        (x0 + neck + sh, y0 + 6),
        (x0 + neck + sh + 1, y0 + ah),
        (x0 + neck + sh + bw * 0.6, y0 + ah + 8),
        (x0 + wh + 6, y0 + bl),
        (x0 + hh + 4, y0 + bl + 15),
        (x0 + hh + 4, y0 + bl + crotch),
        (x0 + hh + 6, y0 + bl + leg),
        (x0 + hh - 12, y0 + bl + leg),
        (x0 + hh - 12, y0 + bl + crotch + 4),
        (x0 + wh - 6, y0 + bl),
        (x0, y0 + bl),
    ]
    parts.append(f'<path d="{svg_path(back)}" fill="#e8f5e9" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{x0*CM}" y="{(y0-1)*CM}" font-size="12">Спинка</text>')
    parts.append(
        f'<rect x="{(x0+hh-12)*CM:.2f}" y="{(y0+bl+leg)*CM:.2f}" '
        f'width="{(18)*CM:.2f}" height="{m["cuff_w"]*CM:.2f}" '
        f'fill="#c8e6c9" stroke="black" stroke-width="0.8"/>')

    dx = hh * 2 + 20
    front = [
        (x0 + dx, y0),
        (x0 + dx + neck, y0),
        (x0 + dx + neck + sh, y0 + 6),
        (x0 + dx + neck + sh + 1, y0 + ah),
        (x0 + dx + neck + sh + bw * 0.6, y0 + ah + 8),
        (x0 + dx + wh + 6, y0 + bl),
        (x0 + dx + hh + 4, y0 + bl + 15),
        (x0 + dx + hh + 4, y0 + bl + crotch),
        (x0 + dx + hh + 6, y0 + bl + leg),
        (x0 + dx + hh - 12, y0 + bl + leg),
        (x0 + dx + hh - 12, y0 + bl + crotch + 4),
        (x0 + dx + wh - 6, y0 + bl),
        (x0 + dx, y0 + bl),
    ]
    parts.append(f'<path d="{svg_path(front)}" fill="#fce4ec" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{(x0+dx)*CM:.2f}" y="{(y0-1)*CM:.2f}" '
                 f'font-size="12">Полочка</text>')
    parts.append(
        f'<rect x="{(x0+dx+hh-12)*CM:.2f}" y="{(y0+bl+leg)*CM:.2f}" '
        f'width="{(18)*CM:.2f}" height="{m["cuff_w"]*CM:.2f}" '
        f'fill="#f8bbd0" stroke="black" stroke-width="0.8"/>')

    cx = (x0 + wh + 2)
    parts.append(
        f'<line x1="{cx*CM:.2f}" y1="{(y0+bl-10)*CM:.2f}" '
        f'x2="{cx*CM:.2f}" y2="{(y0+bl-25)*CM:.2f}" '
        f'stroke="red" stroke-dasharray="2,2"/>')

    return wrap_svg(dx + hh + 30, y0 + bl + leg + m["cuff_w"] + 10,
                    "\n".join(parts))


def build_dress_body(m: dict) -> str:
    parts = []
    x0, y0 = 5, 5
    neck = m["neck_half"]
    sh = m["shoulder"]
    bw = m["chest_half"] / 2
    ah = m["armhole_depth"]
    wh = m["waist_half"]
    hh = m["hip_half"]
    bl = m["back_len"]
    dl = m["dress_len"]

    back = [
        (x0, y0),
        (x0 + neck, y0),
        (x0 + neck + 1.5, y0 + 2),
        (x0 + neck + sh, y0 + 6),
        (x0 + neck + sh + 1, y0 + ah),
        (x0 + neck + sh + bw * 0.6, y0 + ah + 8),
        (x0 + wh + 4, y0 + bl),
        (x0 + hh + 6, y0 + bl + 20),
        (x0 + hh + 10, y0 + bl + dl),
        (x0, y0 + bl + dl),
        (x0, y0 + bl),
    ]
    parts.append(f'<path d="{svg_path(back)}" fill="#e8f5e9" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{x0*CM}" y="{(y0-1)*CM}" font-size="12">Спинка</text>')

    dx = hh * 2 + 20
    front = [
        (x0 + dx, y0),
        (x0 + dx + neck, y0),
        (x0 + dx + neck + sh, y0 + 6),
        (x0 + dx + neck + sh + 1, y0 + ah),
        (x0 + dx + neck + sh + bw * 0.6, y0 + ah + 8),
        (x0 + dx + wh + 4, y0 + bl),
        (x0 + dx + hh + 6, y0 + bl + 20),
        (x0 + dx + hh + 10, y0 + bl + dl),
        (x0 + dx, y0 + bl + dl),
        (x0 + dx, y0 + bl),
    ]
    parts.append(f'<path d="{svg_path(front)}" fill="#fce4ec" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{(x0+dx)*CM:.2f}" y="{(y0-1)*CM:.2f}" '
                 f'font-size="12">Полочка</text>')

    return wrap_svg(dx + hh + 30, y0 + bl + dl + 10, "\n".join(parts))


def build_pants_body(m: dict) -> str:
    parts = []
    x0, y0 = 5, 5
    wh = m["waist_half"]
    hh = m["hip_half"]
    crotch = m["crotch_depth"]
    leg = m["pants_len"]

    back = [
        (x0, y0),
        (x0 + wh, y0),
        (x0 + hh + 4, y0 + 18),
        (x0 + hh + 4, y0 + crotch),
        (x0 + hh - 8, y0 + leg),
        (x0, y0 + leg),
        (x0 + 6, y0 + crotch),
    ]
    parts.append(f'<path d="{svg_path(back)}" fill="#e8f5e9" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{x0*CM}" y="{(y0-1)*CM}" font-size="12">'
                 f'Задняя половинка</text>')

    dx = hh * 2 + 20
    front = [
        (x0 + dx, y0),
        (x0 + dx + wh, y0),
        (x0 + dx + hh + 4, y0 + 18),
        (x0 + dx + hh + 4, y0 + crotch),
        (x0 + dx + hh - 8, y0 + leg),
        (x0 + dx, y0 + leg),
        (x0 + dx + 4, y0 + crotch),
    ]
    parts.append(f'<path d="{svg_path(front)}" fill="#fce4ec" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{(x0+dx)*CM:.2f}" y="{(y0-1)*CM:.2f}" '
                 f'font-size="12">Передняя половинка</text>')

    return wrap_svg(dx + hh + 30, y0 + leg + 10, "\n".join(parts))


def build_skirt_body(m: dict) -> str:
    parts = []
    x0, y0 = 5, 5
    wh = m["waist_half"]
    hh = m["hip_half"]
    sl = m["skirt_len"]

    back = [(x0, y0), (x0 + wh, y0), (x0 + hh + 10, y0 + sl), (x0, y0 + sl)]
    parts.append(f'<path d="{svg_path(back)}" fill="#e8f5e9" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{x0*CM}" y="{(y0-1)*CM}" font-size="12">'
                 f'Заднее полотнище</text>')

    dx = hh * 2 + 20
    front = [(x0 + dx, y0), (x0 + dx + wh, y0),
             (x0 + dx + hh + 10, y0 + sl), (x0 + dx, y0 + sl)]
    parts.append(f'<path d="{svg_path(front)}" fill="#fce4ec" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{(x0+dx)*CM:.2f}" y="{(y0-1)*CM:.2f}" '
                 f'font-size="12">Переднее полотнище</text>')

    return wrap_svg(dx + hh + 30, sl + 20, "\n".join(parts))


def build_top_body(m: dict) -> str:
    parts = []
    x0, y0 = 5, 5
    back, front = _bodice_parts(m)

    b = [(x0 + x, y0 + y) for x, y in back]
    parts.append(f'<path d="{svg_path(b)}" fill="#e8f5e9" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{x0*CM}" y="{(y0-1)*CM}" font-size="12">Спинка</text>')

    dx = m["hip_half"] * 2 + 20
    f = [(x0 + dx + x, y0 + y) for x, y in front]
    parts.append(f'<path d="{svg_path(f)}" fill="#fce4ec" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{(x0+dx)*CM:.2f}" y="{(y0-1)*CM:.2f}" '
                 f'font-size="12">Полочка</text>')

    return wrap_svg(dx + m["hip_half"] + 30, m["back_len"] + 20,
                    "\n".join(parts))


def build_coat_body(m: dict) -> str:
    parts = []
    x0, y0 = 5, 5
    neck = m["neck_half"]
    sh = m["shoulder"]
    bw = m["chest_half"] / 2
    ah = m["armhole_depth"]
    wh = m["waist_half"]
    hh = m["hip_half"]
    bl = m["back_len"]
    cl = m["coat_len"]

    back = [
        (x0, y0),
        (x0 + neck, y0),
        (x0 + neck + 1.5, y0 + 2),
        (x0 + neck + sh, y0 + 6),
        (x0 + neck + sh + 1, y0 + ah),
        (x0 + neck + sh + bw * 0.6, y0 + ah + 8),
        (x0 + wh + 8, y0 + bl),
        (x0 + hh + 12, y0 + bl + 25),
        (x0 + hh + 16, y0 + bl + cl),
        (x0, y0 + bl + cl),
        (x0, y0 + bl),
    ]
    parts.append(f'<path d="{svg_path(back)}" fill="#e8f5e9" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{x0*CM}" y="{(y0-1)*CM}" font-size="12">Спинка</text>')

    dx = hh * 2 + 20
    front = [
        (x0 + dx, y0),
        (x0 + dx + neck, y0),
        (x0 + dx + neck + sh, y0 + 6),
        (x0 + dx + neck + sh + 1, y0 + ah),
        (x0 + dx + neck + sh + bw * 0.6, y0 + ah + 8),
        (x0 + dx + wh + 8, y0 + bl),
        (x0 + dx + hh + 12, y0 + bl + 25),
        (x0 + dx + hh + 16, y0 + bl + cl),
        (x0 + dx, y0 + bl + cl),
        (x0 + dx, y0 + bl),
    ]
    parts.append(f'<path d="{svg_path(front)}" fill="#fce4ec" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(f'<text x="{(x0+dx)*CM:.2f}" y="{(y0-1)*CM:.2f}" '
                 f'font-size="12">Полочка</text>')

    return wrap_svg(dx + hh + 30, bl + cl + 20, "\n".join(parts))


def build_sleeve(m: dict) -> str:
    parts = []
    x0, y0 = 5, 5
    top = m["sleeve_w"] / 2
    cuff = m["sleeve_cuff"] / 2
    length = m["sleeve_len"]
    head = m["armhole_depth"] * 0.8

    pts = [
        (x0, y0 + head),
        (x0 + 5, y0),
        (x0 + top, y0),
        (x0 + top, y0 + length),
        (x0 + cuff, y0 + length),
        (x0 + 5, y0 + length),
    ]
    parts.append(f'<path d="{svg_path(pts)}" fill="#e3f2fd" '
                 f'stroke="black" stroke-width="1.2"/>')
    parts.append(
        f'<rect x="{(x0+cuff)*CM:.2f}" y="{(y0+length)*CM:.2f}" '
        f'width="{(top-cuff)*CM:.2f}" height="{m["cuff_w"]*CM:.2f}" '
        f'fill="#bbdefb" stroke="black" stroke-width="0.8"/>')
    parts.append(f'<text x="{x0*CM:.2f}" y="{(y0-1)*CM:.2f}" '
                 f'font-size="12">Рукав (x2)</text>')
    return wrap_svg(top + 20, length + head + m["cuff_w"] + 10,
                    "\n".join(parts))


def build_body_for(garment: str, m: dict) -> str:
    return {
        "jumpsuit": build_jumpsuit_body,
        "dress": build_dress_body,
        "pants": build_pants_body,
        "skirt": build_skirt_body,
        "top": build_top_body,
        "coat": build_coat_body,
    }[garment](m)


def needs_sleeve(garment: str) -> bool:
    return garment in {"jumpsuit", "dress", "top", "coat"}


# ---------- A4-разбивка (без <use>, без вложенных viewBox) ----------
def split_svg_to_a4_pages(svg_full: str,
                          a4_w_cm: float = 21.0,
                          a4_h_cm: float = 29.7,
                          margin_cm: float = 1.0) -> List[str]:
    """
    Режет полотно на страницы A4. Каждая страница — самостоятельный SVG
    с СВОИМ куском геометрии, сдвинутым в локальные координаты.
    """
    m = re.search(r'width="([\d.]+)" height="([\d.]+)"', svg_full)
    if not m:
        return [svg_full]
    W, H = float(m.group(1)), float(m.group(2))  # px

    # внутренности исходного SVG (без внешнего <svg> и белого фона)
    inner = re.sub(r"^.*?<svg[^>]*>", "", svg_full, flags=re.S)
    inner = re.sub(r"</svg>\s*$", "", inner, flags=re.S)
    # убираем фоновый <rect width="100%" .../>
    inner = re.sub(
        r'<rect width="100%" height="100%" fill="white"\s*/?>', '', inner)

    usable_w = a4_w_cm - 2 * margin_cm      # см
    usable_h = a4_h_cm - 2 * margin_cm
    cols = math.ceil((W / CM) / usable_w)
    rows = math.ceil((H / CM) / usable_h)

    page_w_px = a4_w_cm * CM
    page_h_px = a4_h_cm * CM
    win_w_px = usable_w * CM
    win_h_px = usable_h * CM

    pages: List[str] = []
    for r in range(rows):
        for c in range(cols):
            ox = c * win_w_px          # смещение окна в px исходного полотна
            oy = r * win_h_px

            # переносим содержимое в локальную систему страницы
            page_content = (
                f'<g transform="translate({margin_cm*CM - ox:.2f},'
                f'{margin_cm*CM - oy:.2f})">{inner}</g>'
            )

            # маска-обрезка по окну страницы
            clip_id = f"clip_{r}_{c}"
            defs = (
                f'<defs><clipPath id="{clip_id}">'
                f'<rect x="{margin_cm*CM:.2f}" y="{margin_cm*CM:.2f}" '
                f'width="{win_w_px:.2f}" height="{win_h_px:.2f}"/>'
                f'</clipPath></defs>'
            )

            # контрольный квадрат 10×10 см и подпись
            ctrl_x = page_w_px - 12 * CM
            ctrl_y = page_h_px - 12 * CM
            ctrl = (
                f'<rect x="{ctrl_x:.2f}" y="{ctrl_y:.2f}" '
                f'width="{10*CM:.2f}" height="{10*CM:.2f}" '
                f'fill="none" stroke="red" stroke-width="1"/>'
                f'<text x="{ctrl_x+2:.2f}" y="{ctrl_y+12:.2f}" '
                f'font-size="10" fill="red">10 см</text>'
            )

            label = (
                f'<text x="6" y="{page_h_px-6:.2f}" font-size="9" fill="#666">'
                f'Лист {r+1}-{c+1} из {rows}-{cols} · масштаб 1:1</text>'
            )

            page_svg = (
                f'<svg xmlns="http://www.w3.org/2000/svg" '
                f'width="{page_w_px:.2f}" height="{page_h_px:.2f}" '
                f'viewBox="0 0 {page_w_px:.2f} {page_h_px:.2f}">'
                f'<rect width="100%" height="100%" fill="white"/>'
                f'{defs}'
                f'<g clip-path="url(#{clip_id})">{page_content}</g>'
                f'{ctrl}{label}'
                f'</svg>'
            )
            pages.append(page_svg)

    return pages


# ---------- PDF ----------
def _svg_to_pdf_cairo(pages_svg: List[str], out_path: str) -> bool:
    try:
        import cairosvg
        import io as _io
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import ImageReader

        c = canvas.Canvas(out_path, pagesize=A4)
        for page_svg in pages_svg:
            png = cairosvg.svg2png(
                bytestring=page_svg.encode("utf-8"),
                output_width=2480, output_height=3508,
            )
            img = ImageReader(_io.BytesIO(png))
            w, h = A4
            c.drawImage(img, 0, 0, width=w, height=h)
            c.showPage()
        c.save()
        return True
    except Exception:
        return False


def _svg_to_pdf_svglib(pages_svg: List[str], out_path: str) -> bool:
    try:
        from svglib.svglib import svg2rlg
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import A4
        import io as _io

        c = canvas.Canvas(out_path, pagesize=A4)
        page_w, page_h = A4
        for page_svg in pages_svg:
            drawing = svg2rlg(_io.StringIO(page_svg))
            if drawing is None:
                continue
            scale = min(page_w / drawing.width, page_h / drawing.height)
            drawing.scale(scale, scale)
            drawing.width *= scale
            drawing.height *= scale
            drawing.drawOn(c, 0, page_h - drawing.height)
            c.showPage()
        c.save()
        return True
    except Exception:
        return False


def svg_pages_to_pdf_bytes(svg_pages: List[str]) -> bytes:
    import tempfile
    import os

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    tmp.close()
    try:
        if _svg_to_pdf_cairo(svg_pages, tmp.name):
            with open(tmp.name, "rb") as f:
                return f.read()
        if _svg_to_pdf_svglib(svg_pages, tmp.name):
            with open(tmp.name, "rb") as f:
                return f.read()
        raise RuntimeError(
            "Не удалось собрать PDF. Установите svglib или cairosvg.")
    finally:
        try:
            os.remove(tmp.name)
        except OSError:
            pass