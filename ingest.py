"""Ingesta: PDF -> fragmentos con metadatos. Se procesa PÁGINA POR PÁGINA.

Por cada página:
  1. Si trae texto digital, se extrae directo (confianza 1.0).
  2. Si no (escaneada), se aplica OCR y la confianza es el promedio de Tesseract.
  3. Las tablas se extraen aparte, completas y con encabezados, en Markdown (un solo fragmento).
  4. Se quita el ruido repetido (encabezados, pies, números de página, notas de reforma).
Permisos, versión y estado vienen del manifest.json, NO del texto del documento.
"""
import json
import re
from collections import Counter
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium
import pytesseract

import config


def _idioma_ocr() -> str:
    """Usa spa+eng si Tesseract tiene español; si no, cae a eng."""
    disponibles = set(pytesseract.get_languages(config=""))
    pedidos = [i for i in config.OCR_IDIOMA.split("+") if i in disponibles]
    return "+".join(pedidos) or "eng"


def _ocr_pagina(ruta: Path, num_pagina: int) -> tuple[str, float]:
    img = pdfium.PdfDocument(str(ruta))[num_pagina - 1].render(scale=2.5).to_pil()
    datos = pytesseract.image_to_data(img, lang=_idioma_ocr(), output_type=pytesseract.Output.DICT)
    palabras, confs, lineas = [], [], {}
    for i, txt in enumerate(datos["text"]):
        c = float(datos["conf"][i])
        if txt.strip() and c >= 0:
            clave = (datos["block_num"][i], datos["par_num"][i], datos["line_num"][i])
            lineas.setdefault(clave, []).append(txt)
            confs.append(c / 100)
    texto = "\n".join(" ".join(p) for p in lineas.values())
    return texto, (sum(confs) / len(confs) if confs else 0.0)


def _tabla_a_markdown(tabla: list[list]) -> str:
    filas = [[(c or "").replace("\n", " ").strip() for c in fila] for fila in tabla]
    enc, cuerpo = filas[0], filas[1:]
    md = ["| " + " | ".join(enc) + " |", "|" + "---|" * len(enc)]
    md += ["| " + " | ".join(f) + " |" for f in cuerpo]
    return "\n".join(md)


_NUM_PAGINA = re.compile(r"^(?:Página:?\s*\d*|\d{1,4})$", re.IGNORECASE)
# Encabezado de artículo de un reglamento ("ARTÍCULO 38.-", "ARTÍCULO 71 Ter.-"); en mayúsculas, para no
# confundirlo con las referencias dentro del texto ("conforme al artículo 45").
_ARTICULO = re.compile(r"ARTÍCULO (\d+(?: Bis| Ter| Quáter)?)\.?-")
# Fracción de un artículo: número romano al inicio de línea ("I. El Corresponsable en ..., cuando:").
_FRACCION = re.compile(r"(?m)^([IVXLC]+)\.\s+")
# Después de este encabezado ya no hay artículos: son los transitorios de cada decreto de reforma.
_TRANSITORIOS = re.compile(r"(?m)^TRANSITORIOS$")
# Nota al pie de reforma: "483 Reforma publicada en la GOCDMX…", "140 Reformada en la GOCDMX…",
# "28Adición publicada…" (número pegado) o sin número cuando éste quedó en la línea anterior.
_NOTA_REFORMA = re.compile(r"^\d{0,4}\s*(?:Reforma|Reformad[oa]|Adición|Adicionad[oa]|Derogación|Derogad[oa]|"
                           r"Fe de erratas)(?:\s+publicad[oa])?(?:\s+en\s+la)+\s+(?:GOCDMX|GODF|Gaceta)")


def _normalizar(linea: str) -> str:
    return re.sub(r"\d+", "#", linea.strip())


def _lineas_repetidas(textos: list[str], min_paginas: int = 10, proporcion: float = 0.5) -> set[str]:
    """Encabezados y pies: líneas presentes en la mayoría de las páginas (con los dígitos normalizados)."""
    if len(textos) < min_paginas:
        return set()
    conteo = Counter()
    for t in textos:
        conteo.update({_normalizar(l) for l in t.splitlines() if l.strip()})
    return {l for l, n in conteo.items() if n >= proporcion * len(textos)}


def _limpiar(texto: str, repetidas: set[str]) -> str:
    """Quita números de página, notas al pie de reformas y encabezados/pies repetidos."""
    return "\n".join(l for l in texto.splitlines()
                     if not (l.strip() and (_NUM_PAGINA.match(l.strip()) or _NOTA_REFORMA.match(l.strip())
                                            or _normalizar(l) in repetidas)))


def _trocear(parrafo: str, max_chars: int) -> list[str]:
    """Un párrafo más largo que max_chars se corta por oraciones y, si no alcanza, por palabras."""
    if len(parrafo) <= max_chars:
        return [parrafo]
    trozos = []
    for oracion in re.split(r"(?<=[.;:])\s+", parrafo):
        while len(oracion) > max_chars:
            corte = oracion.rfind(" ", 0, max_chars)
            corte = corte if corte > 0 else max_chars
            trozos.append(oracion[:corte].strip())
            oracion = oracion[corte:].strip()
        trozos.append(oracion)
    return [t for t in trozos if t]


