"""Vista previa aproximada de un .pptx sin PowerPoint (PNG por diapositiva + PDF)
y detección de texto desbordado.

Dibuja con Pillow las formas que usa construir_presentacion.py (rectángulos,
rectángulos redondeados, flechas, cuadros de texto, imágenes y tablas) con las
fuentes reales de Windows (Calibri, Consolas) y mide cada línea para partir el
texto como lo haría PowerPoint. No es un renderizado exacto: sirve para detectar
desbordes, solapamientos y diapositivas vacías.

Uso:
    python presentacion/vista_previa.py presentacion/presentacion_v2.pptx
"""

from __future__ import annotations

import sys
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

ANCHO_PX = 1600
FUENTES = {
    ("Calibri", False): "calibri.ttf", ("Calibri", True): "calibrib.ttf",
    ("Consolas", False): "consola.ttf", ("Consolas", True): "consolab.ttf",
}
_cache: dict = {}


def fuente(nombre, negrita, px):
    clave = (nombre or "Calibri", bool(negrita), px)
    if clave not in _cache:
        archivo = FUENTES.get(clave[:2], "calibri.ttf")
        _cache[clave] = ImageFont.truetype(str(Path("C:/Windows/Fonts") / archivo), px)
    return _cache[clave]


class Lienzo:
    def __init__(self, prs):
        self.k = ANCHO_PX / prs.slide_width  # px por EMU
        self.alto = round(prs.slide_height * self.k)
        self.pt = ANCHO_PX / (prs.slide_width / 12700)  # px por punto
        self.avisos: list[str] = []

    def px(self, emu):
        return emu * self.k


def color(c, defecto):
    try:
        return "#" + str(c.rgb)
    except Exception:
        return defecto


def partir(texto, f, ancho):
    """Parte un párrafo en líneas que caben en `ancho` px. Devuelve (líneas, palabra_larga)."""
    lineas, actual, larga = [], "", False
    for palabra in texto.split(" "):
        prueba = (actual + " " + palabra) if actual else palabra
        if f.getlength(prueba) <= ancho or not actual:
            actual = prueba
            if f.getlength(palabra) > ancho:
                larga = True
        else:
            lineas.append(actual)
            actual = palabra
    lineas.append(actual)
    return lineas, larga


def maquetar(lz, tf, ancho_px):
    """Devuelve [(línea, fuente, color, alineación, alto_línea)] y el alto total."""
    filas, total = [], 0.0
    for p in tf.paragraphs:
        runs = p.runs
        texto = "".join(r.text for r in runs)
        r0 = runs[0] if runs else None
        tam = (r0.font.size.pt if r0 is not None and r0.font.size else 18)
        f = fuente(r0.font.name if r0 is not None else None,
                   r0.font.bold if r0 is not None else False, max(6, round(tam * lz.pt)))
        col = color(r0.font.color, "#000000") if r0 is not None else "#000000"
        lh = tam * lz.pt * 1.2
        lineas, larga = partir(texto, f, ancho_px) if texto else ([""], False)
        if larga:
            lz.avisos.append(f"palabra más ancha que la caja: «{texto[:40]}»")
        for ln in lineas:
            filas.append((ln, f, col, p.alignment, lh))
            total += lh
        esp = p.space_after.pt * lz.pt if p.space_after is not None else 0
        if p is tf.paragraphs[-1]:
            esp = 0  # el espacio tras el último párrafo no ocupa sitio visible
        total += esp
        filas.append((None, None, None, None, esp))
    return filas, total


