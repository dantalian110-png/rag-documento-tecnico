"""Genera el mini corpus sintético de prueba en ./documentos/ y su manifest.json.

Suposición declarada: el caso no trae documentos, así que se crean 4 PDF de prueba
con contradicciones, una tabla restringida y una página escaneada.

Los permisos, la versión y el estado NO se leen del texto del PDF: viven en el
manifest.json y los asigna el código de ingesta.
"""
import json
import random
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageFilter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DOCS = Path(__file__).parent / "documentos"
DOCS.mkdir(exist_ok=True)
S = getSampleStyleSheet()


def pdf(nombre, story):
    SimpleDocTemplate(str(DOCS / nombre), pagesize=letter).build(story)


# 1. Política 2021 (obsoleta). Habla de alimentación y plazo, NO de transporte.
pdf("Politica_Viaticos_2021.pdf", [
    Paragraph("Política de Viáticos y Reembolsos 2021", S["Heading1"]),
    Paragraph("Versión 2021. Documento reemplazado por una política posterior.", S["Italic"]),
    Spacer(1, 12),
    Paragraph("El tope máximo para el reembolso de viáticos por concepto de alimentación es de "
              "$50 USD diarios.", S["Normal"]),
    Spacer(1, 8),
    Paragraph("El colaborador cuenta con un plazo máximo de 5 días hábiles tras concluir el viaje "
              "para entregar sus comprobantes.", S["Normal"]),
])

# 2. Política 2024 (vigente). 3 páginas: el dato exclusivo (transporte) está en la pág. 2.
pdf("Politica_Viaticos_2024.pdf", [
    Paragraph("Política de Viáticos y Reembolsos 2024", S["Heading1"]),
    Paragraph("Versión 2024. Vigente.", S["Italic"]),
    Spacer(1, 12),
    Paragraph("El tope máximo para el reembolso de viáticos por concepto de alimentación es de "
              "$100 USD diarios.", S["Normal"]),
    Spacer(1, 8),
    Paragraph("El colaborador cuenta con un plazo máximo de 3 días hábiles tras concluir el viaje "
              "para entregar sus comprobantes.", S["Normal"]),
    PageBreak(),
    Paragraph("Transporte durante el viaje", S["Heading2"]),
    Paragraph("El tope diario para transporte terrestre (taxi, aplicaciones de movilidad y "
              "casetas) es de $35 USD por día de viaje.", S["Normal"]),
    Spacer(1, 8),
    Paragraph("Los traslados en avión se solicitan a través del área de viajes corporativos "
              "con al menos 7 días de anticipación.", S["Normal"]),
    PageBreak(),
    Paragraph("Disposiciones generales", S["Heading2"]),
    Paragraph("Esta política aplica a todos los colaboradores y sustituye a cualquier versión "
              "anterior. Las excepciones requieren autorización del director del área.", S["Normal"]),
])

# 3. Tabulador (restringido a rrhh). 2 páginas: la tabla está en la pág. 2.
tabla = Table([
    ["Puesto", "Nivel", "Banda salarial mensual (USD)", "Beneficios"],
    ["Ingeniero Junior", "L3", "2,000 - 3,000", "Seguro de gastos médicos básico"],
    ["Ingeniero Senior", "L5", "4,500 - 6,500", "Seguro de gastos médicos mayor, bono anual"],
    ["Gerente de TI", "L6", "7,000 - 9,500", "Seguro mayor, bono anual, vales"],
], colWidths=[110, 50, 150, 190])
tabla.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
    ("GRID", (0, 0), (-1, -1), 0.8, colors.black),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
]))
pdf("Tabulador_Salarial_2024.pdf", [
    Paragraph("Tabulador Salarial 2024", S["Heading1"]),
    Paragraph("Documento de uso interno del área de Recursos Humanos.", S["Normal"]),
    PageBreak(),
    Paragraph("Bandas salariales por puesto", S["Heading2"]),
    Spacer(1, 8),
    tabla,
])

# 4. Documento escaneado: contenido propio (comprobantes extraviados), solo imagen.
tmp = DOCS / "_tmp_origen.pdf"
SimpleDocTemplate(str(tmp), pagesize=letter).build([
    Paragraph("Procedimiento para comprobantes extraviados", S["Heading1"]),
    Spacer(1, 12),
    Paragraph("En caso de pérdida de un comprobante de viáticos, el colaborador debe solicitar un "
              "duplicado al proveedor dentro de los 2 días hábiles siguientes.", S["Normal"]),
    Spacer(1, 8),
    Paragraph("Si no es posible obtener el duplicado, el colaborador debe firmar una declaración "
              "de comprobante extraviado y entregarla a su jefe directo para su autorización.", S["Normal"]),
])
pagina = pdfium.PdfDocument(str(tmp))[0].render(scale=2.2).to_pil().convert("L")
random.seed(7)
img = pagina.rotate(0.8, expand=True, fillcolor=255).filter(ImageFilter.GaussianBlur(0.6))
px = img.load()
for _ in range(img.width * img.height // 60):  # ruido tipo escáner
    x, y = random.randrange(img.width), random.randrange(img.height)
    px[x, y] = max(0, min(255, px[x, y] + random.randint(-35, 35)))
img.convert("RGB").save(DOCS / "Politica_Viaticos_Escaneada.pdf", resolution=170)
tmp.unlink()

manifest = {
    "Politica_Viaticos_2021.pdf": {"version": "2021", "estado": "obsoleto", "rol_permitido": "general"},
    "Politica_Viaticos_2024.pdf": {"version": "2024", "estado": "vigente", "rol_permitido": "general"},
    "Tabulador_Salarial_2024.pdf": {"version": "2024", "estado": "vigente", "rol_permitido": "rrhh"},
    "Politica_Viaticos_Escaneada.pdf": {"version": "2024", "estado": "vigente", "rol_permitido": "general"},
}
(DOCS / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
print("Corpus generado en", DOCS)
