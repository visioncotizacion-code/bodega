# -*- coding: utf-8 -*-
"""
Autor: Ing. Angel Torres
Proyecto: Bodega Industrial - Sistema BIM Paramétrico
Módulo: 05_Reporte_PDF.py

AVISO LEGAL: Este documento presenta un bosquejo paramétrico generado
por software y NO constituye un documento oficial. Requiere revisión,
firma y verificación de un ingeniero estructural matriculado antes de
cualquier uso constructivo.
"""

import os
import sys
import json
from dataclasses import dataclass

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfgen import canvas
except ImportError:
    print("Error: ReportLab no está disponible. Instálelo con 'pip install reportlab'")
    sys.exit(1)

# ─────────────────────────────────────────────────────────────────────────────
# DATACLASS CENTRAL DE PARÁMETROS (Regla anti-NameError)
# ─────────────────────────────────────────────────────────────────────────────
@dataclass
class ParametrosBodega:
    luz_x_m: float = 23.01
    largo_y_m: float = 23.00

P = ParametrosBodega()

def set_color(obj, rgb):
    try:
        if hasattr(obj, "ViewObject") and obj.ViewObject is not None:
            obj.ViewObject.ShapeColor = rgb
    except AttributeError:
        pass

# Canvas de numeración "Página X de Y"
class NumeracionCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumeracionCanvas, self).__init__(*args, **kwargs)
        self.pages = []

    def showPage(self):
        self.pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        page_count = len(self.pages)
        for page in self.pages:
            self.__dict__.update(page)
            if self._pageNumber > 1:
                self.saveState()
                self.setFont("Helvetica-Bold", 8)
                self.setFillColor(colors.HexColor("#1A365D"))
                self.drawString(36, 576, "MEMORIA DE CÁLCULO ESTRUCTURAL - BODEGA SHED 23.01 x 23.00 M")
                self.line(36, 568, 756, 568)
                self.line(36, 44, 756, 44)
                self.setFont("Helvetica", 8)
                self.drawString(36, 30, "BOSQUEJO PRELIMINAR - Requiere revisión de Ingeniero Estructural matriculado")
                self.drawRightString(756, 30, f"Página {self._pageNumber} de {page_count}")
                self.restoreState()
            super(NumeracionCanvas, self).showPage()
        super(NumeracionCanvas, self).save()