def dibujar_texto(lz, dib, tf, x, y, w, h, anclaje_defecto, alin_defecto, nombre):
    mi = lz.px(tf.margin_left if tf.margin_left is not None else 91440)
    md = lz.px(tf.margin_right if tf.margin_right is not None else 91440)
    ms = lz.px(tf.margin_top if tf.margin_top is not None else 45720)
    mb = lz.px(tf.margin_bottom if tf.margin_bottom is not None else 45720)
    filas, total = maquetar(lz, tf, w - mi - md)
    if not any(f[0] for f in filas):
        return y + h
    anclaje = tf.vertical_anchor or anclaje_defecto
    if anclaje == MSO_ANCHOR.MIDDLE:
        cy = y + ms + (h - ms - mb - total) / 2
    elif anclaje == MSO_ANCHOR.BOTTOM:
        cy = y + h - mb - total
    else:
        cy = y + ms
    for ln, f, col, alin, lh in filas:
        if ln is None:
            cy += lh
            continue
        alin = alin if alin is not None else alin_defecto
        lw = f.getlength(ln)
        if alin == PP_ALIGN.CENTER:
            cx = x + (w - lw) / 2
        elif alin == PP_ALIGN.RIGHT:
            cx = x + w - md - lw
        else:
            cx = x + mi
        dib.text((cx, cy + (lh - f.size * 1.0) / 2), ln, font=f, fill=col)
        cy += lh
    fin = cy
    if total > h - ms - mb + lz.px(0.3 * 360000) and anclaje != MSO_ANCHOR.MIDDLE:
        lz.avisos.append(f"{nombre}: el texto ocupa {total / lz.px(360000):.1f} cm y la caja "
                         f"{(h - ms - mb) / lz.px(360000):.1f} cm")
    if anclaje == MSO_ANCHOR.MIDDLE and total > h - ms - mb + 2:
        lz.avisos.append(f"{nombre}: el texto no cabe en la forma")
    return fin


