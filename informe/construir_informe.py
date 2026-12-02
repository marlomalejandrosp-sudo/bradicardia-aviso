"""Construye informe.docx (y informe.pdf si hay Microsoft Word) a partir de
informe/borrador_informe.md.

Uso, desde la raíz del repositorio:
    python informe/construir_informe.py

El Markdown admite el subconjunto usado en el borrador: títulos (##, ###,
####), párrafos, listas con viñetas o numeradas (dos niveles), tablas,
imágenes con pie de figura, citas (>), bloques de código y **negrita**,
*cursiva* y `código` dentro del texto.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DIR = Path(__file__).resolve().parent
ORIGEN = DIR / "borrador_informe.md"
DOCX = DIR / "informe.docx"
PDF = DIR / "informe.pdf"

AZUL = RGBColor(0x1F, 0x3A, 0x5F)


# --------------------------------------------------------------------------
# Utilidades de formato
# --------------------------------------------------------------------------
def texto_con_formato(parrafo, texto: str) -> None:
    """Añade texto interpretando **negrita**, *cursiva* y `código`."""
    patron = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    for trozo in patron.split(texto):
        if not trozo:
            continue
        if trozo.startswith("**"):
            parrafo.add_run(trozo[2:-2]).bold = True
        elif trozo.startswith("`"):
            r = parrafo.add_run(trozo[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
        elif trozo.startswith("*"):
            parrafo.add_run(trozo[1:-1]).italic = True
        else:
            parrafo.add_run(trozo)


def campo(parrafo, instruccion: str) -> None:
    """Inserta un campo de Word (PAGE, TOC...)."""
    r = parrafo.add_run()
    ini = OxmlElement("w:fldChar")
    ini.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruccion
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "(actualice el índice)"
    fin = OxmlElement("w:fldChar")
    fin.set(qn("w:fldCharType"), "end")
    for e in (ini, instr, sep, txt, fin):
        r._r.append(e)


def sombrear(celda, color: str) -> None:
    tc = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tc.append(shd)


def configurar_estilos(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    for nivel, tam in [(1, 16), (2, 13), (3, 11.5)]:
        est = doc.styles[f"Heading {nivel}"]
        est.font.name = "Calibri"
        est.font.size = Pt(tam)
        est.font.color.rgb = AZUL
        est.font.bold = True
        est.paragraph_format.space_before = Pt(14 if nivel == 1 else 10)
        est.paragraph_format.space_after = Pt(6)
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Cm(2.5)
        s.left_margin = s.right_margin = Cm(2.5)


# --------------------------------------------------------------------------
# Bloques
# --------------------------------------------------------------------------
def agregar_tabla(doc: Document, filas: list[str]) -> None:
    celdas = [[c.strip() for c in f.strip().strip("|").split("|")] for f in filas]
    celdas = [f for f in celdas if not all(re.fullmatch(r":?-+:?", c) for c in f)]
    ncol = len(celdas[0])
    tabla = doc.add_table(rows=len(celdas), cols=ncol)
    tabla.style = "Table Grid"
    tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
    tam = Pt(8.5) if ncol >= 7 else Pt(9.5)
    for i, fila in enumerate(celdas):
        for j in range(ncol):
            celda = tabla.cell(i, j)
            p = celda.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            texto_con_formato(p, fila[j] if j < len(fila) else "")
            for r in p.runs:
                r.font.size = tam
                if i == 0:
                    r.bold = True
            if i == 0:
                sombrear(celda, "DCE6F1")
    doc.add_paragraph()


def agregar_imagen(doc: Document, pie: str, ruta: str) -> None:
    archivo = (DIR / ruta).resolve()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(archivo), width=Cm(15.5))
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    texto_con_formato(c, pie)
    for r in c.runs:
        r.italic = True
        r.font.size = Pt(9.5)


def portada(doc: Document, lineas: list[str]) -> None:
    textos = [l.strip() for l in lineas if l.strip() and l.strip() != "---"]
    for _ in range(4):
        doc.add_paragraph()
    for i, t in enumerate(textos):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        texto_con_formato(p, t)
        for r in p.runs:
            r.font.size = Pt(20 if i == 0 else 13)
            if i == 0:
                r.font.color.rgb = AZUL
        if i == 0:
            for _ in range(4):
                doc.add_paragraph()
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)
    # Índice automático
    h = doc.add_paragraph("Índice")
    h.runs[0].bold = True
    h.runs[0].font.size = Pt(16)
    h.runs[0].font.color.rgb = AZUL
    campo(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u')
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def numero_de_pagina(doc: Document) -> None:
    pie = doc.sections[0].footer.paragraphs[0]
    pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    campo(pie, "PAGE")


# --------------------------------------------------------------------------
def construir() -> None:
    lineas = ORIGEN.read_text(encoding="utf-8").splitlines()
    pendientes = [l for l in lineas if "[VERIFICAR" in l or "[RESULTADO" in l]
    if pendientes:
        print("AVISO: quedan marcas sin resolver:")
        for l in pendientes:
            print("   ", l[:110])

    doc = Document()
    configurar_estilos(doc)
    numero_de_pagina(doc)

    # Portada: desde «## Portada» hasta el siguiente «## ».
    i_port = next(i for i, l in enumerate(lineas) if l.startswith("## Portada"))
    i_fin = next(i for i in range(i_port + 1, len(lineas)) if lineas[i].startswith("## "))
    portada(doc, lineas[i_port + 1:i_fin])

    i, n = i_fin, len(lineas)
    while i < n:
        l = lineas[i]
        s = l.strip()
        if not s or s == "---":
            i += 1
        elif s.startswith("```"):
            i += 1
            while i < n and not lineas[i].strip().startswith("```"):
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.left_indent = Cm(0.8)
                r = p.add_run(lineas[i])
                r.font.name = "Consolas"
                r.font.size = Pt(9.5)
                i += 1
            doc.add_paragraph()
            i += 1
        elif s.startswith("#### "):
            doc.add_heading(s[5:], level=3)
            i += 1
        elif s.startswith("### "):
            doc.add_heading(s[4:], level=2)
            i += 1
        elif s.startswith("## "):
            doc.add_heading(s[3:], level=1)
            i += 1
        elif s.startswith("|"):
            bloque = []
            while i < n and lineas[i].strip().startswith("|"):
                bloque.append(lineas[i])
                i += 1
            agregar_tabla(doc, bloque)
        elif (m := re.match(r"!\[(.*)\]\((.*)\)", s)):
            agregar_imagen(doc, m.group(1), m.group(2))
            i += 1
        elif s.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.8)
            texto_con_formato(p, s.lstrip("> ").strip())
            for r in p.runs:
                r.italic = True
            i += 1
        elif (m := re.match(r"^(\s*)(- |\d+\. )(.*)", l)):
            sangria = len(m.group(1)) // 2
            numerada = m.group(2)[0].isdigit()
            estilo = ("List Number" if numerada else "List Bullet") + (" 2" if sangria else "")
            p = doc.add_paragraph(style=estilo)
            p.paragraph_format.space_after = Pt(3)
            texto_con_formato(p, m.group(3))
            i += 1
        else:
            # Párrafo: une líneas consecutivas.
            partes = [s]
            i += 1
            while i < n and lineas[i].strip() and not re.match(
                    r"^(\s*(- |\d+\. )|#|\||!\[|>|```|---)", lineas[i].strip()):
                partes.append(lineas[i].strip())
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            texto_con_formato(p, " ".join(partes))

    # Word pregunta al abrir si actualiza los campos (así se rellena el índice).
    act = OxmlElement("w:updateFields")
    act.set(qn("w:val"), "true")
    doc.settings.element.append(act)
    try:
        doc.save(DOCX)
        print(f"Guardado: {DOCX}")
    except PermissionError:
        print(f"AVISO: no se pudo guardar {DOCX.name} (¿está abierto en Word?). Ciérrelo y repita.")


# --------------------------------------------------------------------------
# PDF: Markdown -> HTML -> PDF con el navegador Edge (sin depender de Word)
# --------------------------------------------------------------------------
HTML = DIR / "informe.html"
CSS = """
@page { size: A4; margin: 2.3cm 2.3cm 2.5cm 2.3cm; }
body { font-family: Calibri, 'Segoe UI', Arial, sans-serif; font-size: 11pt; line-height: 1.4;
       color: #111; }
h1 { font-size: 16pt; color: #1F3A5F; margin-top: 18pt; page-break-after: avoid; }
h2 { font-size: 13pt; color: #1F3A5F; margin-top: 14pt; page-break-after: avoid; }
h3 { font-size: 11.5pt; color: #1F3A5F; margin-top: 10pt; page-break-after: avoid; }
p { text-align: justify; margin: 0 0 6pt 0; }
ul, ol { margin: 0 0 6pt 0; }
li { margin-bottom: 2pt; }
table { border-collapse: collapse; margin: 6pt auto 10pt auto; font-size: 9pt;
        page-break-inside: avoid; }
th, td { border: 1px solid #888; padding: 2pt 5pt; vertical-align: top; }
th { background: #DCE6F1; }
figure { text-align: center; margin: 8pt 0 10pt 0; page-break-inside: avoid; }
figure img { max-width: 100%; max-height: 17cm; }
figcaption { font-style: italic; font-size: 9.5pt; }
code, pre { font-family: Consolas, monospace; font-size: 9.5pt; }
pre { background: #f3f3f3; padding: 6pt; }
blockquote { font-style: italic; margin-left: 1cm; }
.portada { text-align: center; page-break-after: always; padding-top: 5cm; }
.portada .titulo { font-size: 20pt; color: #1F3A5F; font-weight: bold; margin-bottom: 4cm; }
.portada p { text-align: center; font-size: 13pt; }
.indice { page-break-after: always; }
.indice a { color: #111; text-decoration: none; }
.indice .n2 { margin-left: 1cm; } .indice .n3 { margin-left: 2cm; font-size: 10pt; }
.indice p { margin: 0 0 2pt 0; text-align: left; }
.salto { page-break-before: always; }
"""


def _inline_html(texto: str) -> str:
    import html
    t = html.escape(texto, quote=False)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", t)
    return t


def construir_html() -> None:
    lineas = ORIGEN.read_text(encoding="utf-8").splitlines()
    i_port = next(i for i, l in enumerate(lineas) if l.startswith("## Portada"))
    i_fin = next(i for i in range(i_port + 1, len(lineas)) if lineas[i].startswith("## "))
    textos = [l.strip() for l in lineas[i_port + 1:i_fin] if l.strip() and l.strip() != "---"]
    out = ['<div class="portada">', f'<div class="titulo">{_inline_html(textos[0].strip("*"))}</div>']
    out += [f"<p>{_inline_html(t)}</p>" for t in textos[1:]] + ["</div>"]

    cuerpo, indice, nh = [], [], 0
    lista = []  # pila de listas abiertas: (tipo, sangría)

    def cerrar_listas(hasta=-1):
        while lista and lista[-1][1] > hasta:
            cuerpo.append(f"</{lista.pop()[0]}>")

    i, n = i_fin, len(lineas)
    while i < n:
        l, s = lineas[i], lineas[i].strip()
        m_lista = re.match(r"^(\s*)(- |\d+\. )(.*)", l)
        if not m_lista and s:
            cerrar_listas()
        if not s or s == "---":
            i += 1
        elif s.startswith("```"):
            i += 1
            bloque = []
            while i < n and not lineas[i].strip().startswith("```"):
                bloque.append(lineas[i])
                i += 1
            import html
            cuerpo.append("<pre>" + html.escape("\n".join(bloque)) + "</pre>")
            i += 1
        elif (m := re.match(r"^(#{2,4}) (.*)", s)):
            nivel = len(m.group(1)) - 1
            nh += 1
            clase = ' class="salto"' if nivel == 1 and nh > 1 else ""
            cuerpo.append(f'<h{nivel} id="s{nh}"{clase}>{_inline_html(m.group(2))}</h{nivel}>')
            indice.append(f'<p class="n{nivel}"><a href="#s{nh}">{_inline_html(m.group(2))}</a></p>')
            i += 1
        elif s.startswith("|"):
            filas = []
            while i < n and lineas[i].strip().startswith("|"):
                c = [x.strip() for x in lineas[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", x) for x in c):
                    filas.append(c)
                i += 1
            t = ["<table>", "<tr>" + "".join(f"<th>{_inline_html(x)}</th>" for x in filas[0]) + "</tr>"]
            t += ["<tr>" + "".join(f"<td>{_inline_html(x)}</td>" for x in f) + "</tr>" for f in filas[1:]]
            cuerpo.append("\n".join(t + ["</table>"]))
        elif (m := re.match(r"!\[(.*)\]\((.*)\)", s)):
            ruta = (DIR / m.group(2)).resolve().as_uri()
            cuerpo.append(f'<figure><img src="{ruta}"><figcaption>{_inline_html(m.group(1))}'
                          "</figcaption></figure>")
            i += 1
        elif s.startswith(">"):
            cuerpo.append(f"<blockquote>{_inline_html(s.lstrip('> ').strip())}</blockquote>")
            i += 1
        elif m_lista:
            sangria = len(m_lista.group(1)) // 2
            tipo = "ol" if m_lista.group(2)[0].isdigit() else "ul"
            if not lista or sangria > lista[-1][1]:
                cuerpo.append(f"<{tipo}>")
                lista.append((tipo, sangria))
            else:
                cerrar_listas(sangria)
                if not lista:
                    cuerpo.append(f"<{tipo}>")
                    lista.append((tipo, sangria))
            cuerpo.append(f"<li>{_inline_html(m_lista.group(3))}</li>")
            i += 1
        else:
            partes = [s]
            i += 1
            while i < n and lineas[i].strip() and not re.match(
                    r"^(\s*(- |\d+\. )|#|\||!\[|>|```|---)", lineas[i].strip()):
                partes.append(lineas[i].strip())
                i += 1
            cuerpo.append(f"<p>{_inline_html(' '.join(partes))}</p>")
    cerrar_listas()

    out += ['<div class="indice"><h1>Índice</h1>', *indice, "</div>", *cuerpo]
    HTML.write_text(f'<!doctype html><html lang="es"><head><meta charset="utf-8">'
                    f"<title>Informe</title><style>{CSS}</style></head><body>"
                    + "\n".join(out) + "</body></html>", encoding="utf-8")
    print(f"Guardado: {HTML}")


def a_pdf() -> None:
    """Imprime informe.html a PDF con Microsoft Edge en modo sin ventana."""
    import subprocess
    construir_html()
    edge = next((p for p in [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")] if p.exists()), None)
    if edge is None:
        print("No se encontró Edge: abra informe.html en un navegador e imprima a PDF.")
        return
    subprocess.run([str(edge), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, timeout=180)
    print(f"Guardado: {PDF}")


if __name__ == "__main__":
    construir()
    if "--pdf" in sys.argv:
        a_pdf()