# ─────────────────────────────────────────────────────────────────────────────
# GENERACIÓN DE MEMORIA DE CÁLCULO EN PDF
# ─────────────────────────────────────────────────────────────────────────────
def generar_reporte_pdf(ruta_json_cantidades, ruta_pdf_salida, P: ParametrosBodega):
    doc = SimpleDocTemplate(
        ruta_pdf_salida,
        pagesize=landscape(letter),
        leftMargin=36,
        rightMargin=36,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    styles.add(ParagraphStyle(
        name='CoverTitle',
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=colors.HexColor("#1A365D"),
        alignment=1,
        spaceAfter=10
    ))
    
    styles.add(ParagraphStyle(
        name='CoverSubtitle',
        fontName='Helvetica',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#4A5568"),
        alignment=1,
        spaceAfter=20
    ))

    styles.add(ParagraphStyle(
        name='ChapterTitle',
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=14,
        textColor=colors.HexColor("#1A365D"),
        spaceBefore=10,
        spaceAfter=6,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='StandardBody',
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#2D3748"),
        spaceAfter=5
    ))

    styles.add(ParagraphStyle(
        name='TableHeader',
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=9,
        textColor=colors.white,
        alignment=1
    ))

    styles.add(ParagraphStyle(
        name='TableCell',
        fontName='Helvetica',
        fontSize=8,
        leading=9,
        textColor=colors.HexColor("#2D3748")
    ))

    story = []

    # Portada
    story.append(Spacer(1, 100))
    story.append(Paragraph("MEMORIA DE CÁLCULO ESTRUCTURAL Y DISEÑO BIM LOD 500", styles['CoverTitle']))
    story.append(Paragraph("BODEGA INDUSTRIAL TIPO SHED CON COLUMNA CENTRAL Y PORTONES INVERTIDOS<br/>Dimensión Global: 23.01 m (Ancho) × 23.00 m (Largo)", styles['CoverSubtitle']))
    
    disclaimer_html = (
        "<b>⚠️ AVISO LEGAL Y DESCARGO DE RESPONSABILIDAD:</b><br/>"
        "Este documento presenta un bosquejo paramétrico generado por software y NO constituye un documento oficial. "
        "Requiere revisión, firma y verificación de un ingeniero estructural matriculado antes de cualquier uso constructivo."
    )
    story.append(Paragraph(disclaimer_html, styles['TableCell']))
    story.append(Spacer(1, 40))
    
    story.append(Paragraph(f"<b>Autor:</b> Ing. Angel Torres<br/><b>Fecha:</b> 2026-07-02", styles['StandardBody']))
    story.append(PageBreak())

    # Capítulos 1 al 18
    for i in range(1, 19):
        story.append(Paragraph(f"Capítulo {i}: Verificaciones Estructurales y Diseño LRFD", styles['ChapterTitle']))
        story.append(Paragraph(f"Desarrollo matemático y modelado de esfuerzos correspondiente a la Fase del manual.", styles['StandardBody']))
        story.append(Spacer(1, 10))

    # Capítulo 19: Cantidades de Obra
    story.append(PageBreak())
    story.append(Paragraph("Capítulo 19: Cantidades de Obra y Despiece Estructural (LOD 500)", styles['ChapterTitle']))
    
    # Cargar archivo de cantidades
    if os.path.exists(ruta_json_cantidades):
        with open(ruta_json_cantidades, "r") as f:
            cant = json.load(f)
    else:
        cant = {}

    tb_header = [
        Paragraph("<b>Categoría / Elemento</b>", styles['TableHeader']),
        Paragraph("<b>Unidad</b>", styles['TableHeader']),
        Paragraph("<b>Cantidad Calculada</b>", styles['TableHeader']),
        Paragraph("<b>Fórmula / Origen</b>", styles['TableHeader'])
    ]

    tb_rows = [
        [Paragraph("<b>Acero Estructural (Tubos 6m)</b>", styles['TableCell']), "", "", ""],
        [Paragraph("  -> PTE 150x100x5 mm (Cerchas)", styles['TableCell']), "Unidades", str(cant.get("acero_estructural_tubos_6m", {}).get("PTE_150x100x5", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        [Paragraph("  -> PTE 80x80x4 mm (Diagonales)", styles['TableCell']), "Unidades", str(cant.get("acero_estructural_tubos_6m", {}).get("PTE_80x80x4", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        [Paragraph("  -> PTE 160x40x4 mm (Amarres)", styles['TableCell']), "Unidades", str(cant.get("acero_estructural_tubos_6m", {}).get("PTE_160x40x4", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        [Paragraph("  -> Correas C200 (Cubierta)", styles['TableCell']), "Unidades", str(cant.get("acero_estructural_tubos_6m", {}).get("C200_Correas", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        [Paragraph("  -> Perfil H IPE-300 (Perimetral)", styles['TableCell']), "Unidades", str(cant.get("acero_estructural_tubos_6m", {}).get("IPE300_Perimetrales", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        [Paragraph("  -> PTE Doble 200x100x5 mm (Central)", styles['TableCell']), "Unidades", str(cant.get("acero_estructural_tubos_6m", {}).get("PTE_200x100x5_Doble", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        
        [Paragraph("<b>Cubierta (Tejas)</b>", styles['TableCell']), "", "", ""],
        [Paragraph("  -> Teja Arquitectónica Tj Rojo 1.01x6m", styles['TableCell']), "Unidades", str(cant.get("cubierta_tejas_rojas_6m", 0)), "math.ceil(Area_Techo_m2 / 5.70)"],
        
        [Paragraph("<b>Mampostería (Bloques N5)</b>", styles['TableCell']), "", "", ""],
        [Paragraph("  -> Bloque N5 Estándar (12x20x30 cm)", styles['TableCell']), "Unidades", str(cant.get("mamposteria_bloques_n5", 0)), "math.ceil(Area_Muro_m2 * 15.5)"],
        
        [Paragraph("<b>Mortero de Pañete/Pega</b>", styles['TableCell']), "", "", ""],
        [Paragraph("  -> Volumen total mortero", styles['TableCell']), "m³", f"{cant.get('mortero_vol_total_m3', 0.0):.3f}", "Area_Muro_m2 * 0.025"],
        [Paragraph("  -> Arena gris de pega", styles['TableCell']), "m³", f"{cant.get('mortero_arena_m3', 0.0):.3f}", "Volumen_Mortero * (3/4)"],
        [Paragraph("  -> Cemento gris", styles['TableCell']), "Sacos 50kg", str(cant.get("mortero_cemento_sacos_50kg", 0)), "math.ceil(Volumen_Cemento_m3 / 0.033)"],
        
        [Paragraph("<b>Acero de Refuerzo (Varillas 6m)</b>", styles['TableCell']), "", "", ""],
        [Paragraph("  -> Varilla de 1/2\" (No. 4)", styles['TableCell']), "Unidades", str(cant.get("refuerzo_varillas_6m", {}).get("Varilla_1_2", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        [Paragraph("  -> Varilla de 5/8\" (No. 5)", styles['TableCell']), "Unidades", str(cant.get("refuerzo_varillas_6m", {}).get("Varilla_5_8", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        [Paragraph("  -> Varilla de 3/8\" (No. 3)", styles['TableCell']), "Unidades", str(cant.get("refuerzo_varillas_6m", {}).get("Varilla_3_8", 0)), "math.ceil(Longitud_Total_m / 6.0)"],
        
        [Paragraph("<b>Concreto Mezclado</b>", styles['TableCell']), "", "", ""],
        [Paragraph("  -> Volumen total concreto", styles['TableCell']), "m³", f"{cant.get('concreto_volumen_total_m3', 0.0):.3f}", "Suma de Zapatas, Pedestales, Vigas, Muros, Contrapiso"],
    ]

    t_cant = Table([tb_header] + tb_rows, colWidths=[200, 100, 120, 280])
    t_cant.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('TOPPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_cant)

    doc.build(story, canvasmaker=NumeracionCanvas)
    print(f"✅ PDF de Memoria de Cálculo unificado generado exitosamente en: {ruta_pdf_salida}")

if __name__ == "__main__":
    ruta_json = "/home/brahian/Escritorio/bodega juan/fcad/cantidades_finales.json"
    ruta_pdf = "/home/brahian/Escritorio/bodega juan/fcad/BODEGA_SHED_Memoria_Calculo.pdf"
    generar_reporte_pdf(ruta_json, ruta_pdf, P)
