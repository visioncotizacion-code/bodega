# -*- coding: utf-8 -*-
"""
Patch script: inserta el Capítulo 1b (Trigonometría Exacta) y el
Capítulo 17b (Pasarela de Mantenimiento) en BODEGA_SHED_PDF_MemoriaCalculo.py.
"""
import re

RUTA = "/home/brahian/Escritorio/bodega juan/fcad/BODEGA_SHED_PDF_MemoriaCalculo.py"

# --------------------------------------------------------------------------- #
# BLOQUE 1: Capítulo 1b — se inserta ANTES del comentario de Capítulo 2
# --------------------------------------------------------------------------- #
CAP1B = r'''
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

'''

# --------------------------------------------------------------------------- #
# BLOQUE 2: Capítulo 17b — se inserta ANTES del comentario de Capítulo 18
# --------------------------------------------------------------------------- #
CAP17B = r'''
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

'''

# --------------------------------------------------------------------------- #
# Realizar las inserciones usando marcadores de línea exactos
# --------------------------------------------------------------------------- #
with open(RUTA, "r", encoding="utf-8") as f:
    lineas = f.readlines()

MARKER_CAP2   = "    # CAPÍTULO 2: INGENIERÍA DE MATERIALES\n"
MARKER_CAP18  = "    # CAPÍTULO 18: BOM ESTRUCTURAL Y DE ACERO (LOD 500)\n"

idx_cap2  = None
idx_cap18 = None

for i, ln in enumerate(lineas):
    if MARKER_CAP2 in ln and idx_cap2 is None:
        # buscar el inicio del bloque de comentarios (línea con ─ ─ ─)
        idx_cap2 = i - 1   # inserta ANTES de la línea de guiones que antecede a CAP2
    if MARKER_CAP18 in ln and idx_cap18 is None:
        idx_cap18 = i - 1

if idx_cap2 is None:
    raise RuntimeError("No se encontró el marcador del Capítulo 2. Revisa el archivo.")
if idx_cap18 is None:
    raise RuntimeError("No se encontró el marcador del Capítulo 18. Revisa el archivo.")

# Insertar cap17b primero (índice mayor) para no alterar el índice de cap1b
lineas.insert(idx_cap18, CAP17B)
lineas.insert(idx_cap2,  CAP1B)

with open(RUTA, "w", encoding="utf-8") as f:
    f.writelines(lineas)

print("Patch aplicado correctamente:")
print(f"  - Capítulo 1b (Trigonometría) insertado en línea ~{idx_cap2}")
print(f"  - Capítulo 17b (Pasarela)     insertado en línea ~{idx_cap18 + len(CAP1B.splitlines()) + 1}")