def _contexto(trozo: str, articulo: str, fraccion: str) -> tuple[str, str]:
    """Actualiza el artículo y la fracción vigentes con los encabezados del trozo, en orden de aparición.
    La fracción solo se guarda si su encabezado termina en ':' (introduce incisos); un artículo nuevo la borra.
    "TRANSITORIOS" borra ambos: los transitorios no pertenecen al último artículo."""
    encabezados = [*_ARTICULO.finditer(trozo), *_FRACCION.finditer(trozo), *_TRANSITORIOS.finditer(trozo)]
    for m in sorted(encabezados, key=lambda m: m.start()):
        if m.re is _TRANSITORIOS:
            articulo, fraccion = "", ""
        elif m.re is _ARTICULO:
            resto = " ".join(trozo[m.end():].split())
            fin = resto.find(":")
            articulo, fraccion = (f"{m.group(1)}: {resto[:fin + 1]}" if 0 <= fin <= 200 else m.group(1)), ""
        else:
            resto = " ".join(trozo[m.end():].split())
            fin = resto.find(":")
            fraccion = f"{m.group(1)}. {resto[:fin + 1]}" if 0 <= fin <= 150 else ""
    return articulo, fraccion


# Corte de párrafo: línea en blanco, o línea que empieza con mayúscula o con un inciso ("1)", "a)", "IV.").
_CORTE = re.compile(r"\n\s*\n|\n(?=[A-ZÁÉÍÓÚÑ¿¡]|\d{1,3}\)\s|[a-z]\)\s|[IVXLC]+\.\s)")


def _partir(texto: str, max_chars: int = 400) -> list[str]:
    """Agrupa párrafos hasta ~max_chars. El modelo de embeddings trunca a 128 tokens (~400-450
    caracteres en español): lo que pase de ahí no se embebe, por eso los párrafos largos se trocean."""
    parrafos = [t for p in _CORTE.split(texto) if p.strip() for t in _trocear(p.strip(), max_chars)]
    trozos, actual = [], ""
    for p in parrafos:
        if actual and len(actual) + len(p) > max_chars:
            trozos.append(actual)
            actual = p
        else:
            actual = f"{actual}\n{p}".strip()
    if actual:
        trozos.append(actual)
    return trozos


def ingestar_pdf(ruta: Path, meta_doc: dict) -> list[dict]:
    nombre = ruta.name
    base_id = re.sub(r"\W+", "_", ruta.stem).lower()
    fragmentos = []
    with pdfplumber.open(ruta) as pdf:
        paginas = []
        for pagina in pdf.pages:
            tablas = pagina.find_tables()
            cajas = [t.bbox for t in tablas]

            def fuera_de_tablas(obj, cajas=cajas):
                if obj.get("object_type") != "char":
                    return True
                cx, cy = (obj["x0"] + obj["x1"]) / 2, (obj["top"] + obj["bottom"]) / 2
                return not any(x0 <= cx <= x1 and y0 <= cy <= y1 for x0, y0, x1, y1 in cajas)

            # El texto de la página se extrae SIN las tablas, para no duplicarlas aplanadas.
            paginas.append((tablas, (pagina.filter(fuera_de_tablas).extract_text() or "").strip()))
        # Los encabezados/pies se detectan con TODAS las páginas del documento, antes de partir.
        repetidas = _lineas_repetidas([texto for _, texto in paginas])
        # Último "ARTÍCULO N.-" y última fracción con incisos vistos: dan contexto a los incisos sueltos.
        articulo, fraccion = "", ""
        for num, (tablas, texto) in enumerate(paginas, start=1):
            if len(texto) >= config.MIN_CHARS_TEXTO_DIGITAL or tablas:
                confianza = 1.0
            else:
                texto, confianza = _ocr_pagina(ruta, num)
            texto = _limpiar(texto, repetidas).strip()
            comunes = {
                "documento": nombre, "pagina": num,
                "version": meta_doc["version"], "estado": meta_doc["estado"],
                "rol_permitido": meta_doc["rol_permitido"],
                "confianza_ocr": round(confianza, 3),
            }
            n = 0
            # Si la página es casi solo una tabla, su título se antepone a la tabla (mejor contexto).
            titulo = ""
            if tablas and len(texto) < 150:
                titulo, texto = texto + "\n", ""
            for t in (tb.extract() for tb in tablas):
                if t and len(t) > 1:
                    n += 1
                    fragmentos.append({"id": f"{base_id}_p{num}_c{n:02d}",
                                       "texto": titulo + _tabla_a_markdown(t),
                                       "meta": {**comunes, "es_tabla": True}})
            for trozo in _partir(texto):
                n += 1
                prefijo = ""
                if articulo and not trozo.startswith("ARTÍCULO") and not _TRANSITORIOS.match(trozo):
                    # El encabezado de la fracción se hereda solo si el trozo no empieza con otra fracción.
                    heredada = f", fracción {fraccion}" if fraccion and not _FRACCION.match(trozo) else ""
                    prefijo = f"(Artículo {articulo}{heredada}) "
                fragmentos.append({"id": f"{base_id}_p{num}_c{n:02d}", "texto": prefijo + trozo,
                                   "meta": {**comunes, "es_tabla": False}})
                articulo, fraccion = _contexto(trozo, articulo, fraccion)
    return fragmentos


def ingestar_carpeta(manifest: Path = config.MANIFEST, carpeta: Path = config.PDF_DIR) -> list[dict]:
    """Ingesta los PDF del manifiesto del corpus. Un PDF que falta se reporta y se salta: no se indexa
    y evaluar.py salta sus escenarios."""
    documentos = json.loads(manifest.read_text(encoding="utf-8"))
    todos = []
    for nombre, meta in documentos.items():
        ruta = carpeta / nombre
        if not ruta.exists():
            print(f"[FALTA] {nombre}: no está en {carpeta}; se salta")
            continue
        todos += ingestar_pdf(ruta, meta)
    return todos


if __name__ == "__main__":
    for f in ingestar_carpeta():
        m = f["meta"]
        print(f"{f['id']:<42} pág {m['pagina']} | {m['rol_permitido']:<7} | tabla={m['es_tabla']!s:<5} "
              f"| conf={m['confianza_ocr']} | {f['texto'][:60]!r}")