def renderizar(prs):
    lz = Lienzo(prs)
    imagenes, avisos = [], []
    for n, diapo in enumerate(prs.slides, 1):
        lz.avisos = []
        im = Image.new("RGB", (ANCHO_PX, lz.alto), "white")
        dib = ImageDraw.Draw(im)
        ocupado = []  # (x0, y0, x1, y1, nombre) de los contenidos
        for s in diapo.shapes:
            x, y, w, h = lz.px(s.left), lz.px(s.top), lz.px(s.width), lz.px(s.height)
            nombre = f"forma «{s.name}»"
            if x < -1 or y < -1 or x + w > ANCHO_PX + 1 or y + h > lz.alto + 1:
                lz.avisos.append(f"{nombre} se sale de la diapositiva")
            if s.shape_type == MSO_SHAPE_TYPE.PICTURE:
                foto = Image.open(BytesIO(s.image.blob)).convert("RGB").resize(
                    (max(1, round(w)), max(1, round(h))))
                im.paste(foto, (round(x), round(y)))
                if s.line.fill.type is not None:
                    dib.rectangle([x, y, x + w, y + h], outline="#52514E", width=2)
                ocupado.append((x, y, x + w, y + h, "imagen"))
            elif s.has_table if hasattr(s, "has_table") else False:
                t = s.table
                anchos = [lz.px(c.width) for c in t.columns]
                cy = y
                for i, fila in enumerate(t.rows):
                    altos = []
                    for j, celda in enumerate(fila.cells):
                        m = lz.px(celda.margin_left) + lz.px(celda.margin_right)
                        _, tot = maquetar(lz, celda.text_frame, anchos[j] - m)
                        altos.append(tot + lz.px(celda.margin_top) + lz.px(celda.margin_bottom))
                    ah = max(lz.px(fila.height), max(altos))
                    cx = x
                    for j, celda in enumerate(fila.cells):
                        fondo = color(celda.fill.fore_color, "#FFFFFF") if celda.fill.type == 1 else "#FFFFFF"
                        dib.rectangle([cx, cy, cx + anchos[j], cy + ah], fill=fondo,
                                      outline="#888888", width=1)
                        tf = celda.text_frame
                        mi, ms = lz.px(celda.margin_left), lz.px(celda.margin_top)
                        filas, tot = maquetar(lz, tf, anchos[j] - mi - lz.px(celda.margin_right))
                        yy = cy + (ah - tot) / 2
                        for ln, f, col, alin, lh in filas:
                            if ln is None:
                                yy += lh
                                continue
                            lw = f.getlength(ln)
                            xx = cx + (anchos[j] - lw) / 2 if alin == PP_ALIGN.CENTER else cx + mi
                            dib.text((xx, yy + (lh - f.size) / 2), ln, font=f, fill=col)
                            yy += lh
                        cx += anchos[j]
                    cy += ah
                ocupado.append((x, y, x + w, cy, "tabla"))
                if cy > lz.px(prs.slide_height) - lz.px(1.1 * 360000):
                    lz.avisos.append(f"la tabla termina a {cy / lz.px(360000):.1f} cm (pie a 18 cm)")
            elif s.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                relleno = color(s.fill.fore_color, None) if s.fill.type == 1 else None
                tipo = s.auto_shape_type
                if tipo == MSO_SHAPE.RIGHT_ARROW:
                    mx = x + w * 0.6
                    dib.polygon([(x, y + h * 0.25), (mx, y + h * 0.25), (mx, y), (x + w, y + h / 2),
                                 (mx, y + h), (mx, y + h * 0.75), (x, y + h * 0.75)], fill=relleno)
                elif tipo == MSO_SHAPE.ROUNDED_RECTANGLE:
                    dib.rounded_rectangle([x, y, x + w, y + h], radius=min(w, h) * 0.16, fill=relleno)
                else:
                    dib.rectangle([x, y, x + w, y + h], fill=relleno)
                if s.has_text_frame and s.text_frame.text.strip():
                    dibujar_texto(lz, dib, s.text_frame, x, y, w, h, MSO_ANCHOR.MIDDLE,
                                  PP_ALIGN.CENTER, nombre)
            elif s.has_text_frame:
                fin = dibujar_texto(lz, dib, s.text_frame, x, y, w, h, MSO_ANCHOR.TOP,
                                    PP_ALIGN.LEFT, nombre)
                if s.text_frame.text.strip() and "Proyecto de Curso IA" not in s.text_frame.text:
                    ocupado.append((x, y, x + w, fin, f"texto «{s.text_frame.text[:25]}»"))
        # Solapamientos entre contenidos (texto, imágenes, tablas)
        for a in range(len(ocupado)):
            for b in range(a + 1, len(ocupado)):
                A, B = ocupado[a], ocupado[b]
                sx = min(A[2], B[2]) - max(A[0], B[0])
                sy = min(A[3], B[3]) - max(A[1], B[1])
                if sx > 8 and sy > 8 and "Gracias" not in A[4]:
                    lz.avisos.append(f"se solapan {A[4]} y {B[4]} ({sy / lz.px(360000):.1f} cm)")
        if len(diapo.shapes) < 3:
            lz.avisos.append("diapositiva casi vacía")
        avisos += [f"Diapositiva {n}: {a}" for a in lz.avisos]
        imagenes.append(im)
    return imagenes, avisos


def main(ruta: str) -> None:
    ruta = Path(ruta)
    prs = Presentation(ruta)
    imagenes, avisos = renderizar(prs)
    carpeta = ruta.parent / "vista_previa"
    carpeta.mkdir(exist_ok=True)
    for i, im in enumerate(imagenes, 1):
        im.save(carpeta / f"{ruta.stem}_{i:02d}.png")
    pdf = ruta.with_name(ruta.stem + "_vista_previa.pdf")
    imagenes[0].save(pdf, save_all=True, append_images=imagenes[1:], resolution=120)
    print(f"{len(imagenes)} diapositivas -> {carpeta} y {pdf.name}")
    print("\n".join(avisos) if avisos else "Sin avisos de desborde ni solapamiento.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "presentacion/presentacion_v2.pptx")
