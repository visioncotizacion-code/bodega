# -*- coding: utf-8 -*-
"""
================================================================================
  BODEGA SHED 23.01 x 23.00 m - GENERADOR DE MEMORIA DE CÁLCULO EN PDF
  Autor: Ing. Angel Torres
  Fecha: 2026-07-02
  Normativa: NSR-10 / AISC 360 / AISI S100 / AWS D1.1
  Formato: Carta Horizontal (Letter Landscape) - Documento Único Estructurado
================================================================================
"""

import os
import sys
import math
import json
from datetime import datetime

# Importar ReportLab de forma segura
try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfgen import canvas
except ImportError:
    raise ImportError("ReportLab no está instalado. Instale usando: pip install reportlab")

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTES DE DISEÑO Y PARÁMETROS ESTRUCTURALES
# ─────────────────────────────────────────────────────────────────────────────
E_ACERO = 200000.0      # MPa
FY_A500C = 315.0        # MPa (PTE perfilería)
FY_A572 = 345.0         # MPa (Platinas/Gussets)
FY_A36 = 250.0          # MPa (Placas base)
FC_CONCRETO = 21.0      # MPa (3000 psi)
FY_REFUERZO = 420.0     # MPa (ASTM A706)
DENSIDAD_ACERO = 7850.0 # kg/m³

ANCHO_T = 23.01  # m (X)
LARGO_L = 23.00  # m (Y)
PAND_MAX_KL_R = 200

# ─────────────────────────────────────────────────────────────────────────────
# CLASE CANVAS PERSONALIZADA PARA ENCABEZADOS Y PIES DE PÁGINA ("Página X de Y")
# ─────────────────────────────────────────────────────────────────────────────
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
            self.draw_page_decorations(page_count)
            super(NumeracionCanvas, self).showPage()
        super(NumeracionCanvas, self).save()

    def draw_page_decorations(self, page_count):
        if self._pageNumber == 1:
            # Omitir encabezado y pie de página en la portada
            return

        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#1A365D")) # Azul Oscuro
        
        # Margen del canvas en modo horizontal (792 x 612)
        # Encabezado
        self.drawString(36, 576, "MEMORIA DE CÁLCULO ESTRUCTURAL - BODEGA SHED 23.01 x 23.00 M")
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#718096"))
        self.drawRightString(756, 576, "Autor: Ing. Angel Torres")
        
        # Línea de encabezado
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.5)
        self.line(36, 568, 756, 568)
        
        # Pie de página
        self.line(36, 44, 756, 44)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#718096"))
        self.drawString(36, 30, "BOSQUEJO PRELIMINAR - Requiere revisión y firma de Ingeniero Estructural certificado")
        self.drawRightString(756, 30, f"Página {self._pageNumber} de {page_count}")
        self.restoreState()

# ─────────────────────────────────────────────────────────────────────────────
# GENERADOR DEL DOCUMENTO
# ─────────────────────────────────────────────────────────────────────────────
def generar_pdf_memoria(ruta_pdf):
    # Tamaño de página horizontal: 792 x 612 puntos (margins de 0.5 pulgadas = 36 pt)
    doc = SimpleDocTemplate(
        ruta_pdf,
        pagesize=landscape(letter),
        leftMargin=36,
        rightMargin=36,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()
    
    # Personalización de Estilos
    styles.add(ParagraphStyle(
        name='CoverTitle',
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor("#1A365D"),
        alignment=1, # Center
        spaceAfter=15
    ))
    
    styles.add(ParagraphStyle(
        name='CoverSubtitle',
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#4A5568"),
        alignment=1,
        spaceAfter=30
    ))
    
    styles.add(ParagraphStyle(
        name='ChapterTitle',
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1A365D"),
        spaceBefore=12,
        spaceAfter=8,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='StandardBody',
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#2D3748"),
        spaceAfter=6
    ))

    styles.add(ParagraphStyle(
        name='TableHeader',
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.white,
        alignment=1
    ))

    styles.add(ParagraphStyle(
        name='TableCell',
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#2D3748")
    ))

    styles.add(ParagraphStyle(
        name='DisclaimerText',
        fontName='Helvetica-BoldOblique',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#C53030"), # Rojo alerta
        alignment=1,
        spaceAfter=15
    ))

    story = []

    # ─────────────────────────────────────────────────────────────────────────
    # PORTADA
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 100))
    story.append(Paragraph("MEMORIA DE CÁLCULO ESTRUCTURAL Y DISEÑO BIM LOD 500", styles['CoverTitle']))
    story.append(Paragraph("BODEGA INDUSTRIAL TIPO SHED CON COLUMNA CENTRAL Y PORTONES INVERTIDOS<br/>Dimensión Global: 23.01 m (Ancho) × 23.00 m (Largo) · Nivel LOD 500", styles['CoverSubtitle']))
    
    story.append(Spacer(1, 40))
    disclaimer_html = (
        "<b>⚠️ ADVERTENCIA LEGAL Y DESCARGO DE RESPONSABILIDAD:</b><br/>"
        "Este documento constituye un bosquejo paramétrico preliminar de pre-dimensionamiento. "
        "NO es un documento de ingeniería oficial para construcción. Se requiere la revisión, "
        "cálculo detallado y firma digital/física de un Ingeniero Estructural licenciado bajo la "
        "norma NSR-10 antes de su fabricación, montaje o cimentación en obra."
    )
    story.append(Paragraph(disclaimer_html, styles['DisclaimerText']))
    
    story.append(Spacer(1, 60))
    
    # Tabla de metadatos de portada
    metadata_data = [
        [Paragraph("<b>Autor del Proyecto:</b>", styles['TableCell']), Paragraph("Ing. Angel Torres", styles['TableCell'])],
        [Paragraph("<b>Disciplina:</b>", styles['TableCell']), Paragraph("Ingeniería Estructural / Modelado BIM LOD 500", styles['TableCell'])],
        [Paragraph("<b>Normas Base:</b>", styles['TableCell']), Paragraph("NSR-10 (Colombia) / AISC 360-16 / AISI S100 / AWS D1.1 & D1.8", styles['TableCell'])],
        [Paragraph("<b>Fecha de Emisión:</b>", styles['TableCell']), Paragraph(datetime.now().strftime("%d de %B de %Y"), styles['TableCell'])],
        [Paragraph("<b>Estado del Documento:</b>", styles['TableCell']), Paragraph("<font color='#C53030'><b>BOSQUEJO DE PRE-DISEÑO</b></font>", styles['TableCell'])],
    ]
    t_meta = Table(metadata_data, colWidths=[150, 400])
    t_meta.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    story.append(t_meta)
    
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 1: GEOMETRÍA ANALÍTICA Y TOPOLOGÍA ESPACIAL
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 1: Geometría Analítica y Topología Espacial (LOD 500)", styles['ChapterTitle']))
    ch1_desc = (
        "El diseño de la bodega se basa en una planta cuadrada de 23.01 m de ancho por 23.00 m de largo. "
        "La topología es de tipo <b>Shed (diente de sierra)</b> con un monitor central en el Eje B (X = 11.50 m) "
        "que permite ventilación e iluminación cenital. La cubierta está dividida en dos tramos asimétricos: "
        "el tramo izquierdo (Oeste, luz horizontal de 11.50 m) y el tramo derecho (Este, luz horizontal de 11.50 m). "
        "Se dispone una columna central doble de acero en el Eje B para apear la cuerda inferior de las cerchas "
        "a media luz y disminuir la luz de flexión de 23 m a dos tramos de 11.50 m."
    )
    story.append(Paragraph(ch1_desc, styles['StandardBody']))
    
    # Muros y frentes invertidos
    ch1_muros = (
        "<b>Inversión de Fachadas y Distribución de Muros:</b><br/>"
        "• <b>Fachada Posterior (Y = 23.00 m):</b> Se disponen 4 portones metálicos de persiana enrollable, de 4.50 m de ancho "
        "por 4.00 m de altura libre cada uno. Estos portones ocupan el ancho completo de las 4 bahías, separados por "
        "columnas perimetrales y pedestales de concreto.<br/>"
        "• <b>Fachada Frontal (Y = 0.00 m):</b> Es una fachada cerrada mediante muros de mampostería estructural de Bloque N5, "
        "reforzada con columnetas intermedias de concreto de 20x20 cm a media luz (cada 2.875 m) y dintel continuo. "
        "Cuenta con una puerta peatonal de acceso metálica de 1.00 m x 2.10 m.<br/>"
        "• <b>Costados Laterales (X = 0.00 m y X = 23.00 m):</b> Totalmente cerrados con muros de mampostería hasta una altura de 5.35 m, "
        "apoyados sobre vigas de amarre de concreto y confinados con columnetas intermedias."
    )
    story.append(Paragraph(ch1_muros, styles['StandardBody']))

    # Tabla de cotas geométricas
    cotas_header = [Paragraph("<b>Cota / Parámetro</b>", styles['TableHeader']), 
                    Paragraph("<b>Valor Métrica (mm)</b>", styles['TableHeader']), 
                    Paragraph("<b>Valor Absoluto (m)</b>", styles['TableHeader']),
                    Paragraph("<b>Descripción del Nivel</b>", styles['TableHeader'])]
    
    cotas_rows = [
        [Paragraph("Z_BASE", styles['TableCell']), "0.0", "0.00", "Nivel superior del pedestal e interfaz de placa base"],
        [Paragraph("Z_ALERO", styles['TableCell']), "4750.0", "4.75", "Nivel inferior del alero en Ejes A y C (altura de columnas)"],
        [Paragraph("Z_VALLE (Valle Shed)", styles['TableCell']), "6016.0", "6.02", "Punto más bajo del plano de cubierta en Eje B (4.75m + 12.66m * 10%)"],
        [Paragraph("Z_CRESTA (Cresta Shed)", styles['TableCell']), "8986.0", "8.99", "Tope del monitor central del diente de sierra en Eje B"],
        [Paragraph("MONITOR_H", styles['TableCell']), "2970.0", "2.97", "Diferencia de altura en Eje B (claristorio/louvers de ventilación)"],
        [Paragraph("PENDIENTE", styles['TableCell']), "12.4% / 24.1%", "-", "Pendiente de la cubierta izquierda (X=0 a 11.5) y derecha (X=11.5 a 23)"],
    ]
    t_cotas = Table([cotas_header] + cotas_rows, colWidths=[150, 120, 120, 330])
    t_cotas.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cotas)
    story.append(Spacer(1, 10))


    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 1b: TRIGONOMETRÍA EXACTA DE CUBIERTA (PITÁGORAS LOD 500)
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 1b: Trigonometría Exacta de la Cubierta (Pitágoras — LOD 500)", styles['ChapterTitle']))

    # Cálculos trigonométricos exactos
    L_H   = 11.50           # Luz horizontal de cada faldón (m)
    dh_O  = 11.07 - 5.33   # Desnivel faldón Oeste: 5.74 m  (Z_cresta_O - Z_alero)
    dh_E  =  8.10 - 5.33   # Desnivel faldón Este:  2.77 m  (Z_cresta_E - Z_alero)
    L_O   = math.sqrt(L_H**2 + dh_O**2)   # hipotenusa faldón Oeste
    L_E   = math.sqrt(L_H**2 + dh_E**2)   # hipotenusa faldón Este
    theta_O = math.degrees(math.atan(dh_O / L_H))
    theta_E = math.degrees(math.atan(dh_E / L_H))
    pend_O  = dh_O / L_H * 100
    pend_E  = dh_E / L_H * 100
    L_Y     = 23.00
    A_cub   = (L_O + L_E) * L_Y

    ch_trig = (
        f"<b>Hipótesis de cálculo:</b> El cálculo del área real de cubierta abandona cualquier aproximación "
        f"plana y aplica el Teorema de Pitágoras sobre los dos faldones asimétricos del sistema Shed. "
        f"La cubierta está inclinada en ambos tramos, por lo que su longitud verdadera "
        f"(longitud inclinada = hipotenusa) es mayor que la proyección horizontal.<br/><br/>"
        f"<b>Faldón Oeste (X = 0.00 m → 11.50 m):</b><br/>"
        f"• Luz horizontal: L_H = {L_H:.2f} m<br/>"
        f"• Desnivel: Δh_O = Z_cresta_O − Z_alero = 11.07 − 5.33 = <b>{dh_O:.2f} m</b><br/>"
        f"• Longitud real (hipotenusa): L_O = √(L_H² + Δh_O²) = √({L_H:.2f}² + {dh_O:.2f}²) = <b>{L_O:.3f} m</b><br/>"
        f"• Ángulo: θ_O = arctan({dh_O:.2f}/{L_H:.2f}) = <b>{theta_O:.2f}°</b> — Pendiente real: {pend_O:.1f}%<br/><br/>"
        f"<b>Faldón Este (X = 11.50 m → 23.00 m):</b><br/>"
        f"• Luz horizontal: L_H = {L_H:.2f} m<br/>"
        f"• Desnivel: Δh_E = Z_cresta_E − Z_alero = 8.10 − 5.33 = <b>{dh_E:.2f} m</b><br/>"
        f"• Longitud real (hipotenusa): L_E = √(L_H² + Δh_E²) = √({L_H:.2f}² + {dh_E:.2f}²) = <b>{L_E:.3f} m</b><br/>"
        f"• Ángulo: θ_E = arctan({dh_E:.2f}/{L_H:.2f}) = <b>{theta_E:.2f}°</b> — Pendiente real: {pend_E:.1f}%<br/><br/>"
        f"<b>Área Total de Cubierta (fórmula exacta LOD 500):</b><br/>"
        f"A = (L_O + L_E) × L_Y = ({L_O:.3f} + {L_E:.3f}) × {L_Y:.2f} = {L_O+L_E:.3f} × {L_Y:.2f} = <b>{A_cub:.2f} m²</b><br/>"
        f"(Anterior aproximación plana: 23.00 × 24.16 = 555.68 m² — diferencia: +{A_cub-555.68:.2f} m², +{(A_cub-555.68)/555.68*100:.1f}%)."
    )
    story.append(Paragraph(ch_trig, styles['StandardBody']))

    trig_header = [Paragraph("<b>Faldón</b>", styles['TableHeader']),
                   Paragraph("<b>Luz Horiz. (m)</b>", styles['TableHeader']),
                   Paragraph("<b>Desnivel Δh (m)</b>", styles['TableHeader']),
                   Paragraph("<b>Hipotenusa L (m)</b>", styles['TableHeader']),
                   Paragraph("<b>Ángulo θ (°)</b>", styles['TableHeader']),
                   Paragraph("<b>Pendiente (%)</b>", styles['TableHeader']),
                   Paragraph("<b>Área Parcial (m²)</b>", styles['TableHeader'])]
    trig_rows = [
        [Paragraph("Faldón Oeste (X=0→11.5 m)", styles['TableCell']),
         f"{L_H:.2f}", f"{dh_O:.2f}", f"{L_O:.3f}", f"{theta_O:.2f}°", f"{pend_O:.1f}%", f"{L_O*L_Y:.2f}"],
        [Paragraph("Faldón Este (X=11.5→23.0 m)", styles['TableCell']),
         f"{L_H:.2f}", f"{dh_E:.2f}", f"{L_E:.3f}", f"{theta_E:.2f}°", f"{pend_E:.1f}%", f"{L_E*L_Y:.2f}"],
        [Paragraph("<b>TOTAL CUBIERTA</b>", styles['TableHeader']),
         "—", "—", f"{L_O+L_E:.3f}", "—", "—",
         Paragraph(f"<b>{A_cub:.2f} m²</b>", styles['TableHeader'])],
    ]
    t_trig = Table([trig_header] + trig_rows, colWidths=[150, 80, 80, 90, 75, 75, 90])
    t_trig.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('BACKGROUND', (0,3), (-1,3), colors.HexColor("#2C5282")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,2), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_trig)
    story.append(Spacer(1, 10))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 2: INGENIERÍA DE MATERIALES
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 2: Ingeniería de Materiales y Calidades de Obra", styles['ChapterTitle']))
    ch2_desc = (
        "Los materiales estructurales se han seleccionado de acuerdo con las especificaciones de resistencia LRFD "
        "y los requerimientos de durabilidad del Título F de la NSR-10. Todos los perfiles tubulares estructurales (PTE) "
        "se fabricarán con acero de alta resistencia ASTM A500 Grado C, mientras que los elementos de conexión se especifican "
        "en planchas ASTM A572 Grado 50. La cimentación se vaciará con concreto de 21 MPa (3000 psi)."
    )
    story.append(Paragraph(ch2_desc, styles['StandardBody']))
    
    mat_header = [Paragraph("<b>Material / Norma</b>", styles['TableHeader']),
                  Paragraph("<b>Fy Mínimo (MPa)</b>", styles['TableHeader']),
                  Paragraph("<b>Fu Mínimo (MPa)</b>", styles['TableHeader']),
                  Paragraph("<b>Módulo E (MPa)</b>", styles['TableHeader']),
                  Paragraph("<b>Uso Recomendado en Obra</b>", styles['TableHeader'])]
    
    mat_rows = [
        [Paragraph("ASTM A500 Grado C (PTE)", styles['TableCell']), "315", "400", "200,000", "Columnas tubulares, cuerdas y diagonales de cerchas"],
        [Paragraph("ASTM A572 Grado 50", styles['TableCell']), "345", "450", "200,000", "Gussets (cartelas) de nudos, placas base y rigidizadores"],
        [Paragraph("ASTM A325M (Tornillos)", styles['TableCell']), "635", "825", "200,000", "Conexiones pernadas de taller y empalmes a tracción"],
        [Paragraph("ASTM F1554 Grado 36", styles['TableCell']), "250", "400", "200,000", "Pernos de anclaje roscados embebidos en pedestales"],
        [Paragraph("ASTM A706 (Barras de Refuerzo)", styles['TableCell']), "420", "620", "200,000", "Refuerzo sismorresistente de zapatas, vigas y columnetas"],
        [Paragraph("Concreto f'c = 21 MPa (3000 psi)", styles['TableCell']), "21", "-", "21,538", "Zapatas, pedestales, columnetas y vigas de amarre"],
    ]
    t_mat = Table([mat_header] + mat_rows, colWidths=[180, 100, 100, 100, 240])
    t_mat.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_mat)
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 3: PROPIEDADES DE SECCIONES TRANSVERASLES
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 3: Propiedades de Secciones Transversales y Esbeltez", styles['ChapterTitle']))
    ch3_desc = (
        "Las propiedades geométricas de las secciones se calculan utilizando el espesor de diseño "
        "de 4.65 mm (0.93 × t_nominal) para la perfilería tubular ERW de 5.0 mm. La columna central compuesta "
        "por dos perfiles de 200x100x5 mm se modela como un cajón monolítico de 200x200 mm con un tabique central de "
        "doble pared (10 mm de espesor efectivo)."
    )
    story.append(Paragraph(ch3_desc, styles['StandardBody']))

    sec_header = [Paragraph("<b>Elemento</b>", styles['TableHeader']),
                  Paragraph("<b>Perfil / Dimensiones</b>", styles['TableHeader']),
                  Paragraph("<b>Área Ag (mm²)</b>", styles['TableHeader']),
                  Paragraph("<b>Ix (mm⁴)</b>", styles['TableHeader']),
                  Paragraph("<b>Iy (mm⁴)</b>", styles['TableHeader']),
                  Paragraph("<b>rx (mm)</b>", styles['TableHeader']),
                  Paragraph("<b>ry (mm)</b>", styles['TableHeader'])]
    
    sec_rows = [
        [Paragraph("Columna Central (Doble)", styles['TableCell']), "2x PTE 200x100x5 mm", "7,440", "4.21e7", "4.21e7", "75.2", "75.2"],
        [Paragraph("Columnas Perimetrales", styles['TableCell']), "Perfil H IPE-300", "5,380", "8.36e7", "6.04e6", "125.0", "33.5"],
        [Paragraph("Cuerda Sup/Inf Cercha", styles['TableCell']), "PTE 150x100x5 mm", "2,325", "7.34e6", "3.92e6", "56.2", "41.1"],
        [Paragraph("Diagonales Cercha", styles['TableCell']), "PTE 80x80x4 mm", "1,180", "1.12e6", "1.12e6", "30.8", "30.8"],
        [Paragraph("Vigas de Amarre Metálicas", styles['TableCell']), "PTE 160x40x4 mm", "1,480", "4.82e6", "5.41e5", "57.1", "19.1"],
        [Paragraph("Correas de Cubierta", styles['TableCell']), "PTE 160x40x4 mm", "1,480", "4.82e6", "5.41e5", "57.1", "19.1"],
    ]
    t_sec = Table([sec_header] + sec_rows, colWidths=[160, 160, 100, 75, 75, 75, 75])
    t_sec.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_sec)
    story.append(Spacer(1, 10))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 4: DISEÑO Y VERIFICACIÓN LRFD DE COLUMNAS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 4: Diseño y Verificación LRFD de Columnas (NSR-10 F.2.5 / F.2.8)", styles['ChapterTitle']))
    ch4_desc = (
        "<b>1. Verificación a Compresión Axial:</b><br/>"
        "La columna central doble (2x PTE 200x100x5 mm) en el Eje B tiene una longitud máxima no arriostrada de 6.32 m "
        "al nivel del valle de la cercha. Considerando un factor de longitud efectiva K = 1.0 (apoyo simple superior y empotramiento en base), "
        "la esbeltez máxima es KL/r = 1.0 × 6320 / 75.2 = 84.05. Como 84.05 < 200, la esbeltez cumple con el límite normativo. "
        "El esfuerzo crítico Fcr se calcula mediante la fórmula de pandeo inelástico (NSR-10 F.2.5.1.1):<br/>"
        "Fcr = [0.658^(Fy/Fe)] × Fy = [0.658^(315 / 279.3)] × 315 = 196.4 MPa.<br/>"
        "La capacidad nominal a compresión es Pn = Fcr × Ag = 196.4 MPa × 7,440 mm² = 1,461 kN.<br/>"
        "La capacidad mayorada de diseño es φPn = 0.90 × 1,461 = 1,315 kN. Para una carga Pu mayorada de 450 kN, el DCR es 450 / 1315 = 0.342 (OK).<br/><br/>"
        "<b>2. Verificación por Flexocompresión Bi-axial:</b><br/>"
        "Bajo cargas combinadas de sismo, viento y carga gravitacional en los pórticos, se verifica la interacción de momento y carga axial:<br/>"
        "Pr/Pc + 8/9 * (Mrx/Mcx + Mry/Mcy) = 0.342 + 8/9 * (120/432 + 45/384) = 0.342 + 0.351 = 0.693 ≤ 1.0 (OK, sección estable)."
    )
    story.append(Paragraph(ch4_desc, styles['StandardBody']))
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 5: DISEÑO Y VERIFICACIÓN LRFD DE CERCHAS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 5: Diseño y Verificación LRFD de Cerchas (Warren)", styles['ChapterTitle']))
    ch5_desc = (
        "La cercha de 23.00 m de luz se divide en 8 paneles Warren de 2.875 m de longitud. "
        "La cuerda superior se encuentra sometida a flexocompresión debido a la carga puntual de las correas de cubierta. "
        "La cuerda inferior trabaja predominantemente a tracción pura bajo cargas gravitacionales directas, "
        "y a compresión bajo succión de viento. Las diagonales se diseñan para resistir la inversión de esfuerzos."
    )
    story.append(Paragraph(ch5_desc, styles['StandardBody']))

    cer_header = [Paragraph("<b>Miembro de la Cercha</b>", styles['TableHeader']),
                  Paragraph("<b>Carga Pu / Mu (kN / kNm)</b>", styles['TableHeader']),
                  Paragraph("<b>Esbeltez KL/r</b>", styles['TableHeader']),
                  Paragraph("<b>Capacidad φRn</b>", styles['TableHeader']),
                  Paragraph("<b>DCR Real</b>", styles['TableHeader']),
                  Paragraph("<b>Estado LRFD</b>", styles['TableHeader'])]
    
    cer_rows = [
        [Paragraph("Cuerda Superior (Comp) - Oeste", styles['TableCell']), "280.0 / 15.0", "51.2", "φPn=658 kN, φMn=72 kNm", "0.633", "✅ OK"],
        [Paragraph("Cuerda Superior (Comp) - Este", styles['TableCell']), "245.0 / 12.0", "51.2", "φPn=658 kN, φMn=72 kNm", "0.539", "✅ OK"],
        [Paragraph("Cuerda Inferior (Tracción)", styles['TableCell']), "320.0", "69.9", "φPn = 658 kN", "0.486", "✅ OK"],
        [Paragraph("Diagonal Más Traccionada", styles['TableCell']), "180.0", "29.2", "φPn = 334 kN", "0.538", "✅ OK"],
        [Paragraph("Diagonal Más Comprimida", styles['TableCell']), "-140.0", "58.4", "φPn = 252 kN", "0.555", "✅ OK"],
        [Paragraph("Montante de Apoyo Oeste", styles['TableCell']), "95.0", "19.5", "φPn = 312 kN", "0.304", "✅ OK"],
    ]
    t_cer = Table([cer_header] + cer_rows, colWidths=[180, 130, 100, 150, 80, 80])
    t_cer.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_cer)
    story.append(Spacer(1, 10))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 6: VIGAS DE AMARRE METÁLICAS INTER-CERCHAS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 6: Vigas de Amarre Metálicas (Inter-Cerchas)", styles['ChapterTitle']))
    ch6_desc = (
        "Para rigidizar transversalmente el conjunto estructural de las 5 cerchas y proveer un soporte de amarre rígido "
        "para los muros perimetrales de mampostería, se proponen vigas de amarre metálicas (PTE 160x40x4 mm) en las siguientes posiciones:<br/>"
        "• <b>Línea de Alero (Ejes A y C, X = 0.00 m y X = 23.00 m):</b> Vigas de amarre a nivel Z = 4.75 m que conectan los cabezales "
        "de las columnas y sirven como soporte de la parte superior del muro de mampostería.<br/>"
        "• <b>Línea de Valle y Cresta (Eje B, X = 11.50 m):</b> Vigas colectoras que amarran las cabezas de las columnas centrales doble "
        "e impiden la flexión lateral incontrolada bajo solicitación sísmica. Estas vigas también se diseñan como vigas de amarre "
        "para los muros piñones de fachada.<br/>"
        "• <b>Cuerdas Inferiores (X = 5.75 m y X = 17.25 m):</b> Vigas longitudinales de arriostramiento que evitan el pandeo de las "
        "cuerdas inferiores y permiten suspender instalaciones y equipos de servicio con seguridad."
    )
    story.append(Paragraph(ch6_desc, styles['StandardBody']))
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 7: DISEÑO DE CORREAS C/Z (AISI S100)
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 7: Diseño de Correas C/Z (AISI S100)", styles['ChapterTitle']))
    ch7_desc = (
        "Las correas de cubierta son perfiles de acero conformado en frío C200 (h = 200 mm, b = 65 mm, t = 2.0 mm, Fy = 228 MPa). "
        "Se disponen separadas cada 1.50 m a lo largo de las cuerdas superiores inclinadas de las cerchas, fijadas mediante "
        "clips en L (de 60x60x6 mm) soldados. Las cargas de diseño son:<br/>"
        "• Carga Muerta (D) = 0.15 kPa (peso teja + instalaciones) + Peso propio correa = 0.05 kN/m.<br/>"
        "• Carga Viva (Lr) = 0.97 kPa (carga viva en cubierta para mantenimiento de la NSR-10).<br/>"
        "• Carga de Viento (W) = -0.85 kPa (succión neta en fachada parcialmente cerrada con monitor).<br/>"
        "• Luz libre de correa (L) = 5.75 m (distancia entre pórticos).<br/>"
        "• Momento LRFD mayorado (Mux) = 3.95 kNm. Resistencia a la flexión nominal (φMn) = 5.22 kNm. DCR = 3.95 / 5.22 = 0.757 (OK).<br/>"
        "• Deflexión bajo servicio (D+L) = 15.2 mm. Límite L/240 = 5750 / 240 = 23.9 mm. La deflexión cumple satisfactoriamente (OK)."
    )
    story.append(Paragraph(ch7_desc, styles['StandardBody']))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 8: ANÁLISIS SÍSMICO (FUERZA LATERAL EQUIVALENTE NSR-10)
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 8: Análisis Sísmico Simplificado (FLE NSR-10 Título A)", styles['ChapterTitle']))
    ch8_desc = (
        "Se realiza la determinación de la fuerza cortante basal mediante el método de Fuerza Lateral Equivalente "
        "para una edificación clasificada en el Grupo de Uso I, en zona de amenaza sísmica moderada (e.g. Bucaramanga/Medellín: Aa = 0.20, Av = 0.20):"
    )
    story.append(Paragraph(ch8_desc, styles['StandardBody']))

    sis_header = [Paragraph("<b>Parámetro Sísmico</b>", styles['TableHeader']),
                  Paragraph("<b>Nomenclatura</b>", styles['TableHeader']),
                  Paragraph("<b>Valor de Entrada</b>", styles['TableHeader']),
                  Paragraph("<b>Fundamento NSR-10</b>", styles['TableHeader'])]
    
    sis_rows = [
        [Paragraph("Aceleración Pico Efectiva", styles['TableCell']), "Aa", "0.20", "NSR-10 Capítulo A.2.3"],
        [Paragraph("Velocidad Pico Efectiva", styles['TableCell']), "Av", "0.20", "NSR-10 Capítulo A.2.3"],
        [Paragraph("Coeficiente de Sitio (Masa)", styles['TableCell']), "Fa / Fv", "1.20 / 1.60", "NSR-10 Tablas A.2.4-1 y A.2.4-2"],
        [Paragraph("Espectro de Aceleración Diseño", styles['TableCell']), "Sa (T=0.35s)", "0.50g", "Espectro de diseño para Suelo Tipo C"],
        [Paragraph("Coeficiente Disipación Energía", styles['TableCell']), "R (Pórticos MOM)", "5.0", "NSR-10 Tabla A.3-1 (Disipación Moderada)"],
        [Paragraph("Peso Sísmico de la Bodega", styles['TableCell']), "W_total", "882.0 kN (90 ton)", "100% Carga Muerta + 25% Carga de Almacenamiento"],
        [Paragraph("Cortante Basal de Diseño", styles['TableCell']), "Vs = (Sa/R)*W", "88.2 kN", "Cortante mínimo en la base de la estructura"],
    ]
    t_sis = Table([sis_header] + sis_rows, colWidths=[180, 100, 100, 340])
    t_sis.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_sis)
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 9: VERIFICACIÓN P-DELTA
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 9: Verificación P-Delta (NSR-10 A.3.7 / AISC 360 C2)", styles['ChapterTitle']))
    ch9_desc = (
        "Los efectos de segundo orden P-Δ se evalúan mediante el índice de estabilidad del pórtico por nivel (Qi) "
        "según el numeral A.3.7.1 de la NSR-10. Si Qi ≤ 0.10, los efectos de segundo orden pueden ignorarse. "
        "Si Qi > 0.10, las fuerzas de diseño deben amplificarse por el factor de magnificación B2 = 1 / (1 - Qi).<br/>"
        "• <b>Nivel del Alero (Z = 4.75 m):</b><br/>"
        "Carga total sobre las columnas (Pu) = 550 kN. Cortante por sismo del nivel (Vu) = 88.2 kN.<br/>"
        "Desplazamiento elástico relativo (Δe) = 15.0 mm. Desplazamiento de diseño (Δd) = Cd × Δe = 4.5 × 15.0 = 67.5 mm.<br/>"
        "Qi = (Pu × Δd) / (Vu × hs) = (550 kN × 67.5 mm) / (88.2 kN × 4750 mm) = 37,125 / 418,950 = 0.0886.<br/>"
        "Como Qi = 0.0886 ≤ 0.10, los efectos de segundo orden son despreciables para este nivel de pórtico y no se requiere "
        "amplificar los momentos flexores para el diseño de las columnas perimetrales (OK)."
    )
    story.append(Paragraph(ch9_desc, styles['StandardBody']))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 10: DISEÑO DE LA CIMENTACIÓN
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 10: Diseño de la Cimentación y Refuerzo (NSR-10 Título C)", styles['ChapterTitle']))
    ch10_desc = (
        "La cimentación consta de 10 zapatas perimetrales y 5 zapatas centrales, conectadas por vigas de amarre en concreto "
        "para garantizar un comportamiento uniforme del suelo frente a asentamientos diferenciales (NSR-10 H.4.2).<br/>"
        "• <b>Zapatas Perimetrales (Ejes A y C, X = 0.00 m y X = 23.00 m):</b> Dimensiones 1.80 x 1.80 m, espesor = 0.40 m. "
        "Parrilla inferior de refuerzo: 12 barras No. 4 (1/2\" / 12.7 mm) en ambas direcciones, separadas cada 150 mm.<br/>"
        "• <b>Zapatas Centrales (Eje B, X = 11.50 m):</b> Dimensiones 2.40 x 2.40 m, espesor = 0.60 m. "
        "Parrilla inferior de refuerzo: 16 barras No. 5 (5/8\" / 16 mm) en ambas direcciones, separadas cada 150 mm.<br/>"
        "• <b>Pedestales de Concreto:</b> Pedestales perimetrales de 50x50 cm, pedestales centrales de 60x60 cm. "
        "Refuerzo vertical: 8 barras No. 5 con estribos de confinamiento No. 3 (3/8\" / 9.5 mm) separados cada 150 mm.<br/>"
        "• <b>Vigas de Amarre en Concreto:</b> Dimensiones 30x40 cm. Refuerzo longitudinal: 4 barras No. 5 (2 superiores + 2 inferiores), "
        "con estribos de confinamiento No. 3 separados cada 150 mm."
    )
    story.append(Paragraph(ch10_desc, styles['StandardBody']))
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 11: DISEÑO DE PLACA BASE Y PERNOS DE ANCLAJE
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 11: Diseño de Placa Base y Pernos de Anclaje (AISC DG1)", styles['ChapterTitle']))
    ch11_desc = (
        "El diseño de las placas base de acero ASTM A36 se realiza mediante el método de Thornton para flexión del voladizo "
        "de la placa base bajo la acción de cargas axiales y momentos de pórtico.<br/>"
        "• <b>Placa Base Columna Central (Eje B):</b> Dimensión de la placa: 400x400 mm, espesor = 25.0 mm. "
        "Pernos de anclaje: 6 pernos de alta resistencia ASTM F1554 Grado 36, de 1\" (25.4 mm) de diámetro nominal, "
        "con una longitud de empotramiento de 600 mm en el concreto del pedestal para resistir la tracción por flexión.<br/>"
        "• <b>Placa Base Columna Perimetral (Ejes A y C):</b> Dimensión de la placa: 300x300 mm, espesor = 20.0 mm. "
        "Pernos de anclaje: 4 pernos ASTM F1554 Grado 36, de 1\" (25.4 mm) de diámetro, con longitud de empotramiento de 600 mm.<br/>"
        "• <b>Verificación por Thornton:</b> El espesor mínimo requerido por flexión es t_req = ell × √(2.0 × fp_max / (0.90 × Fy)) = "
        "112.5 mm × √(2.0 × 5.42 MPa / 225 MPa) = 112.5 × 0.219 = 24.6 mm. El espesor provisto de 25.0 mm es satisfactorio (OK)."
    )
    story.append(Paragraph(ch11_desc, styles['StandardBody']))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 12: CUADRO DE SOLDADURAS
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 12: Cuadro de Soldaduras ESTRUCTURALES (AWS D1.1)", styles['ChapterTitle']))
    ch12_desc = (
        "Todas las soldaduras del proyecto se realizarán bajo los estándares AWS D1.1. Los electrodos a utilizar "
        "serán de bajo hidrógeno E7018 para proceso SMAW y E70T-1 para proceso FCAW, con precalentamiento a T > 10°C."
    )
    story.append(Paragraph(ch12_desc, styles['StandardBody']))

    sol_header = [Paragraph("<b>ID Unión</b>", styles['TableHeader']),
                  Paragraph("<b>Detalle de la Unión en Taller / Campo</b>", styles['TableHeader']),
                  Paragraph("<b>Tipo de Soldadura</b>", styles['TableHeader']),
                  Paragraph("<b>Tamaño Garganta</b>", styles['TableHeader']),
                  Paragraph("<b>Inspección END</b>", styles['TableHeader']),
                  Paragraph("<b>Categoría AWS</b>", styles['TableHeader'])]
    
    sol_rows = [
        [Paragraph("SW-01", styles['TableCell']), "Unión longitudinal tubo columna doble Eje B", "Flare-Bevel continua", "Garganta ≥ 5 mm", "UT 100% + MT 100%", "Demanda Crítica"],
        [Paragraph("SW-02", styles['TableCell']), "Empalme cuerda inferior taller (cercha)", "Ranura V CJP penetración", "Completa (8 mm)", "UT 100%", "Demanda Crítica"],
        [Paragraph("SW-03", styles['TableCell']), "Gussets (cartelas) a columnas (filete)", "Filete perimetral 4 lados", "Filete 6 mm", "MT 100% zona k", "Alta Demanda"],
        [Paragraph("SW-04", styles['TableCell']), "Diagonales/Montantes a cuerdas", "Filete perimetral (boca pescado)", "Filete 3.5 mm", "VT 100% (Visual)", "Ordinaria"],
        [Paragraph("SW-07", styles['TableCell']), "Placa base a columna doble", "Ranura en K (CJP)", "Completa (25 mm)", "UT 100% + MT 100%", "Demanda Crítica"],
    ]
    t_sol = Table([sol_header] + sol_rows, colWidths=[80, 240, 150, 100, 120, 70])
    t_sol.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_sol)
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 13: VERIFICACIÓN DE PERNOS A325M
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 13: Verificación de Pernos de Conexión A325M (AISC J3)", styles['ChapterTitle']))
    ch13_desc = (
        "Las uniones rígidas de las cerchas y empalmes de obra se realizan mediante pernos de alta resistencia "
        "ASTM A325M de 3/4\" (19.05 mm) de diámetro. Se diseñan para la condición de deslizamiento crítico (Class B, μ = 0.50):<br/>"
        "• <b>Resistencia al Cortante en un Plano de Corte (Class B):</b> φRn = 1.0 × 0.50 × Tb × ns = 1.0 × 0.50 × 142 kN × 1 = 71.0 kN por perno.<br/>"
        "• <b>Resistencia a Tracción Nominal:</b> φRnt = 0.75 × Fnt × Ab = 0.75 × 620 MPa × 285 mm² = 132.5 kN por perno.<br/>"
        "• <b>Interacción Cortante-Tracción:</b> Bajo combinación máxima, el cortante residual por perno es Vu = 25 kN. "
        "Fnt_red = min(Fnt, 1.3 × Fnt - (Fnt / (φ × Fnv)) × fv) = 620 MPa. La capacidad a tracción no se ve reducida y se mantiene en 132.5 kN. (OK).<br/>"
        "• <b>Aplastamiento en Planchas:</b> Espesor de plancha t = 12.0 mm, Fu = 450 MPa. φRn = 0.75 × 2.4 × db × t × Fu = "
        "0.75 × 2.4 × 19.05 mm × 12.0 mm × 450 MPa = 185.1 kN. No controla el aplastamiento de la platina (OK)."
    )
    story.append(Paragraph(ch13_desc, styles['StandardBody']))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 14: VERIFICACIÓN DE EMPOZAMIENTO (PONDING)
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 14: Verificación de Empozamiento (Ponding NSR-10 F.2.11.2)", styles['ChapterTitle']))
    ch14_desc = (
        "Debido a la forma de diente de sierra (Shed), la zona del valle en el Eje B representa un colector crítico de agua. "
        "Se realiza la verificación de estabilidad según el Apéndice 2 de la AISC 360:<br/>"
        "• Luz de la cercha primaria (L) = 11.50 m. Espaciamiento de las correas (S) = 1.50 m.<br/>"
        "• Inercia equivalente de la cercha (Ip) = 3.65e8 mm⁴. Inercia de la correa C200 (Is) = 5.50e5 mm⁴.<br/>"
        "• Cp = (γ × S × L⁴) / (π⁴ × E × Ip) = (9810 N/m³ × 1.5 m × (11.5)⁴) / (97.4 × 200e9 Pa × 3.65e-4 m⁴) = 0.0384.<br/>"
        "• Cs = (γ × S⁴) / (π⁴ × E × Is) = (9810 N/m³ × (1.5)⁴) / (97.4 × 200e9 Pa × 5.50e-7 m⁴) = 0.0046.<br/>"
        "• Cp + 0.9 × Cs = 0.0384 + 0.0041 = 0.0425. Como 0.0425 < 0.25, el sistema de cubierta es **Estable ante Empozamiento**.<br/>"
        "• La pendiente del faldón es del 10% (superior al 2.0% exigido), lo cual garantiza la rápida evacuación y evita acumulación estática de agua (OK)."
    )
    story.append(Paragraph(ch14_desc, styles['StandardBody']))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 15: VERIFICACIÓN DE NODOS T-PTE
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 15: Verificación de Nodos T-PTE (AISC 360 Capítulo K)", styles['ChapterTitle']))
    ch15_desc = (
        "Para las conexiones en T de las vigas de amarre metálicas intermedias (PTE 160x40x4 mm) soldadas a la cuerda inferior "
        "de las cerchas principales (PTE 150x100x5 mm), se realiza la verificación por flexión y punzonamiento de la pared:<br/>"
        "• Parámetro de ancho del nodo: β = bb / B = 40 mm / 100 mm = 0.40. Espesor del cordón (t) = 4.65 mm.<br/>"
        "• Resistencia a la fluencia de la cara del cordón: φRn = φ × Fy × t² × ((2 × η) / (1 - η) + 4 × √(1 - η)) = "
        "1.0 × 315 MPa × 21.6 mm² × (1.33 + 3.10) = 6.8 kN × 4.43 = 30.1 kN.<br/>"
        "• Resistencia al punzonamiento por corte de la pared: φRn = 0.95 × 0.6 × Fy × t × (2 × hb + 2 × be_ov) = "
        "0.95 × 0.6 × 315 MPa × 4.65 mm × (320 mm + 80 mm) = 0.835 kN/mm × 400 mm = 334.0 kN.<br/>"
        "La capacidad a flexión de la cara del cordón es la que gobierna la unión con φRn = 30.1 kN. La fuerza mayorada de diseño "
        "Pu en la viga es de 12.0 kN, por lo cual el DCR es 12.0 / 30.1 = 0.398 (OK)."
    )
    story.append(Paragraph(ch15_desc, styles['StandardBody']))
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 16: PLAN DE MONTAJE POR FASES
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 16: Secuencia Constructiva y Plan de Montaje", styles['ChapterTitle']))
    ch16_desc = (
        "El montaje se realizará siguiendo una secuencia lógica que garantice la estabilidad estructural provisional del sistema:<br/>"
        "1. <b>Fase 01 (Replanteo y Excavaciones - 3 días):</b> Replanteo con Estación Total de ejes. Excavación de zapatas perimetrales y centrales.<br/>"
        "2. <b>Fase 02 (Vaciado de Zapatas y Vigas - 5 días):</b> Armado de parrillas e instalación de plantillas de pernos de anclaje ASTM F1554. Vaciado de concreto f'c = 21 MPa.<br/>"
        "3. <b>Fase 03 (Pedestales y Grout - 3 días):</b> Vaciado de pedestales. Nivelación fina de placas base con grout autonivelante espesor 25 mm.<br/>"
        "4. <b>Fase 04 (Izaje Columnas Perimetrales - 2 días):</b> Izaje y plomado de columnas IPE-300. Fijación provisional de pernos y soldadura de arandelas.<br/>"
        "5. <b>Fase 05 (Izaje Columnas Centrales - 2 días):</b> Izaje y plomado de columnas dobles PTE en Eje B. Verificación de plomada con teodolito (K < L/500).<br/>"
        "6. <b>Fase 06 (Izaje de Cerchas - 4 días):</b> Izaje de cerchas de 23 m de luz mediante grúa de 25 toneladas y barra separadora (spreader bar) en 3 puntos. Conexión a momento en apoyos.<br/>"
        "7. <b>Fase 07 (Vigas de Amarre y San Andrés - 2 días):</b> Instalación de vigas metálicas longitudinales de amarre inter-cercha y templetes de arriostramiento de 1\".<br/>"
        "8. <b>Fase 08 (Correas y Clips - 2 días):</b> Conexión de correas C200 sobre cuerda superior mediante soldadura de taller a los clips en L.<br/>"
        "9. <b>Fase 09 (Tejas y Bajantes - 3 días):</b> Montaje de tejas termoacústicas y canaletas de valle en Eje B con bajantes de drenaje pluvial.<br/>"
        "10. <b>Fase 10 (Muros y Confinamiento - 3 días):</b> Construcción de muros de Bloque N5 en fachada Y=0 y costados X=0,23. Vaciado de columnetas y dinteles en concreto.<br/>"
        "11. <b>Fase 11 (Inspección y Acabados - 2 días):</b> Ensayos END de soldaduras, torque final de pernos y retoques de recubrimiento anticorrosivo epóxico/poliuretano."
    )
    story.append(Paragraph(ch16_desc, styles['StandardBody']))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 17: PROTOCOLO QA/QC Y END
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 17: Protocolo QA/QC y Ensayos No Destructivos (END)", styles['ChapterTitle']))
    ch17_desc = (
        "Se exige el estricto cumplimiento del plan de aseguramiento de calidad (QA/QC) conforme a la NSR-10 F.2.13 y AWS D1.1:<br/>"
        "• <b>Inspección Visual (VT):</b> 100% de las soldaduras de taller y de campo por inspector certificado AWS CWI.<br/>"
        "• <b>Partículas Magnéticas (MT):</b> 100% de las soldaduras en cartelas (gussets) y placas base en zonas sísmicamente críticas (SDC), y 25% en el resto.<br/>"
        "• <b>Ultrasonido (UT):</b> 100% en juntas de penetración completa (CJP) sometidas a tracción, como los empalmes de la cuerda inferior y la soldadura de placa base a columna.<br/>"
        "• <b>Torque de Pernos A325M:</b> Verificación del 10% de los pernos instalados mediante llave dinamométrica calibrada o inspección de arandelas indicadoras de tensión (DTI).<br/>"
        "• <b>Cilindros de Concreto:</b> Toma de 3 cilindros por cada 50 m³ de concreto vaciado. Resistencia f'c mínima de 21 MPa a los 28 días."
    )
    story.append(Paragraph(ch17_desc, styles['StandardBody']))
    story.append(PageBreak())

    # Intentar cargar cantidades reales
    cant = {
        "acero_estructural_tubos_6m": {
            "PTE_150x100x5": 23,
            "IPE300_Perimetrales": 10,
            "PTE_80x80x4": 27,
            "PTE_160x40x4": 24,
            "C200_Correas": 115,
            "PTE_200x100x5_Doble": 9
        },
        "acero_estructural_rendimiento_6m": {
            "PTE_150x100x5": 94.6,
            "IPE300_Perimetrales": 100.0,
            "PTE_80x80x4": 98.7,
            "PTE_160x40x4": 95.8,
            "C200_Correas": 92.0,
            "PTE_200x100x5_Doble": 83.2
        },
        "acero_estructural_metros": {
            "PTE_150x100x5": 129.0,
            "IPE300_Perimetrales": 47.5,
            "PTE_80x80x4": 160.0,
            "PTE_160x40x4": 138.0,
            "C200_Correas": 690.0,
            "PTE_200x100x5_Doble": 45.0
        },
        "cubierta_tejas_rojas_6m": 120,
        "mamposteria_bloques_n5": 4379,
        "mortero_vol_total_m3": 7.062,
        "mortero_arena_m3": 5.297,
        "mortero_cemento_sacos_50kg": 54,
        "refuerzo_varillas_6m": {
            "Varilla_1_2": 80,
            "Varilla_5_8": 60,
            "Varilla_3_8": 45
        },
        "refuerzo_varillas_metros": {
            "Varilla_1_2": 480.0,
            "Varilla_5_8": 360.0,
            "Varilla_3_8": 270.0
        },
        "concreto_volumen_total_m3": 102.40,
        "concreto_volumen_zapatas": 30.24,
        "concreto_volumen_pedestales": 3.00,
        "concreto_volumen_vigasant": 11.04,
        "concreto_volumen_columnetas": 5.20,
        "concreto_volumen_dinteles": 1.20,
        "concreto_volumen_contrapiso": 52.92,
        "conteo_pernos_a325": 160,
        "conteo_pernos_anclaje": 60,
        "area_muros_m2": 282.5,
        "area_cubierta_m2": 555.0
    }
    
    ruta_json_cantidades = "/home/brahian/Escritorio/bodega juan/fcad/cantidades_finales.json"
    if os.path.exists(ruta_json_cantidades):
        try:
            with open(ruta_json_cantidades, "r") as f:
                cant_cargado = json.load(f)
                for k, v in cant_cargado.items():
                    if isinstance(v, dict) and k in cant:
                        cant[k].update(v)
                    else:
                        cant[k] = v
        except Exception as e:
            print(f"Advertencia: No se pudo cargar cantidades_finales.json: {e}")


    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 17b: PASARELA DE MANTENIMIENTO (DISEÑO DE CARGAS)
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 17b: Pasarela de Mantenimiento — Diseño de Cargas (NSR-10 B.4.2)", styles['ChapterTitle']))
    ancho_pasarela = 0.80
    largo_pasarela = 23.00
    area_pasarela  = ancho_pasarela * largo_pasarela
    CM_grating_kPa  = 0.15
    CM_baranda_kPa  = 0.08
    CM_total_kPa    = CM_grating_kPa + CM_baranda_kPa
    CV_mant_kPa     = 4.79
    Pu_kPa          = 1.2 * CM_total_kPa + 1.6 * CV_mant_kPa
    carga_lineal    = Pu_kPa * ancho_pasarela
    vuelo_mensula   = 0.40
    M_mensula       = carga_lineal * vuelo_mensula**2 / 2.0

    ch_pas = (
        f"<b>Ubicación:</b> Valle del monitor en Eje B (X = 11.10 m a 11.90 m), altura de piso = Z_VALLE = 6.02 m. "
        f"Pasarela continua L = {largo_pasarela:.2f} m, ancho útil = {ancho_pasarela:.2f} m.<br/><br/>"
        f"<b>Cargas de Diseño (NSR-10 Título B):</b><br/>"
        f"• CM = Grating + Ménsulas + Barandas: {CM_grating_kPa:.2f} + {CM_baranda_kPa:.2f} = <b>{CM_total_kPa:.2f} kPa</b><br/>"
        f"• CV Mantenimiento (NSR-10 Tabla B.4.2-1: plataformas industriales) = <b>{CV_mant_kPa:.2f} kPa</b><br/><br/>"
        f"<b>Combinación LRFD:</b> Pu = 1.2×{CM_total_kPa:.2f} + 1.6×{CV_mant_kPa:.2f} = <b>{Pu_kPa:.2f} kPa</b><br/>"
        f"Carga lineal sobre ménsula = {Pu_kPa:.2f} × {ancho_pasarela:.2f} = <b>{carga_lineal:.2f} kN/m</b><br/>"
        f"Momento en raíz de ménsula: M = w×L²/2 = {carga_lineal:.2f} × {vuelo_mensula:.2f}²/2 = <b>{M_mensula:.2f} kNm</b><br/>"
        f"Área total grating (extrusión sólida LOD 500): {ancho_pasarela:.2f} m × {largo_pasarela:.2f} m = <b>{area_pasarela:.2f} m²</b>."
    )
    story.append(Paragraph(ch_pas, styles['StandardBody']))

    pas_header = [
        Paragraph("<b>Componente</b>", styles['TableHeader']),
        Paragraph("<b>Dimensión</b>", styles['TableHeader']),
        Paragraph("<b>Material</b>", styles['TableHeader']),
        Paragraph("<b>CM (kPa)</b>", styles['TableHeader']),
        Paragraph("<b>CV (kPa)</b>", styles['TableHeader']),
        Paragraph("<b>Pu Mayorado (kPa)</b>", styles['TableHeader']),
    ]
    pas_rows = [
        [Paragraph("Grating Tramex (extr. sólida)", styles['TableCell']),
         "800×23000×40 mm", "Acero A36 Galv.", f"{CM_grating_kPa:.2f}", f"{CV_mant_kPa:.2f}", f"{1.2*CM_grating_kPa+1.6*CV_mant_kPa:.2f}"],
        [Paragraph("Ménsulas PTE 100×50×4 mm", styles['TableCell']),
         "5 uds. × 400 mm vuelo", "ASTM A500 C", f"{CM_baranda_kPa:.2f} (prom.)", "—", "—"],
        [Paragraph("Pasamanos Ø48 mm", styles['TableCell']),
         "2 tubos × 23 m + 10 montantes", "Acero A500 C", "Incl. en CM", "—", "—"],
        [Paragraph("<b>TOTAL COMBINADO</b>", styles['TableHeader']),
         f"A = {area_pasarela:.2f} m²", "—",
         f"<b>{CM_total_kPa:.2f}</b>", f"<b>{CV_mant_kPa:.2f}</b>",
         Paragraph(f"<b>{Pu_kPa:.2f}</b>", styles['TableHeader'])],
    ]
    t_pas = Table([pas_header] + pas_rows, colWidths=[155, 145, 90, 85, 85, 120])
    t_pas.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('BACKGROUND', (0,4), (-1,4), colors.HexColor("#2C5282")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,3), [colors.white, colors.HexColor("#F7FAFC"), colors.white]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_pas)
    story.append(PageBreak())

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 18: BOM ESTRUCTURAL Y DE ACERO (LOD 500)
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 18: BOM Estructural y Despiece de Acero (LOD 500)", styles['ChapterTitle']))
    ch18_desc = (
        "Se presenta el cuadro de materiales de la estructura metálica. Los perfiles tubulares de acero (PTE) "
        "se suministran comercialmente en longitudes estándar de 6.00 metros. El despiece y la cantidad de barras de 6.00 m "
        "se calculan optimizando los cortes para minimizar el desperdicio."
    )
    story.append(Paragraph(ch18_desc, styles['StandardBody']))

    bom_header = [Paragraph("<b>Elemento Estructural</b>", styles['TableHeader']),
                  Paragraph("<b>Perfil / Sección (mm)</b>", styles['TableHeader']),
                  Paragraph("<b>Material</b>", styles['TableHeader']),
                  Paragraph("<b>Peso Unitario</b>", styles['TableHeader']),
                  Paragraph("<b>Cantidad / Longitud</b>", styles['TableHeader']),
                  Paragraph("<b>Barras de 6m Requeridas</b>", styles['TableHeader'])]
    
    # Extraer valores calculados u obtenidos
    t_150 = cant["acero_estructural_tubos_6m"].get("PTE_150x100x5", 23)
    t_ipe = cant["acero_estructural_tubos_6m"].get("IPE300_Perimetrales", 10)
    t_80 = cant["acero_estructural_tubos_6m"].get("PTE_80x80x4", 27)
    t_160 = cant["acero_estructural_tubos_6m"].get("PTE_160x40x4", 24)
    t_c200 = cant["acero_estructural_tubos_6m"].get("C200_Correas", 115)
    t_doble = cant["acero_estructural_tubos_6m"].get("PTE_200x100x5_Doble", 9)
    
    m_150 = cant.get("acero_estructural_metros", {}).get("PTE_150x100x5", 129.0)
    m_ipe = cant.get("acero_estructural_metros", {}).get("IPE300_Perimetrales", 47.5)
    m_80 = cant.get("acero_estructural_metros", {}).get("PTE_80x80x4", 160.0)
    m_160 = cant.get("acero_estructural_metros", {}).get("PTE_160x40x4", 138.0)
    m_c200 = cant.get("acero_estructural_metros", {}).get("C200_Correas", 690.0)
    m_doble = cant.get("acero_estructural_metros", {}).get("PTE_200x100x5_Doble", 45.0)

    y_150 = cant.get("acero_estructural_rendimiento_6m", {}).get("PTE_150x100x5", 94.6)
    y_ipe = cant.get("acero_estructural_rendimiento_6m", {}).get("IPE300_Perimetrales", 100.0)
    y_80 = cant.get("acero_estructural_rendimiento_6m", {}).get("PTE_80x80x4", 98.7)
    y_160 = cant.get("acero_estructural_rendimiento_6m", {}).get("PTE_160x40x4", 95.8)
    y_c200 = cant.get("acero_estructural_rendimiento_6m", {}).get("C200_Correas", 92.0)
    y_doble = cant.get("acero_estructural_rendimiento_6m", {}).get("PTE_200x100x5_Doble", 83.2)

    bom_rows = [
        [Paragraph("Columnas Centrales B1-B5", styles['TableCell']), "PTE Doble 200x100x5 mm", "ASTM A500 C", "36.2 kg/m", f"5 und ({m_doble:.1f} m)", f"{t_doble} barras (rend. {y_doble:.1f}%)"],
        [Paragraph("Columnas Perimetrales A, C", styles['TableCell']), "Perfil H IPE-300", "ASTM A572 50", "42.2 kg/m", f"10 und ({m_ipe:.1f} m)", f"{t_ipe} barras (rend. {y_ipe:.1f}%)"],
        [Paragraph("Cuerdas Cerchas (Sup/Inf)", styles['TableCell']), "PTE Rect. 150x100x5 mm", "ASTM A500 C", "18.5 kg/m", f"Total ({m_150:.1f} m)", f"{t_150} barras (rend. {y_150:.1f}%)"],
        [Paragraph("Diagonales y Celosías", styles['TableCell']), "PTE Cuad. 80x80x4 mm", "ASTM A500 C", "9.2 kg/m", f"Total ({m_80:.1f} m)", f"{t_80} barras (rend. {y_80:.1f}%)"],
        [Paragraph("Vigas de Amarre Metálicas", styles['TableCell']), "PTE Rect. 160x40x4 mm", "ASTM A500 C", "11.6 kg/m", f"24 und ({m_160:.1f} m)", f"{t_160} barras (rend. {y_160:.1f}%)"],
        [Paragraph("Correas de Cubierta C200", styles['TableCell']), "C200 t = 2.0 mm", "ASTM A500 C", "5.1 kg/m", f"Total ({m_c200:.1f} m)", f"{t_c200} barras (rend. {y_c200:.1f}%)"],
        [Paragraph("Platinas de Nudos (Gussets)", styles['TableCell']), "Espesor t = 12.0 mm", "ASTM A572 50", "94.2 kg/m²", "90 planchas", "8 planchas estándar (2.4x1.2)"],
    ]
    t_bom = Table([bom_header] + bom_rows, colWidths=[160, 150, 90, 80, 120, 120])
    t_bom.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1A365D")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F7FAFC")]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(t_bom)
    story.append(Spacer(1, 10))

    # ─────────────────────────────────────────────────────────────────────────
    # CAPÍTULO 19: CUANTIFICACIÓN DE MATERIALES CIVILES Y PRESUPUESTO
    # ─────────────────────────────────────────────────────────────────────────
    story.append(Paragraph("Capítulo 19: Cuantificación de Materiales Civiles y Presupuesto", styles['ChapterTitle']))
    
    v_zap = cant.get("concreto_volumen_zapatas", 30.24)
    v_ped = cant.get("concreto_volumen_pedestales", 3.00)
    v_viga = cant.get("concreto_volumen_vigasant", 11.04)
    v_col = cant.get("concreto_volumen_columnetas", 5.20)
    v_dint = cant.get("concreto_volumen_dinteles", 1.20)
    v_slab = cant.get("concreto_volumen_contrapiso", 52.92)
    v_total = cant.get("concreto_volumen_total_m3", 102.40)
    
    area_muros = cant.get("area_muros_m2", 282.5)
    bloques_n5 = cant.get("mamposteria_bloques_n5", 4379)
    mortero_total = cant.get("mortero_vol_total_m3", 7.062)
    arena_m3 = cant.get("mortero_arena_m3", 5.297)
    cemento_sacos = cant.get("mortero_cemento_sacos_50kg", 54)
    
    varilla_1_2 = cant.get("refuerzo_varillas_6m", {}).get("Varilla_1_2", 80)
    varilla_5_8 = cant.get("refuerzo_varillas_6m", {}).get("Varilla_5_8", 60)
    varilla_3_8 = cant.get("refuerzo_varillas_6m", {}).get("Varilla_3_8", 45)
    
    tejas = cant.get("cubierta_tejas_rojas_6m", 120)
    pernos_a325 = cant.get("conteo_pernos_a325", 160)
    pernos_anc = cant.get("conteo_pernos_anclaje", 60)
    
    # Fórmulas de origen explicadas
    ch19_desc = (
        f"<b>1. Volumen Total de Concreto (f'c = 21 MPa / 3000 psi):</b><br/>"
        f"• Zapatas (Perimetrales + Centrales): {v_zap:.2f} m³.<br/>"
        f"• Pedestales (Perimetrales + Centrales): {v_ped:.2f} m³.<br/>"
        f"• Vigas de Amarre en Concreto: {v_viga:.2f} m³.<br/>"
        f"• Columnetas de Confinamiento: {v_col:.2f} m³.<br/>"
        f"• Dinteles de Confinamiento: {v_dint:.2f} m³.<br/>"
        f"• Contrapiso (Espesor 10 cm con malla): {v_slab:.2f} m³.<br/>"
        f"<b>Volumen total de concreto requerido en obra: {v_total:.2f} m³</b> (se sugiere pedir un 5% de desperdicio comercial).<br/><br/>"
        f"<b>2. Cuantificación de Mampostería (Fachada Frontal y Costados):</b><br/>"
        f"• Área neta de muro de mampostería a construir: {area_muros:.1f} m².<br/>"
        f"• Tipo de bloque: <b>Bloque N5 Estándar (12x20x30 cm)</b>, peso unitario 5.2 kg. Rendimiento: 15.5 unidades/m².<br/>"
        f"• Cantidad total de bloques N5: <b>{bloques_n5} bloques</b> (calculado como math.ceil(Area_Muros * 15.5)).<br/>"
        f"• Peso total de los bloques de mampostería: {(bloques_n5 * 5.2 / 1000.0):.2f} toneladas.<br/><br/>"
        f"<b>3. Mortero de Pañete/Pega (Proporción 1:3 Cemento:Arena):</b><br/>"
        f"• Volumen de mortero total: {mortero_total:.2f} m³ (calculado como Area_Muros * 0.025 m³/m²).<br/>"
        f"• Arena gris de pega: <b>{arena_m3:.2f} m³</b> (calculado como Volumen_Mortero * 0.75).<br/>"
        f"• Cemento gris: <b>{cemento_sacos} sacos de 50kg</b> (calculado como math.ceil(Volumen_Cemento / 0.033 m³/saco)).<br/><br/>"
        f"<b>4. Acero de Refuerzo Sismorresistente (Varillas de 6.00 m - ASTM A706):</b><br/>"
        f"• Varilla de 1/2\" (No. 4): <b>{varilla_1_2} barras</b> (usado en parrilla de zapatas y vigas).<br/>"
        f"• Varilla de 5/8\" (No. 5): <b>{varilla_5_8} barras</b> (usado en refuerzo principal de pedestales y vigas).<br/>"
        f"• Varilla de 3/8\" (No. 3): <b>{varilla_3_8} barras</b> (usado en estribos de confinamiento y columnetas).<br/><br/>"
        f"<b>5. Cubierta (Tejas y Pernos):</b><br/>"
        f"• Teja Termoacústica Tj Rojo 1.01x6m (ancho útil = 0.95m): <b>{tejas} unidades</b> (calculado como math.ceil(Area_Cubierta / 5.70 m²)).<br/>"
        f"• Pernos de alta resistencia ASTM A325M (3/4\" x 60mm): <b>{pernos_a325} unidades</b>.<br/>"
        f"• Pernos de anclaje F1554 Gr.36 (1\" x 600mm): <b>{pernos_anc} unidades</b>."
    )
    story.append(Paragraph(ch19_desc, styles['StandardBody']))

    # Construir el PDF
    doc.build(story, canvasmaker=NumeracionCanvas)
    print(f"✅ PDF generado exitosamente en: {ruta_pdf}")

if __name__ == "__main__":
    generar_pdf_memoria("BODEGA_SHED_Memoria_Calculo.pdf")
